#!/usr/bin/env python3
"""Install the Portal controls broker, panel UI and Luddite-OSK binding.

Backs up every file it changes and restores files and service states on failure.
Retires the early Odin Voice, split-keyboard, and stock moarchy-keyboard
wrappers in favor of native Omavoice and Luddite-OSK.
"""
import ast
import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

SERVICES = ("odin-controls.service",)
RETIRED_SERVICES = ("odin-split-keyboard.service",)
RETIRED_FILES = (
    ".local/bin/odin-split-keyboard",
    ".local/share/applications/odin-split-keyboard.desktop",
    ".config/systemd/user/odin-split-keyboard.service",
    ".local/share/odin-controls/keyboard.py",
    ".local/share/odin-controls/stock-keyboard-toggle",
    ".local/bin/omarchy-mobile-toggle-keyboard",
    ".local/share/odin-controls/licenses/gtk4-layer-shell-MIT.txt",
    ".local/bin/odin-voice",
    ".local/share/applications/odin-voice.desktop",
    ".local/share/odin-controls/voice.py",
    ".local/share/odin-controls/test_voice.py",
    ".config/odin-controls/voxtype-local.toml",
    ".local/bin/odin-stock-keyboard",
    ".local/share/applications/odin-stock-keyboard.desktop",
    ".local/bin/voxtype-osd",
    ".local/share/odin-controls/dictation.py",
)


def main():
    if os.geteuid() == 0:
        raise SystemExit("Run as the desktop user")
    source = Path(__file__).resolve().parent
    task_home = Path.home()
    if (task_home / ".config/odin-controls/native-mapper.json").exists():
        raise SystemExit("Controller test build active; roll it back before the ordinary controls installer")
    target = task_home / ".local/share/odin-controls"
    bins = task_home / ".local/bin"
    ui_source = source / "ui"
    ui_target = task_home / ".config/omarchy/plugins/techluddite.odin-ui"
    ui_assets = sorted(ui_source.glob("*.qml")) + [ui_source / "manifest.json", ui_source / "LICENSE"]
    if len(ui_assets) < 8 or not all(path.is_file() for path in ui_assets):
        raise SystemExit("Omarchy-native UI bundle is incomplete")
    hypr = task_home / ".config/hypr"
    config = hypr / "hyprland.lua"
    require = 'require("hypr.odin-controls")'
    backup = task_home / ".local/state/odin-harness-controls/backups" / datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    # Validate sources and integration anchors before stopping any service.
    assets = sorted((source / "controls").glob("*.py"))
    required = {"odin_controls.py", "daemon.py", "injector.py", "focus.py", "panel.py", "cli.py", "modes.py", "layout.py", "mode_toast.py", "ui_bridge.py"}
    if not required.issubset({asset.name for asset in assets}):
        raise SystemExit("Controls bundle is incomplete")
    for asset in assets:
        ast.parse(asset.read_text(), filename=str(asset))
    for name in (*SERVICES, "gamepad-input.lua"):
        if not (source / name).is_file():
            raise SystemExit("Controls bundle is incomplete")
    original_config = config.read_text()
    for command in ("systemctl", "hyprctl", "desktop-file-validate", "timeout"):
        if not shutil.which(command):
            raise SystemExit("Missing controls installation prerequisite")
    prior = {}
    for service in (*SERVICES, *RETIRED_SERVICES):
        prior[service] = {field: subprocess.run(["systemctl", "--user", verb, service], capture_output=True, text=True).stdout.strip()
                          for field, verb in (("enabled", "is-enabled"), ("active", "is-active"))}
        if prior[service]["enabled"] not in {"enabled", "disabled", "not-found", ""}:
            raise SystemExit("Project service has a nonstandard enable state; review it before installation")
    changed = []
    backup.mkdir(parents=True, exist_ok=True, mode=0o700)
    (backup / "services.json").write_text(json.dumps(prior, indent=2) + "\n")
    (backup / "services.json").chmod(0o600)

    def remember(dest):
        if dest in changed:
            return
        saved = backup / "files" / dest.relative_to(task_home)
        if dest.exists() or dest.is_symlink():
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dest, saved, follow_symlinks=False)
        changed.append(dest)
        (backup / "paths.json").write_text(json.dumps([str(path.relative_to(task_home)) for path in changed], indent=2) + "\n")
        (backup / "paths.json").chmod(0o600)

    def write(dest, contents, executable=False):
        remember(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        temporary = dest.with_name(dest.name + ".odin-install-tmp")
        temporary.write_bytes(contents if isinstance(contents, bytes) else contents.encode())
        temporary.chmod(0o755 if executable else 0o644)
        temporary.replace(dest)

    def install(src, dest, executable=False):
        write(dest, src.read_bytes(), executable)

    def rollback():
        # Services must not read a mixture of restored and new modules.
        for service in (*SERVICES, *RETIRED_SERVICES):
            subprocess.run(["systemctl", "--user", "stop", service], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for dest in reversed(changed):
            saved = backup / "files" / dest.relative_to(task_home)
            dest.unlink(missing_ok=True)
            if saved.exists() or saved.is_symlink():
                shutil.copy2(saved, dest, follow_symlinks=False)
        subprocess.run(["systemctl", "--user", "daemon-reload"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for service, state in prior.items():
            verb = "enable" if state["enabled"] == "enabled" else "disable"
            subprocess.run(["systemctl", "--user", verb, service], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if state["active"] == "active":
                subprocess.run(["systemctl", "--user", "start", service], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["hyprctl", "reload"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    try:
        for asset in ui_assets:
            install(asset, ui_target / asset.name)
        remember(task_home / ".config/omarchy/shell.json")
        subprocess.run(["omarchy-shell", "shell", "rescanPlugins"], check=True, capture_output=True, timeout=8)
        subprocess.run(["omarchy-shell", "shell", "enablePlugin", "techluddite.odin-ui", "{}"], check=True, capture_output=True, timeout=8)
        ready = subprocess.run(["omarchy-shell", "odin-native", "status"], check=True, capture_output=True, text=True, timeout=8)
        json.loads(ready.stdout)
        for asset in assets:
            install(asset, target / asset.name)
        for name, module in {"odin-controls-daemon": "daemon.py", "odin-control": "cli.py",
                             "odin-control-panel": "panel.py", "odin-mode-toast": "mode_toast.py"}.items():
            write(bins / name, '#!/bin/sh\nexec /usr/bin/python3 "$HOME/.local/share/odin-controls/' + module + '" "$@"\n', True)
        for service in SERVICES:
            install(source / service, task_home / ".config/systemd/user" / service)
        write(hypr / "odin-controls.lua", '''-- Super+I toggles Luddite-OSK unless overridden later in hyprland.lua.
hl.unbind("SUPER + I")
o.bind("SUPER + I", "Toggle on-screen keyboard", "omarchy-shell luddite-osk toggle")
''')
        for name in RETIRED_SERVICES:
            if prior[name]["enabled"] not in {"not-found", ""}:
                subprocess.run(["systemctl", "--user", "disable", "--now", name], check=True, capture_output=True)
        for name in RETIRED_FILES:
            if (task_home / name).exists() or (task_home / name).is_symlink():
                remember(task_home / name)
                (task_home / name).unlink()
        install(source / "gamepad-input.lua", hypr / "odin-gamepad-input.lua")
        gamepad_require = 'require("hypr.odin-gamepad-input")'
        if gamepad_require not in config.read_text():
            write(config, config.read_text().rstrip() + '\n' + gamepad_require + '\n')
        if require not in original_config:
            write(config, config.read_text().rstrip() + '\n\n-- Portal gamepad integration.\n' + require + '\n')
        dest = task_home / ".local/share/applications/odin-control-panel.desktop"
        write(dest, "[Desktop Entry]\nType=Application\nName=Odin Controls\nExec=odin-control-panel\nIcon=input-gaming\nTerminal=false\nCategories=Utility;\n")
        subprocess.run(["desktop-file-validate", str(dest)], check=True)
        subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
        for service in SERVICES:
            subprocess.run(["systemctl", "--user", "enable", service], check=True)
            subprocess.run(["systemctl", "--user", "restart", service], check=True)
        # A successful systemd spawn alone does not establish Python readiness.
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            health = subprocess.run([str(bins / "odin-control"), "status"], capture_output=True, text=True, timeout=3)
            active = all(subprocess.run(["systemctl", "--user", "is-active", "--quiet", service]).returncode == 0 for service in SERVICES)
            try:
                monitor_ready = health.returncode == 0 and json.loads(health.stdout).get("focus_monitor") is True
            except ValueError:
                monitor_ready = False
            if monitor_ready and active:
                break
            time.sleep(0.2)
        else:
            raise RuntimeError("Controls services did not become ready")
        subprocess.run(["hyprctl", "reload"], check=True, stdout=subprocess.DEVNULL)
        errors = subprocess.check_output(["hyprctl", "configerrors"], text=True)
        if errors.strip() not in {"", "ok"}:
            raise RuntimeError("Hyprland reports a configuration error")
    except BaseException:
        rollback()
        raise SystemExit("Controls installation failed; files and prior service states restored") from None
    print("User-owned controls installed; retired Odin Voice and legacy keyboard wrappers removed")


if __name__ == "__main__":
    main()
