#!/usr/bin/env python3
"""Install the live Portal desktop helpers with backups and failure rollback.

Installs two files that the archived mobile-era desktop installer used to
deploy:

  ~/.local/bin/odin-osk-state     stock OSK geometry for the touch plugin
  ~/.config/hypr/steam-arm64.lua  Steam sign-in window rule

An existing file is replaced only when its SHA256 matches the new payload, a
hash this installer recorded, a hash the archived installer recorded, or a
reviewed baseline. Any other content is treated as a user edit and the
installer stops before writing anything.

Running processes are not restarted. A replaced odin-osk-state takes effect the
next time the touch plugin starts its observer. Hyprland is reloaded only when
the Steam rule changes, and the change is rolled back if the reload reports a
configuration error.
"""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess

STEAM_RULE = '.config/hypr/steam-arm64.lua'
ASSETS = {
    '.local/bin/odin-osk-state': ('odin-osk-state', 0o755),
    STEAM_RULE: ('steam-arm64-window.lua', 0o644),
}
# Reviewed content the archived installer replaced without a managed record.
BASELINES = {
    STEAM_RULE: {'07a82002b2a184f665f7620f3624f4ca26404851faa0a6f94f53c05799f432b0'},
}
STATE = '.local/state/odin-portal-helpers'
LEGACY_MANAGED = '.local/state/odin-portal-desktop/managed.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return {}


def plan(home, source):
    """Return {relative path: payload} for files that need writing.

    Raises RuntimeError before any write if a target is a symlink, a helper
    fails to parse, or an existing file has unrecognised content.
    """
    managed = read_json(home / STATE / 'managed.json')
    legacy = read_json(home / LEGACY_MANAGED)
    changes = {}
    for key, (name, _mode) in ASSETS.items():
        payload = (source / name).read_bytes()
        if name.startswith('odin-'):
            ast.parse(payload, filename=name)
        target = home / key
        if target.is_symlink():
            raise RuntimeError('Refusing symlink: ' + key)
        if target.exists():
            current = target.read_bytes()
            if current == payload:
                continue
            accepted = {managed.get(key), legacy.get(key), *BASELINES.get(key, ())}
            if sha(current) not in accepted:
                raise RuntimeError('File changed outside this installer; review before replacing: ' + key)
        changes[key] = payload
    return changes


def apply(home, changes, reload_hyprland):
    """Write changes with a backup; restore every file if any step fails."""
    state = home / STATE
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    managed_path = state / 'managed.json'
    managed = read_json(managed_path)
    backup = state / 'backups' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    backup.mkdir(parents=True, mode=0o700)
    records = []
    for key in [*changes, str(managed_path.relative_to(home))]:
        path = home / key
        records.append({'path': key, 'existed': path.exists()})
        if path.exists():
            (backup / key).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, backup / key)
    (backup / 'paths.json').write_text(json.dumps(records, indent=2) + '\n')
    try:
        for key, payload in changes.items():
            path = home / key
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_name(path.name + '.new')
            temporary.write_bytes(payload)
            temporary.chmod(ASSETS[key][1])
            temporary.replace(path)
        if STEAM_RULE in changes:
            reload_hyprland()
        managed.update({key: sha(payload) for key, payload in changes.items()})
        managed_path.write_text(json.dumps(managed, indent=2, sort_keys=True) + '\n')
        managed_path.chmod(0o600)
    except BaseException:
        for item in reversed(records):
            path = home / item['path']
            if item['existed']:
                shutil.copy2(backup / item['path'], path)
            else:
                path.unlink(missing_ok=True)
        if STEAM_RULE in changes:
            reload_hyprland(check=False)
        raise
    return backup


def session_reload(check=True):
    """Reload Hyprland using the graphical session's environment."""
    env = dict(os.environ)
    shown = subprocess.run(['systemctl', '--user', 'show-environment'],
                           capture_output=True, text=True, timeout=20, check=True).stdout
    for line in shown.splitlines():
        key, _, value = line.partition('=')
        if key in {'WAYLAND_DISPLAY', 'HYPRLAND_INSTANCE_SIGNATURE', 'XDG_RUNTIME_DIR'}:
            env[key] = value
    subprocess.run(['hyprctl', 'reload'], env=env, capture_output=True, timeout=20, check=check)
    errors = subprocess.run(['hyprctl', 'configerrors'], env=env, capture_output=True,
                            text=True, timeout=20, check=check).stdout.strip()
    if check and errors:
        raise RuntimeError('Hyprland configuration failed validation: ' + errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--dry-run', action='store_true', help='Show what would change and write nothing')
    args = parser.parse_args()
    if os.geteuid() == 0 or platform.machine() != 'aarch64':
        raise SystemExit('Run as the Portal desktop user')
    if Path('/sys/firmware/devicetree/base/model').read_bytes().rstrip(b'\0') != b'AYN Odin 2 Portal':
        raise SystemExit('AYN Odin 2 Portal required')
    home, source = Path.home(), Path(__file__).resolve().parent
    changes = plan(home, source)
    if not changes:
        print('Portal helpers already match; nothing written')
        return
    for key in changes:
        print(('Would install ' if args.dry_run else 'Installing ') + key)
    if args.dry_run:
        return
    print('Portal helpers installed. Backup:', apply(home, changes, session_reload))


if __name__ == '__main__':
    main()
