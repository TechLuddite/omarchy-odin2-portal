"""Private, bounded UI state bridge to the Omarchy QML plugin.

No audio, key events or shell commands cross this protocol. Capture backends
keep ownership of their processes and stop when their visible frontend is lost.
"""
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import time
from gi.repository import GLib

VIEWS = {'controls', 'voice', 'dictation', 'microphone', 'microphone-alsa', 'microphone-processed'}


class Value:
    def __init__(self, view, name, label='', sensitive=True, active=False):
        self.view, self.name = view, name
        view.values[name] = dict(label=label, sensitive=sensitive, active=active,
                                 fraction=0, text='', error=False)

    @property
    def state(self):
        return self.view.values[self.name]

    def set_label(self, value): self.state['label'] = str(value)
    def get_label(self): return self.state['label']
    def set_sensitive(self, value): self.state['sensitive'] = bool(value)
    def set_active(self, value): self.state['active'] = bool(value)
    def get_active(self): return self.state['active']
    def set_fraction(self, value): self.state['fraction'] = max(0, min(1, value))
    def set_text(self, value): self.state['text'] = str(value)
    def get_buffer(self): return self
    def add_css_class(self, name): self.state['error'] = name == 'error'
    def remove_css_class(self, name): self.state['error'] = False


class Window:
    def __init__(self, view): self.view = view
    def present(self): self.view.present()
    def set_visible(self, visible):
        if visible: self.present()
        else: self.view.application.quit()


class View:
    def __init__(self, application, channel, title, actions, metadata=lambda: {}):
        if channel not in VIEWS:
            raise ValueError('Unknown UI channel')
        self.application, self.channel, self.title = application, channel, title
        self.actions, self.metadata = actions, metadata
        self.values = {}
        self.window = Window(self)
        self.client = None
        self.started = time.monotonic()
        self.heartbeat = 0
        self.last = None
        self.pending = b''
        self.alive = True
        self.directory = Path(os.environ.get('XDG_RUNTIME_DIR', f'/run/user/{os.getuid()}')) / 'odin-native-ui'
        self.directory.mkdir(mode=0o700, exist_ok=True)
        if self.directory.is_symlink() or self.directory.stat().st_uid != os.getuid():
            raise RuntimeError('Unsafe UI directory')
        self.directory.chmod(0o700)
        self.path = self.directory / (channel + '.sock')
        if self.path.is_symlink():
            raise RuntimeError('Unsafe UI socket')
        if self.path.exists():
            with socket.socket(socket.AF_UNIX) as probe:
                try:
                    probe.connect(str(self.path))
                except (ConnectionRefusedError, FileNotFoundError):
                    self.path.unlink(missing_ok=True)
                else:
                    raise RuntimeError('UI backend already running')
        self.server = socket.socket(socket.AF_UNIX)
        self.server.bind(str(self.path))
        self.path.chmod(0o600)
        self.server.listen(1)
        self.server.setblocking(False)
        self.server_watch = GLib.io_add_watch(self.server.fileno(), GLib.IO_IN, self.accept)
        self.client_watch = None
        self.timer = GLib.timeout_add(50, self.publish)
        application.hold()
        application.connect('shutdown', self.shutdown)

    def value(self, name, label='', **fields):
        return Value(self, name, label, **fields)

    @property
    def visible(self):
        return self.client is not None and 0 <= time.monotonic() - self.heartbeat < 2

    def present(self):
        subprocess.run(['omarchy-shell', 'odin-native', 'open', self.channel],
                       check=True, timeout=5, stdout=subprocess.DEVNULL)

    def accept(self, *_):
        client, _ = self.server.accept()
        _, uid, _ = struct.unpack('3i', client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        if uid != os.getuid() or self.client is not None:
            client.close()
            return True
        self.client = client
        client.setblocking(False)
        self.last = None
        self.client_watch = GLib.io_add_watch(client.fileno(), GLib.IO_IN | GLib.IO_HUP | GLib.IO_ERR, self.read)
        return True

    def read(self, _fd, condition):
        if condition & (GLib.IO_HUP | GLib.IO_ERR):
            self.application.quit()
            return False
        try:
            data = self.client.recv(4096)
            if not data or len(self.pending) + len(data) > 8192:
                raise ValueError('Invalid UI frame')
            self.pending += data
            while b'\n' in self.pending:
                raw, self.pending = self.pending.split(b'\n', 1)
                message = json.loads(raw)
                if not isinstance(message, dict):
                    raise ValueError('Invalid UI message')
                action = message.get('action')
                if action == 'ready':
                    self.heartbeat = time.monotonic()
                elif action == 'close':
                    self.application.quit()
                elif self.visible and action in self.actions:
                    self.actions[action]()
        except (OSError, ValueError, TypeError):
            self.application.quit()
            return False
        return True

    def publish(self):
        if not self.alive:
            return False
        now = time.monotonic()
        if (not self.heartbeat and now - self.started > 6) or (self.heartbeat and now - self.heartbeat > 2.5):
            self.application.quit()
            return False
        if self.client:
            state = json.dumps(dict(title=self.title, widgets=self.values, meta=self.metadata()), ensure_ascii=False)
            # UI text only; no state/transcript is written to disk by this bridge.
            if len(state.encode()) > 60000:
                self.application.quit()
                return False
            if state != self.last:
                try:
                    self.client.sendall((state + '\n').encode())
                    self.last = state
                except (OSError, BlockingIOError):
                    self.application.quit()
        return True

    def shutdown(self, *_):
        self.alive = False
        context = GLib.MainContext.default()
        for identity in (self.server_watch, self.client_watch, self.timer):
            source = context.find_source_by_id(identity) if identity else None
            if source: source.destroy()
        if self.client: self.client.close()
        self.server.close()
        self.path.unlink(missing_ok=True)
