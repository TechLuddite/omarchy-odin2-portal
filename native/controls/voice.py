#!/usr/bin/env python3
"""Visible, bounded local speech commands and dictation; no remote model use."""
import argparse
import array
import math
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import tempfile
import threading
import time
import tomllib
import wave

import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib
from ui_bridge import View
from odin_controls import MAX_TEXT, active_target, friendly_action, recognize, request, runtime_directory

RATE = 16000
LIMIT = 12


def local_profile(path=None):
    path = path or Path.home() / ".config/odin-controls/voxtype-local.toml"
    config = tomllib.loads(path.read_text())
    whisper = config.get("whisper")
    if not isinstance(whisper, dict) or whisper.get("mode") != "local":
        raise ValueError("Voice controls require the dedicated local Whisper profile")
    return path


class Voice(Gio.Application):
    def __init__(self):
        super().__init__(application_id="org.techluddite.OdinVoice", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.window = None
        self.recorder = None
        self.transcriber = None
        self.busy = False
        self.closing = False
        self.started = 0
        self.timer = None
        self.mode = "commands"
        self.pending_mode = None
        self.target = None
        self.watchdog = None
        self.process_lock = threading.RLock()
        self.input_job = None
        self.cancelled = threading.Event()
        self.evidence = None
        self.fixture_source = None
        self.start_pending = None
        self.connect("activate", self.activate)
        self.connect("command-line", self.command_line)
        self.connect("shutdown", self.shutdown)

    def command_line(self, _app, command_line):
        args = command_line.get_arguments()[1:]
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--toggle", action="store_true")
        parser.add_argument("--mode", choices=("commands", "dictation", "toggle"), help="Select speech mode without recording")
        parser.add_argument("--record-once", action="store_true", help="One bounded visible authorized acoustic fixture")
        parser.add_argument("--transcribe", type=Path, help="Transcribe a saved fixture with no microphone")
        parser.add_argument("--diagnostic", action="store_true", help="Retain this controlled test's bounded audio, transcript and evidence privately")
        parser.add_argument("--fixture-source", help="Explicit temporary PipeWire fixture source; requires --diagnostic")
        try:
            options = parser.parse_args(args)
        except SystemExit as error:
            return int(error.code)
        self.activate(self)
        if (self.busy or self.start_pending) and (options.diagnostic or options.transcribe or options.record_once or options.fixture_source):
            self.result.set_label("Finish or cancel the current test first")
            return 1
        if options.fixture_source and (not options.diagnostic or not options.fixture_source.startswith("odin-voice-fixture-")):
            self.result.set_label("Fixture source requires a named diagnostic test source")
            return 1
        if options.mode:
            current = self.pending_mode or self.mode
            chosen = ("dictation" if current == "commands" else "commands") if options.mode == "toggle" else options.mode
            if self.busy:
                self.pending_mode = chosen
                self.result.set_label("Speech mode will change when this run finishes")
            else:
                self.select_mode(chosen)
        if not self.busy:
            self.fixture_source = options.fixture_source
        if options.diagnostic:
            self.evidence = {"started_monotonic": time.monotonic(), "mode": self.mode}
        if options.transcribe and not self.busy:
            try:
                self.target = active_target()
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
                self.finished("Focus an application before testing dictation")
                return 1
            self.busy = True
            self.cancelled.clear()
            self.update_controls()
            self.status.set_label("Microphone off — testing local transcription")
            threading.Thread(target=self.transcribe, args=(options.transcribe, self.mode), daemon=True).start()
        elif options.toggle and (self.busy or self.start_pending):
            self.stop_capture()
        elif options.toggle or options.record_once:
            # Allow the red recording feedback to appear before capture starts.
            self.cancelled.clear()
            self.start_pending = GLib.timeout_add(400, self.start_capture)
            self.update_controls()
        return 0

    def activate(self, _):
        if self.window:
            self.window.set_visible(True)
            return
        self.frontend = View(self, 'voice', 'Voice on this Portal', {
            'listen': self.start_capture, 'stop': self.stop_capture,
            'commands': lambda: self.select_mode('commands') if not self.busy else None,
            'dictation': lambda: self.select_mode('dictation') if not self.busy else None,
        }, metadata=lambda: dict(mode=self.mode, busy=self.busy))
        self.window = self.frontend.window
        self.status = self.frontend.value('status', 'Microphone off — press Back or tap Listen')
        self.meter = self.frontend.value('meter')
        self.commands = self.frontend.value('commands', active=True)
        self.dictation = self.frontend.value('dictation')
        self.listen = self.frontend.value('listen', 'Listen')
        self.stop_button = self.frontend.value('stop', 'Stop', sensitive=False)
        self.result = self.frontend.value('result', 'Transcripts stay hidden from the screen.')
        self.window.present()

    def change_mode(self, mode):
        if not self.busy:
            self.mode = mode

    def select_mode(self, mode):
        self.mode = mode
        (self.commands if mode == "commands" else self.dictation).set_active(True)
        self.result.set_label("Dictation mode — next recording inserts words" if mode == "dictation" else "Command mode — next recording matches commands")

    def update_controls(self):
        active = self.busy or self.start_pending is not None
        self.listen.set_sensitive(not active)
        self.commands.set_sensitive(not active)
        self.dictation.set_sensitive(not active)
        self.stop_button.set_sensitive(active and not self.cancelled.is_set())

    def start_capture(self):
        self.start_pending = None
        if self.busy or self.closing:
            return False
        frontend = getattr(self, 'frontend', None)
        if frontend is not None and not frontend.visible:
            self.finished('Recording refused — visible interface unavailable')
            return False
        self.busy = True
        self.cancelled.clear()
        if self.evidence is not None:
            self.evidence["mode"] = self.mode
        self.started = time.monotonic()
        try:
            self.target = active_target()
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            self.finished("Focus an application before listening")
            return False
        self.status.set_label("● Recording fixture input · 0 / 12 seconds" if self.fixture_source else
                              "● Recording — speak now · 0 / 12 seconds")
        self.status.add_css_class("error")
        self.result.set_label("Audio and words remain private; no transcript appears here.")
        try:
            self.recorder = subprocess.Popen(
                ["timeout", "--signal=INT", "--kill-after=3s", str(LIMIT) + "s",
                 "pw-record", "--raw", "--rate", str(RATE), "--channels", "1", "--format", "s16"] +
                (["--target", self.fixture_source] if self.fixture_source else []) + ["-"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            self.finished("Microphone unavailable — check the input route")
            return False
        self.update_controls()
        self.timer = GLib.timeout_add(200, self.tick)
        # A separate watchdog stops a stalled recorder even if the GTK loop is
        # delayed. The capture subprocess belongs solely to this recording.
        recorder = self.recorder
        self.watchdog = threading.Timer(LIMIT, self.end_process, args=(recorder,))
        self.watchdog.daemon = True
        self.watchdog.start()
        threading.Thread(target=self.capture, args=(self.recorder, self.mode), daemon=True).start()
        return False

    def tick(self):
        if self.closing or not self.recorder:
            self.timer = None
            return False
        elapsed = time.monotonic() - self.started
        if elapsed >= LIMIT:
            # The watchdog may already have stopped the recorder. Natural
            # expiry submits its audio and must never cancel transcription.
            if self.recorder.poll() is None:
                threading.Thread(target=self.end_process, args=(self.recorder,), daemon=True).start()
            self.stop_button.set_sensitive(False)
            self.timer = None
            return False
        label = "Recording fixture input" if self.fixture_source else "Recording — speak now"
        self.status.set_label(f"● {label} · {int(elapsed)} / 12 seconds")
        return True

    def stop_capture(self):
        if self.start_pending:
            GLib.source_remove(self.start_pending)
            self.start_pending = None
            self.finished("Cancelled")
        elif self.recorder and self.recorder.poll() is None:
            threading.Thread(target=self.end_process, args=(self.recorder,), daemon=True).start()
            self.stop_button.set_sensitive(False)
        elif self.busy:
            # Stop recording submits its audio; Stop during ASR/delivery cancels
            # that run. Keep busy until its worker reports completion.
            with self.process_lock:
                self.cancelled.set()
                process = self.transcriber
            self.status.set_label("Microphone off — cancelling")
            self.stop_button.set_sensitive(False)
            self.cancel_input()
            if process:
                threading.Thread(target=self.end_process, args=(process,), daemon=True).start()

    def cancel_input(self):
        with self.process_lock:
            identity = self.input_job
        if identity:
            try:
                request("input-cancel", job=identity)
            except (OSError, ValueError, RuntimeError):
                pass

    @staticmethod
    def end_process(process):
        """Bounded stop, including stalled audio servers; always reap the child."""
        try:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGINT)
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGTERM)
                    try:
                        process.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        os.killpg(process.pid, signal.SIGKILL)
                        process.wait(timeout=1)
        except OSError:
            pass

    def capture(self, recorder, mode):
        try:
            with tempfile.TemporaryDirectory(prefix="voice-", dir=runtime_directory()) as directory:
                path = Path(directory) / "capture.wav"
                frames = 0
                sum_squares = 0
                peak_total = 0
                with wave.open(str(path), "wb") as output:
                    output.setnchannels(1)
                    output.setsampwidth(2)
                    output.setframerate(RATE)
                    pending = b""
                    ready_written = False
                    while True:
                        chunk = recorder.stdout.read(1600)
                        if not chunk:
                            break
                        data = pending + chunk
                        even = len(data) - len(data) % 2
                        pending = data[even:]
                        data = data[:even]
                        output.writeframesraw(data)
                        samples = array.array("h", data)
                        frames += len(samples)
                        peak = max((abs(value) for value in samples), default=0)
                        peak_total = max(peak_total, peak)
                        sum_squares += sum(value * value for value in samples)
                        if self.evidence is not None and not ready_written:
                            ready = runtime_directory() / "voice-fixture-recording.json"
                            ready.write_text(json.dumps({"recording": True, "ready_monotonic": time.monotonic()}))
                            ready.chmod(0o600)
                            ready_written = True
                        GLib.idle_add(self.show_level, peak)
                        # The worker also enforces the cap if the GTK loop is busy.
                        if time.monotonic() - self.started >= LIMIT + 1:
                            if recorder.poll() is None:
                                os.killpg(recorder.pid, signal.SIGINT)
                    recorder.wait(timeout=5)
                recorder.stdout.close()
                (runtime_directory() / "voice-fixture-recording.json").unlink(missing_ok=True)
                if self.watchdog:
                    self.watchdog.cancel()
                if self.evidence is not None:
                    self.evidence.update(seconds=frames / RATE, peak=peak_total,
                                         rms=math.sqrt(sum_squares / max(1, frames)))
                    # Explicit diagnostics retain only this bounded authorized
                    # test, privately, to investigate acoustic recognition.
                    directory = Path.home() / ".local/state/odin-harness-controls/voice-tests"
                    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
                    saved = directory / "latest-controlled.wav"
                    shutil.copyfile(path, saved)
                    saved.chmod(0o600)
                GLib.idle_add(self.recording_finished)
                if not self.closing and frames >= RATE:
                    self.transcribe(path, mode)
                elif not self.closing:
                    GLib.idle_add(self.finished, "No usable audio — check the microphone route")
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            self.end_process(recorder)
            (runtime_directory() / "voice-fixture-recording.json").unlink(missing_ok=True)
            if self.watchdog:
                self.watchdog.cancel()
            if not self.closing:
                GLib.idle_add(self.finished, "Capture failed — microphone stopped")

    def show_level(self, peak):
        if not self.closing:
            self.meter.set_fraction(min(1, peak / 32768))
            self.meter.set_text(f"Input peak {round(100 * peak / 32768)}%")
        return False

    def recording_finished(self):
        if self.closing:
            return False
        self.recorder = None
        self.status.remove_css_class("error")
        self.status.set_label("Microphone off — cancelling" if self.cancelled.is_set() else "Microphone off — transcribing locally")
        self.update_controls()
        return False

    def transcribe(self, path, mode):
        started = time.monotonic()
        try:
            with self.process_lock:
                if self.closing:
                    return
                if self.cancelled.is_set():
                    GLib.idle_add(self.finished, "Cancelled")
                    return
                self.transcriber = subprocess.Popen(
                    ["voxtype", "--config", str(local_profile()), "--quiet", "transcribe", "--engine", "whisper", str(path)],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True)
            output, _ = self.transcriber.communicate(timeout=120)
            if self.cancelled.is_set():
                message = "Cancelled"
            elif self.transcriber.returncode:
                message = "Local transcription failed"
            else:
                words = output.partition("\n\n")[2].strip()
                if self.evidence is not None:
                    self.evidence.update(transcription_seconds=time.monotonic() - started,
                                         characters=len(words), action=recognize(words), local_engine="whisper")
                    directory = Path.home() / ".local/state/odin-harness-controls/voice-tests"
                    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
                    saved = directory / "latest-controlled.transcript.txt"
                    saved.write_text(words)
                    saved.chmod(0o600)
                if not words or len(words) > MAX_TEXT:
                    message = "No usable speech detected"
                elif self.closing:
                    return
                elif mode == "dictation":
                    with self.process_lock:
                        if self.closing or self.cancelled.is_set():
                            if not self.closing:
                                GLib.idle_add(self.finished, "Cancelled")
                            return
                        response = request("type", text=words, expected_target=self.target, origin="voice")
                        self.input_job = response.get("job")
                    response = self.wait_input(response)
                    message = f"Inserted {len(words)} characters" if response.get("ok") else "Could not insert dictation"
                else:
                    action = recognize(words)
                    if action:
                        guarded = action.startswith("key|") or action in {"click", "right-click", "copy", "paste", "select-all", "undo", "enter", "escape", "tab", "backspace", "menu"}
                        with self.process_lock:
                            if self.closing or self.cancelled.is_set():
                                if not self.closing:
                                    GLib.idle_add(self.finished, "Cancelled")
                                return
                            response = request("action", action=action, origin="voice", **({"expected_target": self.target} if guarded else {}))
                            self.input_job = response.get("job")
                        response = self.wait_input(response)
                        message = friendly_action(action) if response.get("ok") else "Command could not run"
                    else:
                        message = "No matching command — tap Listen to try again"
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
            self.cancel_input()
            if self.transcriber and self.transcriber.poll() is None:
                self.transcriber.kill()
                self.transcriber.communicate()
            message = "Cancelled" if self.cancelled.is_set() else "Local transcription failed"
        if not self.closing:
            GLib.idle_add(self.finished, "Cancelled" if self.cancelled.is_set() else message)

    def finished(self, message):
        self.busy = False
        self.recorder = None
        self.transcriber = None
        self.input_job = None
        if self.evidence is not None:
            directory = Path.home() / ".local/state/odin-harness-controls"
            directory.mkdir(parents=True, exist_ok=True, mode=0o700)
            path = directory / "voice-diagnostic.json"
            path.write_text(json.dumps(dict(self.evidence, result=message), indent=2) + "\n")
            path.chmod(0o600)
            self.evidence = None
        self.status.remove_css_class("error")
        self.status.set_label("Microphone off — ready")
        self.result.set_label(message)
        if self.pending_mode:
            self.select_mode(self.pending_mode)
            self.pending_mode = None
        self.update_controls()
        return False

    def close(self, _window):
        self.quit()
        return False

    def wait_input(self, response):
        identity = response.get("job")
        if not identity:
            return response
        deadline = time.monotonic() + 150
        complete = False
        try:
            while not self.closing and not self.cancelled.is_set() and time.monotonic() < deadline:
                state = request("input-status", job=identity).get("state")
                if state == "complete":
                    complete = True
                    return {"ok": True}
                if state in {"cancelled", "failed"}:
                    return {"ok": False}
                time.sleep(0.1)
            return {"ok": False}
        finally:
            if not complete:
                self.cancel_input()

    def shutdown(self, _):
        with self.process_lock:
            self.closing = True
            processes = (self.recorder, self.transcriber)
            identity = self.input_job
        if identity:
            try:
                request("input-cancel", job=identity)
            except (OSError, ValueError, RuntimeError):
                pass
        if self.timer:
            GLib.source_remove(self.timer)
        if self.start_pending:
            GLib.source_remove(self.start_pending)
            self.start_pending = None
        if self.watchdog:
            self.watchdog.cancel()
        (runtime_directory() / "voice-fixture-recording.json").unlink(missing_ok=True)
        for process in processes:
            if process:
                self.end_process(process)


if __name__ == "__main__":
    import sys
    raise SystemExit(Voice().run(sys.argv))
