#!/usr/bin/env python3
"""Install/roll back a private, single-owner Portal controller test build.

Run from a staged bundle containing plugin/, controls/daemon.py,
controls/native_mapper.py, odin-native-mapper and controller-test-guide.txt.
No firmware, compositor settings, widget sources or shell layout are changed.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

HOME = Path.home()
STATE = HOME / '.local/state/odin-controller-test'
PLUGIN = HOME / '.config/omarchy/plugins/co.klair.controller-control'
CONFIG = HOME / '.config/controller-control/config.json'
MARKER = HOME / '.config/odin-controls/native-mapper.json'
MANAGED = HOME / '.local/state/odin-portal-desktop/managed.json'
ASSETS = ['.local/share/odin-controls/daemon.py', '.local/share/odin-controls/native_mapper.py',
          '.local/bin/odin-native-mapper', '.config/odin-controls/native-mapper.json',
          '.config/controller-control/config.json', '.local/state/odin-portal-desktop/managed.json']


def run(*args, check=True):
    result = subprocess.run(args, text=True, capture_output=True, timeout=25, check=check)
    return result.stdout.strip()


def session():
    if platform.machine() != 'aarch64' or os.geteuid() == 0:
        raise RuntimeError('Run as the Portal desktop user')
    model = Path('/sys/firmware/devicetree/base/model').read_bytes().rstrip(b'\0')
    if model != b'AYN Odin 2 Portal': raise RuntimeError('AYN Odin 2 Portal required')
    for line in run('systemctl', '--user', 'show-environment').splitlines():
        key, _, value = line.partition('=')
        if key in {'WAYLAND_DISPLAY', 'HYPRLAND_INSTANCE_SIGNATURE', 'XDG_RUNTIME_DIR', 'OMARCHY_PATH'}:
            os.environ[key] = value
    os.environ.setdefault('OMARCHY_PATH', '/usr/share/omarchy')


def atomic(path, payload, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.controller-new')
    temporary.write_bytes(payload)
    temporary.chmod(mode)
    temporary.replace(path)


def preserve():
    paths = ['.local/state/omarchy/current/theme', '.local/state/omarchy/current/theme.name',
             '.config/odin-desktop/mode', '.config/omarchy/shell.json', '.config/odin-controls/ui.json',
             '.local/share/odin-widgets/installed', '.local/state/odin-widgets/home.json', '.config/hypr']
    hashes = {}
    for name in paths:
        path = HOME / name
        for item in sorted(path.rglob('*')) if path.is_dir() else [path]:
            if item.is_file(): hashes[str(item.relative_to(HOME))] = hashlib.sha256(item.read_bytes()).hexdigest()
    return dict(hashes=hashes, apps=sorted(c['address'] for c in json.loads(run('hyprctl', '-j', 'clients'))),
                ui=json.loads(run('omarchy-shell', 'odin-native', 'status')))


def stop_shell():
    # Refuse to tear down an active session lock.
    if subprocess.run(['omarchy-hyprland-session-locked'], capture_output=True).returncode == 0:
        raise RuntimeError('Unlock the Portal before installing the controller test build')
    run('quickshell', 'kill', '-p', os.environ['OMARCHY_PATH'] + '/shell', '--any-display', check=False)
    # The shell may already be down after a failed start. A live response is
    # what matters; do not mistake an absent instance for a stop failure.
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        if subprocess.run(['omarchy-shell', 'shell', 'ping'], capture_output=True, timeout=5).returncode != 0:
            return
        time.sleep(.1)
    raise RuntimeError('Shell did not stop; leave installation untouched')


def start_shell():
    run('omarchy', 'restart', 'shell')


def wait_status(native, mode):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        try:
            state = json.loads(run(str(HOME / '.local/bin/odin-control'), 'status'))
            correct = (state.get('input_owner') == 'controller-control') == native
            ready = (state.get('mapper_ready') and state.get('grabbed')) if mode == 'os' else not state.get('grabbed')
            if correct and state.get('mode') == mode and state.get('controller') and state.get('paddles') and ready:
                if not native or json.loads(run('omarchy-shell', 'controller', 'status')).get('running'):
                    return state
        except (ValueError, subprocess.SubprocessError, OSError): pass
        time.sleep(.2)
    raise RuntimeError('Controller handoff did not become ready; automatic rollback follows')


def restore(backup):
    # Save the experimental configuration so test edits are never lost.
    if CONFIG.exists():
        shutil.copy2(CONFIG, backup / ('test-config-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json'))
    stop_shell()
    run('systemctl', '--user', 'stop', 'odin-controls.service')
    if PLUGIN.exists(): shutil.rmtree(PLUGIN)
    shutil.copytree(backup / 'plugin', PLUGIN)
    records = json.loads((backup / 'paths.json').read_text())
    for item in records:
        path = HOME / item['path']
        if item['existed']:
            atomic(path, (backup / item['path']).read_bytes(), item['mode'])
        else: path.unlink(missing_ok=True)
    # An old native snapshot has no authority after its marker is removed.
    (Path(os.environ['XDG_RUNTIME_DIR']) / 'odin-controls/native-mapper-state.json').unlink(missing_ok=True)
    (Path(os.environ['XDG_RUNTIME_DIR']) / 'odin-controls/native-startup-boot-id').unlink(missing_ok=True)
    start_shell()
    run('systemctl', '--user', 'start', 'odin-controls.service')
    prior = json.loads((backup / 'baseline-controls.json').read_text())
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        try:
            current = json.loads(run(str(HOME / '.local/bin/odin-control'), 'status'))
            if current.get('ok'): break
        except (ValueError, subprocess.SubprocessError, OSError): pass
        time.sleep(.1)
    else: raise RuntimeError('Restored broker did not start')
    if current['mode'] != prior['mode']:
        run(str(HOME / '.local/bin/odin-control'), 'gamepad-mode-toggle')
    wait_status(False, prior['mode'])
    (STATE / 'active.json').unlink(missing_ok=True)
    print('Original controller installation restored. Test configuration retained in:', backup)


def install(source):
    if MARKER.exists() or (STATE / 'active.json').exists():
        raise RuntimeError('A controller test build is already active; roll it back before replacing it')
    baseline = preserve()
    controls = json.loads(run(str(HOME / '.local/bin/odin-control'), 'status'))
    if controls.get('keyboard') or controls.get('pending_inputs'):
        raise RuntimeError('Controller keyboard or input is busy')
    runtime = Path(os.environ['XDG_RUNTIME_DIR'])
    voice = runtime / 'voxtype/state'
    if voice.exists() and voice.read_text().strip() not in {'', 'idle'}:
        raise RuntimeError('Dictation is busy')
    if not controls.get('mapper_ready') or controls.get('mode') not in {'game', 'os'}:
        raise RuntimeError('Original controller must be healthy before handoff')
    previous = json.loads(MANAGED.read_text())
    daemon = HOME / ASSETS[0]
    if hashlib.sha256(daemon.read_bytes()).hexdigest() != previous.get(ASSETS[0]):
        raise RuntimeError('Broker differs from its managed baseline; review before replacing')
    old_config = json.loads(CONFIG.read_text())
    if any(key in old_config for key in ('modes', 'profiles', 'pointer')):
        raise RuntimeError('Existing native controller settings need a reviewed migration')
    sys.path.insert(0, str(source / 'plugin'))
    from engine.config import Config
    new = dict(old_config, modes={'enabled': True, 'active': controls['mode']},
               pointer=dict(enabled=True, pointer_stick='left', scroll_stick='right', speed=1000,
                            scroll_speed=8, dead_zone=.18, scroll_dead_zone=.35,
                            invert_scroll=False, buttons={'A': 'left', 'B': 'right'}))
    config = Config(new)
    config.profile_rename('Current', 'Portal')
    migrated = config.to_dict()
    if migrated['bindings'] != old_config['bindings']:
        raise RuntimeError('Migration changed saved mappings')
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    backup = STATE / 'backups' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    backup.mkdir(parents=True, mode=0o700)
    shutil.copytree(PLUGIN, backup / 'plugin')
    records = []
    for name in ASSETS:
        path = HOME / name
        if path.is_symlink(): raise RuntimeError('Refusing managed symlink: ' + name)
        records.append(dict(path=name, existed=path.exists(), mode=path.stat().st_mode & 0o777 if path.exists() else 0o600))
        if path.exists():
            target = backup / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
    (backup / 'paths.json').write_text(json.dumps(records, indent=2) + '\n')
    (backup / 'baseline.json').write_text(json.dumps(baseline, indent=2) + '\n')
    (backup / 'baseline-controls.json').write_text(json.dumps(controls, indent=2) + '\n')
    # Recovery tool and guide are available before the live switch.
    atomic(HOME / '.local/bin/odin-controller-test', Path(__file__).read_bytes(), 0o755)
    atomic(STATE / 'guide.txt', (source / 'controller-test-guide.txt').read_bytes())
    active = dict(backup=str(backup), build=json.loads((source / 'build.json').read_text()))
    atomic(STATE / 'active.json', (json.dumps(active, indent=2) + '\n').encode())
    mutation_started = False
    try:
        stop_shell()
        mutation_started = True
        run('systemctl', '--user', 'stop', 'odin-controls.service')
        shutil.rmtree(PLUGIN)
        shutil.copytree(source / 'plugin', PLUGIN, ignore=shutil.ignore_patterns('__pycache__'))
        atomic(daemon, (source / 'controls/daemon.py').read_bytes(), 0o644)
        atomic(HOME / '.local/share/odin-controls/native_mapper.py', (source / 'controls/native_mapper.py').read_bytes(), 0o644)
        atomic(HOME / '.local/bin/odin-native-mapper', (source / 'odin-native-mapper').read_bytes(), 0o755)
        atomic(MARKER, (json.dumps(dict(enabled=True, build=active['build'])) + '\n').encode())
        atomic(CONFIG, (json.dumps(migrated, indent=2) + '\n').encode())
        # Preserve the live mode during this install; the first launch of the
        # next boot restores the existing Portal OS default.
        atomic(runtime / 'odin-controls/native-startup-boot-id', Path('/proc/sys/kernel/random/boot_id').read_bytes())
        hashes = dict(previous)
        for path in [daemon, HOME / '.local/share/odin-controls/native_mapper.py', HOME / '.local/bin/odin-native-mapper', *PLUGIN.rglob('*')]:
            if path.is_file() and '__pycache__' not in path.parts:
                hashes[str(path.relative_to(HOME))] = hashlib.sha256(path.read_bytes()).hexdigest()
        atomic(MANAGED, (json.dumps(hashes, indent=2) + '\n').encode())
        run('systemctl', '--user', 'start', 'odin-controls.service')
        start_shell()
        status = wait_status(True, controls['mode'])
        after = preserve()
        (backup / 'after.json').write_text(json.dumps(after, indent=2) + '\n')
        if after['hashes'] != baseline['hashes']:
            raise RuntimeError('Preserved preferences or widget sources changed')
        if after['apps'] != baseline['apps']:
            raise RuntimeError('Application window set changed during deployment')
        print('Portal controller test build ready:', json.dumps(status))
        print('Backup:', backup)
    except BaseException:
        if mutation_started:
            restore(backup)
        else:
            (STATE / 'active.json').unlink(missing_ok=True)
            if subprocess.run(['omarchy-shell', 'shell', 'ping'], capture_output=True, timeout=5).returncode != 0:
                start_shell()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['install', 'rollback', 'status', 'guide'])
    args = parser.parse_args()
    session()
    if args.action == 'install': install(Path(__file__).resolve().parent)
    elif args.action == 'guide': print((STATE / 'guide.txt').read_text())
    elif args.action == 'status':
        print(run(str(HOME / '.local/bin/odin-control'), 'status'))
        print(run('omarchy-shell', 'controller', 'status', check=False))
    else:
        active = json.loads((STATE / 'active.json').read_text())
        restore(Path(active['backup']))


if __name__ == '__main__': main()
