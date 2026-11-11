#!/usr/bin/env python3
"""Install direct Voxtype controls and the small Omarchy-native dictation HUD."""
import ast
import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import time


def command(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.PIPE, timeout=12).strip()


def install():
    if os.geteuid() == 0 or platform.machine() != 'aarch64':
        raise SystemExit('Run as the Portal desktop user')
    if Path('/sys/firmware/devicetree/base/model').read_bytes().rstrip(b'\0') != b'AYN Odin 2 Portal':
        raise SystemExit('AYN Odin 2 Portal required')
    home, source = Path.home(), Path(__file__).resolve().parent
    runtime = Path(os.environ['XDG_RUNTIME_DIR'])
    if (runtime / 'voxtype/state').read_text().strip() != 'idle':
        raise SystemExit('Voxtype is busy; leave the current dictation undisturbed')
    ui = home / '.config/omarchy/plugins/techluddite.odin-ui'
    controls = home / '.local/share/odin-controls'
    bins = home / '.local/bin'
    original_module_hashes = {
        ui / 'Service.qml': '62f560de806786b989e59cba1d90b238ed8d7181bf4626f44961246a0a702efa',
        controls / 'ui_bridge.py': '07dacf01c236ce75ada652999f31e1bce5d735b41f71b72f19a2ec6a8fa44977',
    }
    wrapper = '#!/bin/sh\n# Portal native Voxtype HUD\nexec /usr/bin/python3 "$HOME/.local/share/odin-controls/dictation.py"\n'
    files = {
        controls / 'dictation.py': (source / 'controls/dictation.py').read_bytes(),
        controls / 'ui_bridge.py': (source / 'controls/ui_bridge.py').read_bytes(),
        ui / 'Service.qml': (source / 'ui/Service.qml').read_bytes(),
        ui / 'Dictation.qml': (source / 'ui/Dictation.qml').read_bytes(),
        bins / 'voxtype-osd': wrapper.encode(),
        bins / 'odin-dictation': (source / 'odin-dictation').read_bytes(),
    }
    for path, payload in files.items():
        if path.suffix == '.py' or path.name == 'odin-dictation':
            ast.parse(payload)
        if path in original_module_hashes and path.exists():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if path.read_bytes() != payload and digest != original_module_hashes[path]:
                raise SystemExit('Existing user module changed; review before replacing: ' + str(path))
        if path.name in {'voxtype-osd', 'Dictation.qml', 'dictation.py', 'odin-dictation'} and path.exists() and path.read_bytes() != payload:
            raise SystemExit('Existing direct-dictation asset differs; review before replacing: ' + str(path))
    lua = home / '.config/hypr/odin-dictation.lua'
    lua_text = '''-- Direct dictation uses the ordinary local Voxtype daemon and compact HUD.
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
    backup = home / '.local/state/odin-direct-dictation/backups' / datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    backup.mkdir(parents=True, mode=0o700)
    paths = [*files, home / '.config/voxtype/config.toml', home / '.config/omarchy/shell.json']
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
    clients = json.loads(command('hyprctl', '-j', 'clients'))
    mapper_open = any(w.get('class') == 'org.quickshell' and w.get('title') == 'Gamepad Mapping' for w in clients)
    focused = json.loads(command('hyprctl', '-j', 'activewindow'))
    try:
        command('systemctl', '--user', 'stop', 'voxtype.service')
        command('omarchy-shell', 'shell', 'setPluginEnabled', 'techluddite.odin-ui', 'false')
        deadline = time.monotonic() + 6
        while time.monotonic() < deadline:
            try:
                json.loads(command('omarchy-shell', 'odin-native', 'status'))
            except (ValueError, subprocess.SubprocessError):
                break
            time.sleep(.1)
        else:
            raise RuntimeError('Old native UI service did not unload')
        for path, payload in files.items():
            if path.exists() and path.read_bytes() == payload:
                continue
            staged = path.with_name(path.name + '.new')
            staged.write_bytes(payload)
            staged.chmod(0o755 if path.parent == bins else 0o644)
            staged.replace(path)
        for key, value in (('osd.enabled', 'true'), ('output.notification.on_recording_start', 'false'),
                           ('output.notification.on_recording_stop', 'false')):
            command('voxtype', 'config', 'set', key, value)
        command('omarchy-shell', 'shell', 'rescanPlugins')
        command('omarchy-shell', 'shell', 'enablePlugin', 'techluddite.odin-ui', '{}')
        # Qt retains loaded plugin types across rescan/disable; a shell restart
        # is needed to replace this keepLoaded service's compiled component.
        command('omarchy', 'restart', 'shell')
        command('hyprctl', 'reload')
        if command('hyprctl', 'configerrors').strip():
            raise RuntimeError('Hyprland configuration failed validation')
        command('systemctl', '--user', 'start', 'voxtype.service')
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            try:
                state = json.loads(command('omarchy-shell', 'odin-native', 'dictationStatus'))
                if state.get('connected') and state.get('phase') == 'idle':
                    break
            except (ValueError, subprocess.SubprocessError):
                pass
            time.sleep(.2)
        else:
            raise RuntimeError('Dictation HUD did not connect')
        if mapper_open:
            command('omarchy-shell', 'controller', 'open')
        if focused.get('class') != 'org.quickshell' and focused.get('address'):
            command('hyprctl', 'eval', 'hl.dispatch(hl.dsp.focus({window=' + json.dumps('address:' + focused['address']) + '}))')
    except BaseException:
        command('systemctl', '--user', 'stop', 'voxtype.service')
        command('omarchy-shell', 'shell', 'setPluginEnabled', 'techluddite.odin-ui', 'false')
        for item in reversed(records):
            target = home / item['path']
            if item['existed']:
                shutil.copy2(backup / item['path'], target)
            else:
                target.unlink(missing_ok=True)
        command('omarchy-shell', 'shell', 'rescanPlugins')
        command('omarchy-shell', 'shell', 'reloadConfig')
        command('omarchy', 'restart', 'shell')
        command('hyprctl', 'reload')
        if was_active:
            command('systemctl', '--user', 'start', 'voxtype.service')
        raise
    print('Direct dictation installed; microphone remains idle. Backup:', backup)


if __name__ == '__main__':
    install()
