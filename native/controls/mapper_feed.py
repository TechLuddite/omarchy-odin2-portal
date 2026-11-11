"""Private raw-event transport from the pad owner to the existing mapper.

No virtual input or physical device opening occurs in this module. The mapper's
original decoder, chord engine, output, config and editor remain authoritative.
"""
import json
import os
import socket
import struct


def claimed_tokens(config):
    claimed = {token for binding in config.active_bindings() for token in binding.combo}
    return sorted(claimed | {source for source, target in config.aliases.items() if target in claimed})


class MappingFeed:
    def __init__(self):
        self.server = self.peer = None
        self.path = None
        self.pending = b''
        self.configured = False
        self.state = dict(enabled=False, paused=True, bound=[])

    @property
    def pointer_allowed(self):
        return self.peer is not None and self.state['enabled'] and not self.state['paused']

    @property
    def bound_tokens(self):
        return set(self.state['bound'])

    def start(self, path):
        self.path = path
        path.unlink(missing_ok=True)
        self.server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.server.bind(str(path))
        path.chmod(0o600)
        self.server.listen(1)
        self.server.setblocking(False)

    def drop(self):
        if self.peer: self.peer.close()
        self.peer = None
        self.pending = b''
        self.configured = False
        self.state = dict(enabled=False, paused=True, bound=[])

    def send(self, message):
        if not self.peer: return
        try:
            payload = json.dumps(message, separators=(',', ':')).encode() + b'\n'
            # A slow/disconnected consumer must reconnect and resynchronize.
            if self.peer.send(payload) != len(payload): self.drop()
        except OSError:
            self.drop()

    def poll(self, snapshot):
        if not self.server: return
        try:
            peer, _ = self.server.accept()
        except BlockingIOError:
            peer = None
        if peer:
            _, uid, _ = struct.unpack('3i', peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            if uid != os.getuid() or self.peer:
                peer.close()
            else:
                self.peer = peer
                peer.setblocking(False)
                self.send(snapshot())
        if not self.peer: return
        try:
            data = self.peer.recv(8192)
            if not data or len(self.pending) + len(data) > 16384:
                self.drop()
                return
            self.pending += data
            while b'\n' in self.pending:
                line, self.pending = self.pending.split(b'\n', 1)
                state = json.loads(line)
                if (not isinstance(state, dict) or type(state.get('enabled')) is not bool
                        or type(state.get('paused')) is not bool or not isinstance(state.get('bound'), list)
                        or len(state['bound']) > 256
                        or any(not isinstance(t, str) or len(t) > 64 for t in state['bound'])):
                    raise ValueError('Invalid mapper state')
                self.state = {k: state[k] for k in ('enabled', 'paused', 'bound')}
                self.configured = True
        except BlockingIOError:
            pass
        except (OSError, ValueError, TypeError):
            self.drop()

    def close(self):
        self.drop()
        if self.server: self.server.close()
        if self.path: self.path.unlink(missing_ok=True)


def mapper_classes(plugin):
    """Use Parminder Klair's installed engine with a broker-backed input pad."""
    import sys
    sys.path.insert(0, str(plugin))
    from engine import cli
    from engine.daemon import Daemon
    from engine.devices import Gamepad, DeviceGone
    from engine.buttons import button_for_key_code
    from types import SimpleNamespace
    from pathlib import Path

    class BrokerPad(Gamepad):
        def __init__(self, config):
            self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                self.socket.settimeout(2)
                self.socket.connect(str(Path(os.environ['XDG_RUNTIME_DIR']) / 'odin-controls/mapper.sock'))
                _, uid, _ = struct.unpack('3i', self.socket.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
                if uid != os.getuid(): raise OSError('Wrong broker owner')
                self.pending = b''
                while b'\n' not in self.pending:
                    chunk = self.socket.recv(8192)
                    if not chunk or len(self.pending) + len(chunk) > 32768: raise OSError('Missing pad snapshot')
                    self.pending += chunk
                line, self.pending = self.pending.split(b'\n', 1)
                state = json.loads(line)
                if not state.get('connected'): raise OSError('Physical pad unavailable')
                self.name, self.path = state['name'], state['path']
                if config.device['match'] and not any(p in self.name.lower() for p in config.device['match']):
                    raise OSError('Broker pad does not match saved device selection')
                self.info = SimpleNamespace(abs_info={int(k): v for k, v in state['axes'].items()})
                self.grabbed = False
                self.aliases = config.aliases
                self.trigger_threshold = config.setting('trigger_threshold')
                self.stick_threshold = config.setting('stick_threshold')
                self._axis_state = {}
                self.held = {button_for_key_code(c) for c in state['keys']}
                for code, info in self.info.abs_info.items():
                    for token, pressed in self._decode_abs(code, info['value']):
                        if pressed: self.held.add(token)
                self.warming = bool(self.held)
                self.socket.setblocking(False)
            except BaseException:
                self.socket.close()
                raise

        def fileno(self): return self.socket.fileno()
        def close(self): self.socket.close()

        def read(self):
            try:
                data = self.socket.recv(16384)
            except BlockingIOError:
                data = None
            except OSError as error:
                raise DeviceGone(self.path) from error
            if data == b'': raise DeviceGone(self.path)
            if data: self.pending += data
            if len(self.pending) > 65536: raise DeviceGone(self.path)
            events = []
            while b'\n' in self.pending:
                line, self.pending = self.pending.split(b'\n', 1)
                message = json.loads(line)
                if message.get('reset'): raise DeviceGone(self.path)
                for kind, code, value in message.get('events', []):
                    decoded = ([(button_for_key_code(code), bool(value))] if kind == 1 and value in (0, 1)
                               else self._decode_abs(code, value) if kind == 3 else [])
                    for token, pressed in decoded:
                        if pressed: self.held.add(token)
                        else: self.held.discard(token)
                        if not self.warming: events.append((self._alias(token), pressed))
                        if not self.held: self.warming = False
            return events

    class BrokerDaemon(Daemon):
        def feedback(self):
            for pad in self.pads.values():
                state = dict(enabled=self.config.enabled, paused=self.paused, bound=claimed_tokens(self.config))
                try:
                    payload = json.dumps(state).encode() + b'\n'
                    if pad.socket.send(payload) != len(payload): raise OSError('Mapper state backpressure')
                except OSError:
                    self._drop_pad(pad.path, 'broker-disconnected')
                    break

        def emit_state(self):
            self.feedback()
            super().emit_state()

        def rescan(self):
            import time
            self._last_scan = time.monotonic()
            if self.pads:
                self.feedback()
                return
            try: pad = BrokerPad(self.config)
            except (OSError, ValueError, KeyError): return
            self.pads[pad.path] = pad
            self.engine.reset()
            self.emit('connected', path=pad.path, name=pad.name, grabbed=False, buttons=[])
            self.emit_state()
            # A snapshot and the first event can arrive in one recv(). Process
            # already-buffered frames without waiting for a second physical event.
            if b'\n' in pad.pending: self._pump(pad, time.monotonic())

        def _apply_reload(self):
            # Reload aliases/axis thresholds together with bindings. Reconnect
            # seeds held state and prevents a newly saved binding firing mid-hold.
            for path in list(self.pads): self._drop_pad(path, 'reconfigured')
            super()._apply_reload()

    return BrokerPad, BrokerDaemon


def mapper_main(argv, plugin):
    _, daemon = mapper_classes(plugin)
    from engine import cli
    cli.Daemon = daemon
    return cli.main(argv)
