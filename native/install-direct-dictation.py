#!/usr/bin/env python3
"""Install direct Voxtype dictation bindings and configure Voxtype's built-in Quickshell OSD."""
import ast
import datetime
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess


def command(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.PIPE, timeout=12).strip()


def has_luddite_style():
    try:
        styles = command('voxtype', 'info', 'styles')
    except (OSError, subprocess.SubprocessError):
        return False
    return 'luddite' in styles.split()


def install():
    if os.geteuid() == 0 or platform.machine() != 'aarch64':
        raise SystemExit('Run as the Portal desktop user')
    if Path('/sys/firmware/devicetree/base/model').read_bytes().rstrip(b'\0') != b'AYN Odin 2 Portal':
        raise SystemExit('AYN Odin 2 Portal required')
    home, source = Path.home(), Path(__file__).resolve().parent
    runtime = Path(os.environ['XDG_RUNTIME_DIR'])
    if (runtime / 'voxtype/state').read_text().strip() != 'idle':
        raise SystemExit('Voxtype is busy; leave the current dictation undisturbed')
    bins = home / '.local/bin'
    files = {
        bins / 'odin-dictation': (source / 'odin-dictation').read_bytes(),
    }
    ast.parse(files[bins / 'odin-dictation'])
    lua = home / '.config/hypr/odin-dictation.lua'
    lua_text = '''-- Direct dictation uses the ordinary local Voxtype daemon and built-in Quickshell OSD.
local command = os.getenv("HOME") .. "/.local/bin/odin-dictation "
hl.unbind("SUPER + CTRL + X")
o.bind("SUPER + CTRL + X", "Toggle dictation", command .. "toggle")
hl.unbind("F9")
o.bind("F9", "Start dictation (push-to-talk)", command .. "start")
o.bind("F9", "Stop dictation (push-to-talk)", command .. "stop", { release = true })

-- Omarchy r7634 binds Alt + Space to stock dictation; keep it for applications.
hl.unbind("ALT + SPACE")
'''
    files[lua] = lua_text.encode()
    hypr = home / '.config/hypr/hyprland.lua'
    require = 'require("hypr.odin-dictation")'
    if require not in hypr.read_text():
        files[hypr] = (hypr.read_text().rstrip() + '\n\n' + require + '\n').encode()
    retired = (
        bins / 'voxtype-osd',
        home / '.local/share/odin-controls/dictation.py',
        home / '.config/omarchy/plugins/techluddite.odin-ui/Dictation.qml',
    )
    backup = home / '.local/state/odin-direct-dictation/backups' / datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    backup.mkdir(parents=True, mode=0o700)
    paths = [*files, *retired, home / '.config/voxtype/config.toml']
    records = []
    for path in paths:
        if path.is_symlink():
            raise SystemExit('Refusing to replace symlink: ' + str(path))
        saved = backup / path.relative_to(home)
        if path.exists():
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, saved)
        records.append({'path': str(path.relative_to(home)), 'existed': path.exists()})
    (backup / 'paths.json').write_text(json.dumps(records, indent=2) + '\n')
    was_active = command('systemctl', '--user', 'show', 'voxtype.service', '-p', 'ActiveState', '--value') == 'active'
    settings = [
        ('osd.enabled', 'true'),
        ('osd.frontend', 'quickshell'),
        ('output.notification.on_recording_start', 'false'),
        ('output.notification.on_recording_stop', 'false'),
    ]
    if has_luddite_style():
        settings.append(('osd.style', 'luddite'))
    try:
        command('systemctl', '--user', 'stop', 'voxtype.service')
        for path, payload in files.items():
            if path.exists() and path.read_bytes() == payload:
                continue
            staged = path.with_name(path.name + '.new')
            staged.write_bytes(payload)
            staged.chmod(0o755 if path.parent == bins else 0o644)
            staged.replace(path)
        for path in retired:
            path.unlink(missing_ok=True)
        for key, value in settings:
            command('voxtype', 'config', 'set', key, value)
        command('hyprctl', 'reload')
        if command('hyprctl', 'configerrors').strip():
            raise RuntimeError('Hyprland configuration failed validation')
        command('systemctl', '--user', 'start', 'voxtype.service')
    except BaseException:
        command('systemctl', '--user', 'stop', 'voxtype.service')
        for item in reversed(records):
            target = home / item['path']
            if item['existed']:
                shutil.copy2(backup / item['path'], target)
            else:
                target.unlink(missing_ok=True)
        command('hyprctl', 'reload')
        if was_active:
            command('systemctl', '--user', 'start', 'voxtype.service')
        raise
    print('Direct dictation installed; microphone remains idle. Backup:', backup)


if __name__ == '__main__':
    install()
