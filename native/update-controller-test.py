#!/usr/bin/env python3
"""Update an active Portal test plugin while preserving user profile/config bytes."""
from datetime import datetime, timezone
import hashlib
import importlib.machinery
import json
from pathlib import Path
import shutil
import sys


def main():
    source = Path(__file__).resolve().parent
    deploy = importlib.machinery.SourceFileLoader('controller_deploy', str(source / 'install-controller-test.py')).load_module()
    deploy.session()
    active_path = deploy.STATE / 'active.json'
    active = json.loads(active_path.read_text())
    build = json.loads((source / 'build.json').read_text())
    for name, digest in build['source_sha256'].items():
        if hashlib.sha256((source / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError('Staged source hash mismatch: ' + name)
    old_hashes = active['build']['source_sha256']
    for path in deploy.PLUGIN.rglob('*'):
        if path.is_file() and '__pycache__' not in path.parts:
            name = 'plugin/' + str(path.relative_to(deploy.PLUGIN))
            if hashlib.sha256(path.read_bytes()).hexdigest() != old_hashes.get(name):
                raise RuntimeError('Installed source changed; review before updating: ' + name)
    launcher = deploy.HOME / '.local/bin/odin-native-mapper'
    if hashlib.sha256(launcher.read_bytes()).hexdigest() != old_hashes['odin-native-mapper']:
        raise RuntimeError('Installed launcher changed; review before updating')
    controls = json.loads(deploy.run(str(deploy.HOME / '.local/bin/odin-control'), 'status'))
    service = json.loads(deploy.run('omarchy-shell', 'controller', 'status'))
    if controls.get('keyboard') or controls.get('pending_inputs') or service.get('paused') or service.get('held'):
        raise RuntimeError('Input or capture is busy')
    voice = Path(deploy.os.environ['XDG_RUNTIME_DIR']) / 'voxtype/state'
    if voice.exists() and voice.read_text().strip() not in {'', 'idle'}:
        raise RuntimeError('Dictation is busy')
    baseline = deploy.preserve()
    original_config = deploy.CONFIG.read_bytes()
    backup = deploy.STATE / 'updates' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    backup.mkdir(parents=True, mode=0o700)
    shutil.copytree(deploy.PLUGIN, backup / 'plugin', ignore=shutil.ignore_patterns('__pycache__'))
    metadata = [active_path, deploy.MARKER, deploy.MANAGED]
    for path in metadata: shutil.copy2(path, backup / path.name)
    (backup / 'config.json').write_bytes(original_config)
    shutil.copy2(launcher, backup / 'odin-native-mapper')
    changed = False
    try:
        deploy.stop_shell()
        changed = True
        shutil.rmtree(deploy.PLUGIN)
        shutil.copytree(source / 'plugin', deploy.PLUGIN, ignore=shutil.ignore_patterns('__pycache__'))
        deploy.atomic(launcher, (source / 'odin-native-mapper').read_bytes(), 0o755)
        ledger = json.loads(deploy.MANAGED.read_text())
        prefix = str(deploy.PLUGIN.relative_to(deploy.HOME)) + '/'
        ledger = {k: v for k, v in ledger.items() if not k.startswith(prefix)}
        for path in deploy.PLUGIN.rglob('*'):
            if path.is_file(): ledger[str(path.relative_to(deploy.HOME))] = hashlib.sha256(path.read_bytes()).hexdigest()
        ledger[str(launcher.relative_to(deploy.HOME))] = hashlib.sha256(launcher.read_bytes()).hexdigest()
        active['build'] = build
        marker = json.loads(deploy.MARKER.read_text())
        marker['build'] = build
        for path, data in [(active_path, active), (deploy.MARKER, marker), (deploy.MANAGED, ledger)]:
            deploy.atomic(path, (json.dumps(data, indent=2) + '\n').encode())
        deploy.start_shell()
        current = deploy.wait_status(True, controls['mode'])
        after = deploy.preserve()
        if deploy.CONFIG.read_bytes() != original_config:
            raise RuntimeError('Controller configuration changed during update')
        if after['hashes'] != baseline['hashes']:
            raise RuntimeError('Preserved preferences changed during update')
        (backup / 'after.json').write_text(json.dumps(dict(controls=current, preservation=after), indent=2) + '\n')
        print('Test plugin updated; config/profiles preserved byte-for-byte:', json.dumps(current))
        print('Update backup:', backup)
    except BaseException:
        if changed:
            deploy.stop_shell()
            shutil.rmtree(deploy.PLUGIN)
            shutil.copytree(backup / 'plugin', deploy.PLUGIN)
            deploy.atomic(launcher, (backup / 'odin-native-mapper').read_bytes(), (backup / 'odin-native-mapper').stat().st_mode & 0o777)
            for path in metadata: deploy.atomic(path, (backup / path.name).read_bytes())
            deploy.start_shell()
            deploy.wait_status(True, controls['mode'])
        elif deploy.subprocess.run(['omarchy-shell', 'shell', 'ping'], capture_output=True).returncode != 0:
            deploy.start_shell()
        raise


if __name__ == '__main__': main()
