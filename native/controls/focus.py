"""Track only the compositor's active window address, never titles or input.

Hyprland's documented event socket avoids a synchronous compositor round trip
for each character. A disconnected/unseeded monitor refuses input. Other event
contents are discarded without logging or persistent storage.
"""
import os
from pathlib import Path
import re
import socket
import subprocess
import threading
from odin_controls import active_target


class FocusTracker:
    def __init__(self):
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.connected = False
        self.address = None
        self.generation = 0
        self.thread = None

    def current(self):
        with self.lock:
            if self.stop.is_set() or not self.connected or not self.address:
                raise RuntimeError("Compositor focus monitor unavailable")
            return self.address

    def ready(self):
        with self.lock:
            return self.connected and not self.stop.is_set()

    def accept(self, line):
        if not line.startswith(b"activewindowv2>>"):
            return
        raw = line.partition(b">>")[2].strip()
        with self.lock:
            self.generation += 1
            # Active-window events use an address without the 0x prefix.
            if raw.startswith(b"0x"):
                raw = raw[2:]
            self.address = "0x" + raw.decode("ascii") if re.fullmatch(b"[0-9a-fA-F]+", raw) and raw != b"0" else None

    def seed(self, generation, address):
        with self.lock:
            if self.stop.is_set():
                return
            if self.generation == generation:
                self.address = address
            self.connected = True

    def invalidate(self):
        with self.lock:
            self.connected = False
            self.address = None

    def suspend(self):
        with self.lock:
            self.connected = False

    def start(self):
        self.thread = threading.Thread(target=self.run, name="odin-focus", daemon=True)
        self.thread.start()

    def run(self):
        while not self.stop.is_set():
            try:
                signature = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE", "")
                if not signature or "/" in signature:
                    raise RuntimeError("Desktop session unavailable")
                path = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")) / "hypr" / signature / ".socket2.sock"
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                    client.settimeout(0.2)
                    client.connect(str(path))
                    # Connect before seeding, so changes during the synchronous
                    # snapshot stay queued and are applied before readiness.
                    with self.lock:
                        generation = self.generation
                    try:
                        address = active_target()
                    except RuntimeError:
                        address = None
                    pending = b""
                    client.setblocking(False)
                    while True:
                        try:
                            chunk = client.recv(4096)
                        except BlockingIOError:
                            break
                        if not chunk:
                            raise OSError("Compositor event socket closed")
                        pending += chunk
                        if len(pending) > 65536:
                            raise ValueError("Compositor event frame too large")
                        while b"\n" in pending:
                            line, pending = pending.split(b"\n", 1)
                            self.accept(line)
                    if not pending:
                        self.seed(generation, address)
                    client.settimeout(0.2)
                    while not self.stop.is_set():
                        try:
                            chunk = client.recv(4096)
                        except socket.timeout:
                            continue
                        if not chunk:
                            raise OSError("Compositor event socket closed")
                        pending += chunk
                        if len(pending) > 65536:
                            raise ValueError("Compositor event frame too large")
                        while b"\n" in pending:
                            line, pending = pending.split(b"\n", 1)
                            self.accept(line)
                        if pending:
                            # A fragmented focus event may already announce a
                            # change. Refuse input until the frame is complete.
                            self.suspend()
                        else:
                            self.seed(generation, address)
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
                self.invalidate()
                self.stop.wait(0.5)
        self.invalidate()

    def close(self):
        self.stop.set()
        if self.thread:
            self.thread.join()
        self.invalidate()
