#!/usr/bin/env python3
"""Opt-in desktop gamepad controls, with private local IPC and scoped grabbing."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import fcntl
import json
import os
from pathlib import Path
import selectors
import signal
import socket
import struct
import subprocess
import threading
import time
import uuid

from evdev import InputDevice, UInput, ecodes as E, list_devices
from odin_controls import PHRASES, active_target, decode_chord, dispatch, runtime_directory, type_input
from injector import KeyboardInjector, CHARACTERS, NAMED, InputCancelled
from focus import FocusTracker
from modes import MODES, LABELS, DESCRIPTIONS, PaddleCycle, MouseTrigger
from mapper_feed import MappingFeed
from native_mapper import NativeMapper

BUTTON_TOKENS = {E.BTN_SOUTH: 'A', E.BTN_EAST: 'B', E.BTN_NORTH: 'X', E.BTN_WEST: 'Y',
    E.BTN_TL: 'L', E.BTN_TR: 'R', E.BTN_TL2: 'L2', E.BTN_TR2: 'R2',
    E.BTN_MODE: 'MODE', E.BTN_BACK: 'BACK_BUTTON', E.BTN_SELECT: 'SELECT', E.BTN_START: 'START',
    E.BTN_THUMBL: 'THUMBL', E.BTN_THUMBR: 'THUMBR', E.BTN_DPAD_LEFT: 'DPAD_LEFT',
    E.BTN_DPAD_RIGHT: 'DPAD_RIGHT', E.BTN_DPAD_UP: 'DPAD_UP', E.BTN_DPAD_DOWN: 'DPAD_DOWN'}
MOUSE_BUTTONS = {E.BTN_SOUTH: E.BTN_LEFT, E.BTN_EAST: E.BTN_RIGHT}


class Controls:
    def __init__(self, test_pad=False):
        self.test_pad = test_pad
        self.native_mapper = NativeMapper()
        # The handheld boots ready for desktop navigation. Game passthrough
        # remains an explicit mode; the existing held-input guard still runs
        # before the reader takes ownership of the physical controller.
        self.desktop = True
        self.os_mode = True
        self.paddles = None
        self.paddle_gesture = PaddleCycle()
        self.click_buttons = {code: MouseTrigger() for code in MOUSE_BUTTONS}
        self.mapping = MappingFeed()
        self.paddles_resyncing = False
        self.mode_wait_release = False
        self.mode_written = 0
        self.stop = threading.Event()
        self.lock = threading.RLock()
        self.ui = UInput({E.EV_KEY: [E.BTN_LEFT, E.BTN_RIGHT],
                          E.EV_REL: [E.REL_X, E.REL_Y, E.REL_WHEEL, E.REL_HWHEEL]},
                         name="Odin Desktop Pointer")
        self.typing = KeyboardInjector()
        self.focus = FocusTracker()
        self.input_worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="odin-input")
        self.jobs = {}
        self.pad = None
        self.grabbed = False
        self.axes = {}
        self.down = set()
        self.notice = "OS Mode: mouse + keyboard"
        self.combo_consumed = False
        self.resyncing = False
        self.game_back_pad = None
        self.game_back_held = False
        self.game_back_mode_checked = 0.0
        self.game_back_in_game = False

    def publish_mode(self, force=False):
        if self.native_mapper.enabled:
            return  # The old broker lease has no authority in native mode.
        now = time.monotonic()
        if not force and now - self.mode_written < 0.25:
            return
        path = runtime_directory() / "gamepad-mode.json"
        temporary = path.with_suffix(".new")
        state = {"updated": now, "mode": self.mode, "os_mode": self.os_mode,
                 "mapper_allowed": self.os_mode and self.grabbed and not self.resyncing
                     and not self.mode_wait_release and self.mapping.peer is not None}
        temporary.write_text(json.dumps(state) + "\n")
        temporary.chmod(0o600)
        temporary.replace(path)
        self.mode_written = now

    @property
    def mode(self):
        if self.native_mapper.enabled:
            return self.native_mapper.state()['mode']
        return 'os' if self.os_mode else 'game'

    def cycle_mode(self):
        self.set_mode(MODES[(MODES.index(self.mode) + 1) % len(MODES)])

    def set_mode(self, mode):
        # Boolean callers remain compatible with the earlier two-mode API.
        if type(mode) is bool:
            mode = 'os' if mode else 'game'
        if mode == 'pointer': mode = 'os'  # Compatibility with earlier clients/checkpoints.
        if mode not in MODES:
            raise ValueError('Unknown gamepad mode')
        if self.native_mapper.enabled:
            self.native_mapper.set_mode(mode)
            self.os_mode = self.desktop = mode == 'os'
            self.game_back_in_game = mode == 'game'
            self.game_back_mode_checked = time.monotonic()
            if not self.game_back_in_game and self.game_back_pad is not None:
                self.game_back_pad.close()
                self.game_back_pad = None
                self.game_back_held = False
            if not self.test_pad:
                self.launch(['odin-mode-toast', mode])
            return
        self.os_mode = mode != 'game'
        self.desktop = mode == 'os'
        self.mode_wait_release = bool(self.down)
        self.notice = LABELS[mode] + ': ' + DESCRIPTIONS[mode]
        self.release_pointer()
        self.sync_grab()
        self.publish_mode(force=True)
        if not self.test_pad:
            self.launch(["odin-mode-toast", mode])

    def mode_tick(self, now):
        # Mode selection belongs only to the rear paddles (or panel). A + R1
        # and Select + Start have no mode-switch action.
        if self.mode_wait_release and not self.down:
            self.mode_wait_release = False
            self.publish_mode(force=True)

    def read_paddles(self):
        if self.paddles is None:
            wanted = 'Odin Controls Test Paddles' if self.test_pad else 'Odin Rear Paddles'
            for path in list_devices():
                device = InputDevice(path)
                if device.name == wanted:
                    self.paddles = device
                    # Only this dedicated two-button device is reserved for
                    # mode selection; paddle taps must not also reach games.
                    self.paddles.grab()
                    self.paddle_gesture.reset(device.active_keys())
                    self.paddles_resyncing = False
                    break
                device.close()
        if self.paddles is None:
            return
        try:
            pending = list(self.paddles.read())
        except BlockingIOError:
            return
        for event in pending:
            if event.type == E.EV_SYN and event.code == E.SYN_DROPPED:
                self.paddles_resyncing = True
                self.paddle_gesture.reset((704, 705))
            elif self.paddles_resyncing:
                if event.type == E.EV_SYN and event.code == E.SYN_REPORT:
                    self.paddle_gesture.reset(self.paddles.active_keys())
                    self.paddles_resyncing = False
            elif event.type == E.EV_KEY:
                action = self.paddle_gesture.event(event.code, event.value)
                if action == 'controller':
                    self.cycle_mode()
                elif action in ('dictation', 'voice') and not self.mode_wait_release:
                    in_os = (self.mode == 'os') if self.native_mapper.enabled else self.os_mode
                    if in_os:
                        # A solo paddle release cannot also fire the left+right mode chord.
                        if action == 'dictation':
                            # The dictation helper retains frontend/processing/readiness gates.
                            self.launch([str(Path.home() / '.local/bin/odin-dictation'), 'toggle'])
                        else:
                            self.launch(['omarchy-voice', 'toggle'])

    def read_game_back_button(self):
        """Watch dedicated BTN_BACK non-exclusively in Game Mode to toggle Luddite-OSK."""
        now = time.monotonic()
        if now - self.game_back_mode_checked >= 0.25:
            self.game_back_in_game = self.mode == 'game'
            self.game_back_mode_checked = now
        if not self.game_back_in_game:
            if self.game_back_pad is not None:
                self.game_back_pad.close()
                self.game_back_pad = None
                self.game_back_held = False
            return
        if self.game_back_pad is None:
            self.game_back_pad = self.find_pad()
            if self.game_back_pad is None:
                return
            self.game_back_held = E.BTN_BACK in self.game_back_pad.active_keys()
        try:
            pending = list(self.game_back_pad.read())
        except BlockingIOError:
            return
        for event in pending:
            if event.type == E.EV_SYN and event.code == E.SYN_DROPPED:
                self.game_back_held = E.BTN_BACK in self.game_back_pad.active_keys()
            elif event.type == E.EV_KEY and event.code == E.BTN_BACK:
                if event.value == 1 and not self.game_back_held:
                    self.game_back_held = True
                    self.launch(['omarchy-shell', 'luddite-osk', 'toggle'])
                elif event.value == 0:
                    self.game_back_held = False

    def launch(self, command):
        env = dict(os.environ)
        env.setdefault("OMARCHY_PATH", "/usr/share/omarchy")
        subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True, env=env)

    def sync_grab(self):
        if self.native_mapper.enabled:
            self.release()
            return
        desired = self.os_mode and not self.mode_wait_release
        if desired and self.pad and not self.grabbed:
            if self.resyncing:
                self.notice = "Controller waiting: resynchronizing input"
                return
            try:
                # IPC may arrive before the reader drains a fresh key-down.
                # Resample immediately before the ownership transition.
                if self.down or self.pad.active_keys():
                    self.notice = "Controller waiting: release held buttons"
                    return
                self.pad.grab()
                self.grabbed = True
                # The held-key guard above requires release before taking ownership.
                for latch in self.click_buttons.values(): latch.reset(released=True)
                self.notice = "OS Mode: mouse + keyboard"
            except OSError:
                self.notice = "Controller busy: close the competing input grab"
        elif not desired and self.grabbed:
            self.release()

    def release(self):
        self.release_pointer()
        for latch in self.click_buttons.values(): latch.reset()
        if self.grabbed and self.pad:
            try:
                self.pad.ungrab()
            except OSError:
                pass
        self.grabbed = False
        # Keep held physical buttons across ownership changes. They must
        # release before the new mode may grab or deliver any action.
        self.axes.clear()

    def release_pointer(self):
        for latch in self.click_buttons.values(): latch.reset()
        for key in (E.BTN_LEFT, E.BTN_RIGHT):
            self.ui.write(E.EV_KEY, key, 0)
        self.ui.syn()

    def lose_sync(self):
        self.resyncing = True
        for latch in self.click_buttons.values(): latch.reset()
        self.mapping.drop()
        self.release_pointer()
        self.axes.clear()

    def resync_pad(self):
        # Linux evdev SYN_DROPPED requires ignoring events through SYN_REPORT,
        # then querying the device's current key/axis state.
        self.down = set(self.pad.active_keys())
        for latch in self.click_buttons.values(): latch.reset()
        self.axes.clear()
        for code in (E.ABS_X, E.ABS_Y, E.ABS_RX, E.ABS_RY, E.ABS_Z, E.ABS_RZ):
            info = self.pad.absinfo(code)
            if info.max > info.min:
                value = (info.value - info.min) / (info.max - info.min)
                self.axes[code] = value if code in (E.ABS_Z, E.ABS_RZ) else 2 * value - 1
        self.combo_consumed = bool({E.BTN_SELECT, E.BTN_START} & self.down)
        self.mode_wait_release = bool(self.down)
        self.resyncing = False

    def queue_input(self, message):
        text, key = message.get("text"), message.get("key")
        modifiers = message.get("modifiers") or []
        from odin_controls import MAX_TEXT, MODIFIERS
        if not isinstance(modifiers, list) or any(mod not in MODIFIERS for mod in modifiers):
            raise ValueError("Unsupported modifier")
        if key is not None:
            if not isinstance(key, str) or key not in NAMED and key not in CHARACTERS:
                raise ValueError("Unsupported key")
        elif not isinstance(text, str) or len(text) > MAX_TEXT or "\x00" in text or modifiers:
            raise ValueError("Unsupported text")
        target = message.get("expected_target") or self.focus.current()
        if self.focus.current() != target:
            return {"ok": False, "error": "Focused application changed"}
        with self.lock:
            pending = [job for job in self.jobs.values() if job["state"] in {"queued", "typing"}]
            if len(pending) >= 32:
                return {"ok": False, "error": "Input queue is full"}
            for identity in list(self.jobs):
                if len(self.jobs) < 64:
                    break
                if self.jobs[identity]["state"] not in {"queued", "typing"}:
                    self.jobs.pop(identity)
            identity = uuid.uuid4().hex
            job = {"state": "queued", "cancel": threading.Event(), "origin": message.get("origin", "input")}
            self.jobs[identity] = job

        def guard():
            return not self.stop.is_set() and not job["cancel"].is_set() and self.focus.current() == target

        def perform():
            with self.lock:
                job["state"] = "typing"
            try:
                self.typing.type(text=text, key=key, modifiers=modifiers, guard=guard)
                state = "complete"
            except (InputCancelled, RuntimeError, subprocess.SubprocessError):
                state = "cancelled"
            except (OSError, ValueError):
                state = "failed"
            with self.lock:
                job["state"] = state
                if state != "complete":
                    self.notice = "Input stopped — focus changed or the request was cancelled"

        self.input_worker.submit(perform)
        return {"ok": True, "job": identity, "state": "queued"}

    def action(self, action, expected_target=None, origin="desktop"):
        chord = decode_chord(action)
        if chord:
            return self.queue_input(dict(chord, expected_target=expected_target, origin=origin))
        if action not in set(PHRASES.values()) | {"keyboard-toggle", "desktop-toggle", "voice-toggle", "dictation-toggle", "gamepad-mode-toggle"}:
            raise ValueError("Unknown control action")
        launches = {
            "terminal": ["omarchy", "launch", "terminal"],
            "browser": ["omarchy", "launch", "browser"],
            "files": ["nautilus"], "panel": ["odin-control-panel"],
            "voice-toggle": ["omarchy-voice", "toggle"],
            "dictation-toggle": [str(Path.home() / ".local/bin/odin-dictation"), "toggle"],
        }
        if action == "menu":
            return self.queue_input({"key": "space", "modifiers": ["Super_L"], "expected_target": expected_target, "origin": origin})
        if action in launches:
            self.launch(launches[action])
        elif action.startswith("keyboard-"):
            operation = action.removeprefix("keyboard-")
            sub = "show" if operation == "stock" else operation
            env = dict(os.environ)
            env.setdefault("OMARCHY_PATH", "/usr/share/omarchy")
            subprocess.run(["omarchy-shell", "luddite-osk", sub], check=True, timeout=8, capture_output=True, env=env)
        elif action == "gamepad-mode-toggle":
            self.cycle_mode()
        elif action.startswith("desktop-"):
            self.set_mode('game' if action == 'desktop-off' or action == 'desktop-toggle' and self.mode == 'os' else 'os')
        elif action.startswith("workspace-"):
            direction = "+1" if action == "workspace-next" else "-1"
            dispatch("workspace", "e" + direction)
        elif action.startswith("focus-"):
            direction = {"left": "l", "right": "r", "up": "u", "down": "d"}[action[6:]]
            dispatch("movefocus", direction)
        elif action in {"scroll-up", "scroll-down"}:
            self.ui.write(E.EV_REL, E.REL_WHEEL, 3 if action == "scroll-up" else -3)
            self.ui.syn()
        elif action in {"click", "right-click"}:
            key = E.BTN_LEFT if action == "click" else E.BTN_RIGHT
            for value in (1, 0):
                self.ui.write(E.EV_KEY, key, value)
                self.ui.syn()
        else:
            shortcut = {"enter": "Return", "escape": "Escape", "tab": "Tab", "backspace": "Backspace",
                        "copy": "c", "paste": "v", "select-all": "a", "undo": "z"}[action]
            return self.queue_input({"key": shortcut, "modifiers": ["Control_L"] if len(shortcut) == 1 else [],
                                     "expected_target": expected_target, "origin": origin})

    def handle(self, message):
        if not isinstance(message, dict):
            raise ValueError("IPC request must be an object")
        with self.lock:
            command = message.get("command")
            if command == "status":
                if self.native_mapper.enabled:
                    state = self.native_mapper.state()
                    self.os_mode = self.desktop = state['mode'] == 'os'
                    return dict(ok=True, desktop=self.desktop, keyboard=False,
                                os_mode=self.os_mode, paddles=self.paddles is not None,
                                focus_monitor=self.focus.ready(), input_owner='controller-control',
                                notice=('OS Mode: mouse + keyboard' if self.os_mode else 'Game Mode: passthrough')
                                    + ' · ' + state['input_status'],
                                pending_inputs=sum(job['state'] in {'queued', 'typing'} for job in self.jobs.values()),
                                **state)
                notice = self.notice
                if not notice.startswith(("Input stopped", "Controller busy", "Controller waiting")):
                    notice = ("OS Mode: mouse + keyboard" if self.os_mode else
                              "Game Mode: OS gamepad actions disabled")
                return {"ok": True, "desktop": self.desktop, "keyboard": False,
                        "controller": self.pad is not None, "grabbed": self.grabbed, "os_mode": self.os_mode,
                        "mode": self.mode, "paddles": self.paddles is not None,
                        "mapper_connected": self.mapping.peer is not None,
                        "mapper_ready": self.mapping.peer is not None and self.mapping.configured,
                        "focus_monitor": self.focus.ready(),
                        "notice": notice,
                        "pending_inputs": sum(job["state"] in {"queued", "typing"} for job in self.jobs.values())}
            if command == "action":
                if message.get("expected_target") is not None and self.focus.current() != message["expected_target"]:
                    return {"ok": False, "error": "Focused application changed"}
                result = self.action(message.get("action"), message.get("expected_target"), message.get("origin", "input"))
                if result:
                    return result
            elif command == "type":
                if message.get("expected_target") is not None and self.focus.current() != message["expected_target"]:
                    return {"ok": False, "error": "Focused application changed"}
                return self.queue_input(message)
            elif command in {"input-status", "input-cancel"}:
                job = self.jobs.get(message.get("job"))
                if not job:
                    raise ValueError("Unknown input job")
                if command == "input-cancel":
                    job["cancel"].set()
                return {"ok": True, "state": job["state"]}
            else:
                raise ValueError("Unknown IPC command")
            return {"ok": True}

    def find_pad(self):
        wanted = "Odin Controls Test Pad" if self.test_pad else "AYN Odin2 Gamepad"
        for path in list_devices():
            device = InputDevice(path)
            if device.name == wanted and E.ABS_X in device.capabilities(absinfo=False).get(E.EV_ABS, []):
                return device
            device.close()
        return None

    def button(self, code, value):
        if value == 2:
            return
        if value:
            self.down.add(code)
        else:
            self.down.discard(code)
        self.mode_tick(time.monotonic())
        if E.BTN_SELECT in self.down and E.BTN_START in self.down:
            self.combo_consumed = True
            if code in (E.BTN_SELECT, E.BTN_START):
                return
        # Start/Select act on release, leaving their hold chord free of stray
        # Enter/Escape events in a terminal or application.
        if code in (E.BTN_SELECT, E.BTN_START):
            if value:
                return
            if self.combo_consumed:
                if not ({E.BTN_SELECT, E.BTN_START} & self.down):
                    self.combo_consumed = False
                return
            value = 1
        if not self.os_mode or not self.grabbed or self.mode_wait_release:
            return
        if not self.mapping.pointer_allowed or BUTTON_TOKENS.get(code) in self.mapping.bound_tokens:
            return
        if code == E.BTN_BACK and value:
            self.action("voice-toggle")
            return
        if code == E.BTN_THUMBR and value:
            self.action("dictation-toggle")
            return
        if code in MOUSE_BUTTONS:
            changed = self.click_buttons[code].event(value, True)
            if changed is not None:
                self.ui.write(E.EV_KEY, MOUSE_BUTTONS[code], int(changed))
                self.ui.syn()
        elif value:
            actions = {E.BTN_WEST: "keyboard-show", E.BTN_NORTH: "voice-toggle", E.BTN_MODE: "panel",
                       E.BTN_START: "enter", E.BTN_SELECT: "escape", E.BTN_TL: "workspace-previous",
                       E.BTN_TR: "workspace-next",
                       E.BTN_DPAD_LEFT: "focus-left", E.BTN_DPAD_RIGHT: "focus-right", E.BTN_DPAD_UP: "focus-up", E.BTN_DPAD_DOWN: "focus-down"}
            if code in actions:
                self.action(actions[code])

    def trigger(self, code, value):
        self.axes[code] = value

    def mapping_snapshot(self):
        if not self.pad: return dict(connected=False)
        axes = {str(code): dict(value=info.value, min=info.min, max=info.max)
                for code, info in self.pad.capabilities(absinfo=True).get(E.EV_ABS, [])}
        return dict(connected=True, name=self.pad.name, path=self.pad.path,
                    keys=self.pad.active_keys(), axes=axes)

    def refresh_mapping(self):
        previous = self.mapping.pointer_allowed, self.mapping.bound_tokens
        self.mapping.poll(self.mapping_snapshot)
        if previous != (self.mapping.pointer_allowed, self.mapping.bound_tokens):
            self.release_pointer()
            for code, latch in self.click_buttons.items():
                latch.reset(code not in self.down)

    def gamepad_loop(self):
        last_scroll = 0
        while not self.stop.wait(0.015):
            try:
                with self.lock:
                    self.refresh_mapping()
                    try:
                        self.read_paddles()
                    except OSError:
                        if self.paddles:
                            self.paddles.close()
                        self.paddles = None
                        self.paddle_gesture.reset()
                    if self.native_mapper.enabled:
                        # Keep GPIO gestures, passive Game Mode Back-button OSK
                        # toggle, and IPC services without grabbing the main pad.
                        try:
                            self.read_game_back_button()
                        except OSError:
                            if self.game_back_pad is not None:
                                self.game_back_pad.close()
                            self.game_back_pad = None
                            self.game_back_held = False
                        continue
                    if self.pad is None:
                        self.pad = self.find_pad()
                        if self.pad is None:
                            self.stop.wait(1)
                            continue
                        self.down = set(self.pad.active_keys())
                        self.mode_wait_release = bool(self.down)
                        self.resyncing = False
                        self.sync_grab()
                    try:
                        pending = list(self.pad.read())
                    except BlockingIOError:
                        pending = []
                    raw = [[e.type, e.code, e.value] for e in pending if e.type in (E.EV_KEY, E.EV_ABS)]
                    dropped = any(e.type == E.EV_SYN and e.code == E.SYN_DROPPED for e in pending)
                    if raw and not dropped and not self.resyncing:
                        self.mapping.send(dict(events=raw))
                    for event in pending:
                        if event.type == E.EV_SYN and event.code == E.SYN_DROPPED:
                            self.lose_sync()
                            continue
                        if self.resyncing:
                            if event.type == E.EV_SYN and event.code == E.SYN_REPORT:
                                self.resync_pad()
                            continue
                        if event.type == E.EV_KEY:
                            self.button(event.code, event.value)
                        elif event.type == E.EV_ABS:
                            info = self.pad.absinfo(event.code)
                            span = info.max - info.min
                            if span:
                                value = (event.value - info.min) / span
                                if event.code in (E.ABS_Z, E.ABS_RZ):
                                    self.trigger(event.code, value)
                                else:
                                    self.axes[event.code] = 2 * value - 1
                    if self.resyncing:
                        continue
                    now = time.monotonic()
                    self.mode_tick(now)
                    self.sync_grab()
                    self.publish_mode()
                    if self.os_mode and self.grabbed and self.mapping.pointer_allowed:
                        for axis, relative in ((E.ABS_X, E.REL_X), (E.ABS_Y, E.REL_Y)):
                            value = self.axes.get(axis, 0)
                            if abs(value) > 0.18:
                                speed = round(15 * ((abs(value) - 0.18) / 0.82) ** 1.5)
                                self.ui.write(E.EV_REL, relative, speed if value > 0 else -speed)
                        self.ui.syn()
                        if now - last_scroll >= 0.12:
                            for axis, relative in ((E.ABS_RY, E.REL_WHEEL), (E.ABS_RX, E.REL_HWHEEL)):
                                value = self.axes.get(axis, 0)
                                if abs(value) > 0.35:
                                    self.ui.write(E.EV_REL, relative, -1 if value > 0 else 1)
                            self.ui.syn()
                            last_scroll = now
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
                with self.lock:
                    self.release()
                    if self.pad:
                        self.pad.close()
                    self.mapping.drop()
                    self.pad = None
                    self.os_mode = False
                    self.desktop = False
                    self.publish_mode(force=True)
                self.stop.wait(1)

    def serve(self):
        directory = runtime_directory()
        lockfile = (directory / "daemon.lock").open("a")
        fcntl.flock(lockfile, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = directory / "control.sock"
        path.unlink(missing_ok=True)
        server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        server.bind(str(path))
        path.chmod(0o600)
        server.listen(8)
        server.settimeout(0.5)
        self.mapping.start(directory / 'mapper.sock')
        self.focus.start()
        thread = threading.Thread(target=self.gamepad_loop, daemon=True)
        thread.start()
        try:
            while not self.stop.is_set():
                try:
                    client, _ = server.accept()
                except socket.timeout:
                    continue
                with client:
                    client.settimeout(0.5)
                    try:
                        _, uid, _ = struct.unpack("3i", client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
                        if uid != os.getuid():
                            raise ValueError("Wrong IPC user")
                        data = bytearray()
                        while b"\n" not in data:
                            chunk = client.recv(4096)
                            if not chunk or len(data) + len(chunk) > 32768:
                                raise ValueError("Invalid IPC frame")
                            data.extend(chunk)
                        result = self.handle(json.loads(data.split(b"\n", 1)[0]))
                    except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.SubprocessError):
                        result = {"ok": False, "error": "Control request failed"}
                    try:
                        client.sendall(json.dumps(result).encode() + b"\n")
                    except OSError:
                        pass
        finally:
            self.stop.set()
            for job in self.jobs.values():
                job["cancel"].set()
            thread.join()
            self.input_worker.shutdown(wait=True, cancel_futures=True)
            self.focus.close()
            self.release()
            if self.pad:
                self.pad.close()
            if self.game_back_pad:
                self.game_back_pad.close()
            if self.paddles:
                self.paddles.close()
            self.ui.close()
            self.typing.close()
            self.mapping.close()
            server.close()
            path.unlink(missing_ok=True)
            lockfile.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-pad", action="store_true", help="Use only an explicitly named synthetic fixture pad")
    controls = Controls(parser.parse_args().test_pad)
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda *_: controls.stop.set())
    controls.serve()
