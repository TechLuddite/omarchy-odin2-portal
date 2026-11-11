#!/usr/bin/env python3
"""Exercise the real UI Backend socket in an isolated HOME/runtime and bus.

No input devices, microphone, session bus or real UI bridge are used. Quickshell
crash reporting and core output are disabled only for these test subprocesses.
Use --expect-crash with the old Backend as a regression negative control.
"""
import argparse
import json
import os
from pathlib import Path
import resource
import socket
import subprocess
import tempfile
import time


SHELL = """import QtQuick
import Quickshell
ShellRoot {
  Backend { id: backend; channel: "fixture"; opened: true }
  Timer {
    interval: 1000
    running: true
    onTriggered: {
      if (backend.connected || backend.opened)
        throw new Error("Connection did not close")
      console.log("SOCKET DISCONNECT PASS")
      Qt.quit()
    }
  }
}
"""


def disable_core():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def check_scenario(backend, binary, scenario):
    with tempfile.TemporaryDirectory(prefix="portal-socket-check-") as directory:
        root = Path(directory)
        runtime = root / "runtime"
        runtime.mkdir(mode=0o700)
        (runtime / "odin-native-ui").mkdir()
        (root / "Backend.qml").write_bytes(backend.read_bytes())
        (root / "shell.qml").write_text(SHELL)
        env = {
            **os.environ,
            "HOME": str(root),
            "XDG_RUNTIME_DIR": str(runtime),
            "XDG_CONFIG_HOME": str(root / "config"),
            "XDG_STATE_HOME": str(root / "state"),
            "XDG_CACHE_HOME": str(root / "cache"),
            "DBUS_SESSION_BUS_ADDRESS": "unix:path=/nonexistent",
            "QT_QPA_PLATFORM": "offscreen",
            "QT_QUICK_BACKEND": "software",
            "QT_QPA_PLATFORMTHEME": "",
            "QT_QUICK_CONTROLS_STYLE": "Basic",
            "QS_DISABLE_CRASH_HANDLER": "1",
        }
        for name in (
            "DISPLAY", "WAYLAND_DISPLAY", "HYPRLAND_INSTANCE_SIGNATURE",
            "QS_CONFIG_PATH", "QS_CONFIG_NAME",
        ):
            env.pop(name, None)

        server = None
        process = None
        try:
            if scenario == "peer-close":
                server = socket.socket(socket.AF_UNIX)
                server.bind(str(runtime / "odin-native-ui/fixture.sock"))
                server.listen(1)
                server.settimeout(3)
            process = subprocess.Popen(
                [binary, "--no-color", "-p", str(root / "shell.qml")],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                preexec_fn=disable_core,
            )
            if server:
                client, _ = server.accept()
                with client:
                    client.sendall(b'{"meta":{"phase":"idle"}}\n')
                    time.sleep(0.2)
            output = process.communicate(timeout=4)[0]
            return {
                "scenario": scenario,
                "exit": process.returncode,
                "passed": process.returncode == 0 and "SOCKET DISCONNECT PASS" in output,
                "log": output,
            }
        finally:
            if process and process.poll() is None:
                process.kill()
                process.communicate()
            if server:
                server.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", required=True, type=Path)
    parser.add_argument("--binary", required=True)
    parser.add_argument("--expect-crash", action="store_true")
    args = parser.parse_args()
    results = [
        check_scenario(args.backend, args.binary, scenario)
        for scenario in ("peer-close", "refused")
    ]
    print(json.dumps(results, indent=2))
    if args.expect_crash:
        passed = results[0]["exit"] == -11 and results[1]["passed"]
    else:
        passed = all(result["passed"] for result in results)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
