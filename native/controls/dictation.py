#!/usr/bin/env python3
"""Compact native HUD for the ordinary Voxtype daemon; never opens a mic.

Reads only Voxtype state and its 16-byte level summaries (not PCM or words).
The protocol is credited to Peter Jackson/Voxtype in docs/direct-dictation.md.
"""
import math
import os
from pathlib import Path
import signal
import socket
import struct
import subprocess
import time

import gi
gi.require_version('Gio', '2.0')
from gi.repository import Gio, GLib
from ui_bridge import View

STATES = {'idle', 'recording', 'transcribing', 'streaming', 'loading'}
FRAME = struct.Struct('=Ifff')


def decode_frames(data):
    """Return validated peak dBFS values and an incomplete trailing frame."""
    count = len(data) // FRAME.size
    peaks = []
    for offset in range(0, count * FRAME.size, FRAME.size):
        _, low, high, db = FRAME.unpack_from(data, offset)
        if all(math.isfinite(v) for v in (low, high, db)) and -1.1 <= low <= high <= 1.1:
            peaks.append(max(-120.0, min(0.0, db)))
    return peaks, data[count * FRAME.size:]


def read_state(directory):
    try:
        with (directory / 'state').open() as stream:
            value = stream.read(32).strip()
        return value if value in STATES else 'idle'
    except OSError:
        return 'idle'


class Dictation(Gio.Application):
    def __init__(self):
        super().__init__(application_id='org.techluddite.OdinDictationHUD')
        self.directory = Path(os.environ['XDG_RUNTIME_DIR']) / 'voxtype'
        self.frontend = None
        self.client = None
        self.pending = b''
        self.phase = 'idle'
        self.changed = time.monotonic()
        self.last_frame = 0
        self.peak = -120.0
        self.last_connect = 0
        self.connect('activate', self.activate)
        self.connect('shutdown', self.shutdown)

    def activate(self, *_):
        if self.frontend:
            return
        self.frontend = View(self, 'dictation', 'Dictation', {'cancel': self.cancel}, self.metadata)
        self.frontend.present()
        GLib.timeout_add(50, self.tick)

    def cancel(self):
        subprocess.run(['voxtype', 'record', 'cancel'], timeout=3,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def metadata(self):
        return dict(phase=self.phase, seconds=int(time.monotonic() - self.changed),
                    peak_db=self.peak, signal=time.monotonic() - self.last_frame < 1,
                    quiet=self.phase == 'recording' and time.monotonic() - self.changed > 2
                          and (time.monotonic() - self.last_frame > 1 or self.peak < -65))

    def disconnect_audio(self):
        if self.client:
            self.client.close()
        self.client = None
        self.pending = b''

    def levels(self, now):
        if self.client is None and now - self.last_connect > 1:
            self.last_connect = now
            client = socket.socket(socket.AF_UNIX)
            client.settimeout(.05)
            try:
                client.connect(str(self.directory / 'audio.sock'))
                _, uid, _ = struct.unpack('3i', client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
                if uid != os.getuid():
                    raise OSError('Unexpected audio-level peer')
                client.setblocking(False)
                self.client = client
            except OSError:
                client.close()
        if self.client:
            try:
                data = self.client.recv(16384)
                if not data:
                    self.disconnect_audio()
                    return
                peaks, self.pending = decode_frames(self.pending + data)
                if peaks and self.phase == 'recording':
                    self.peak = max(peaks)
                    self.last_frame = now
            except BlockingIOError:
                pass
            except OSError:
                self.disconnect_audio()

    def tick(self):
        now = time.monotonic()
        phase = read_state(self.directory)
        if phase != self.phase:
            self.phase, self.changed = phase, now
            self.peak, self.last_frame = -120.0, 0
        self.levels(now)
        if now - self.last_frame > .25:
            self.peak = max(-120, self.peak - 3)
        return True

    def shutdown(self, *_):
        self.disconnect_audio()
        # Never leave an invisible recording or pending insertion behind.
        if read_state(self.directory) in {'recording', 'transcribing', 'streaming', 'loading'}:
            try:
                self.cancel()
            except (OSError, subprocess.SubprocessError):
                pass


if __name__ == '__main__':
    app = Dictation()
    for sig in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, lambda: (app.quit(), False)[1])
    raise SystemExit(app.run([]))
