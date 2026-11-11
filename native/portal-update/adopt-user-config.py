#!/usr/bin/python3
"""Apply only hash-pinned, rehearsed Portal config transforms as the desktop user."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

assert os.getuid() == 1000
plan = json.load(sys.stdin)
home = Path.home()
source = Path('/usr/share/omarchy/migrations')
names = ['1780294774', '1781043107', '1781063758', '1781158082', '1781485962',
         '1784767406', '1784989000', '1785002349', '1786451567', '1786782461',
         '1787618700', '1787679775', '1788848726', '1791470456', '1791698594',
         '1791705142', '1791968925', '1791969355', '1792259038']
assert set(plan['migrations']) == {name + '.sh' for name in names}
for name, expected in plan['migrations'].items():
    assert hashlib.sha256((source / name).read_bytes()).hexdigest() == expected
for name, expected in plan['protected'].items():
    assert hashlib.sha256((home / name).read_bytes()).hexdigest() == expected, name
# The only rehearsed actual schema change is shell.json; reject edits made after
# its accepted technical-state checkpoint rather than overwriting newer fields.
old = json.loads((home / '.local/state/odin-ui-socket-recovery/20261019T193239182368Z/manifest.json').read_text())
shell = home / '.config/omarchy/shell.json'
assert hashlib.sha256(shell.read_bytes()).hexdigest() == old['preserved']['.config/omarchy/shell.json']
state = home / '.local/state/omarchy/migrations'

def markers():
    return {str(p.relative_to(state)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in state.rglob('*') if p.is_file()} if state.exists() else {}

before = markers()
for line in subprocess.check_output(['systemctl', '--user', 'show-environment'], text=True).splitlines():
    key, _, value = line.partition('=')
    if key in {'PATH', 'WAYLAND_DISPLAY', 'HYPRLAND_INSTANCE_SIGNATURE', 'XDG_RUNTIME_DIR', 'DBUS_SESSION_BUS_ADDRESS'}:
        os.environ[key] = value
os.environ['OMARCHY_PATH'] = '/usr/share/omarchy'
results = []
for name in names:
    result = subprocess.run(['bash', '-euo', 'pipefail', str(source / (name + '.sh'))], capture_output=True, text=True, timeout=45)
    results.append({'name': name + '.sh', 'exit': result.returncode,
                    'stdout': result.stdout, 'stderr': result.stderr})
    assert result.returncode == 0, results[-1]
backend = home / '.config/omarchy/defaults/dictation'
assert not backend.is_symlink()
if backend.exists():
    assert backend.read_text().strip() == 'voxtype'
else:
    backend.parent.mkdir(parents=True, exist_ok=True)
    backend.write_text('voxtype\n')
    backend.chmod(0o644)
assert subprocess.check_output(['omarchy-default-dictation'], text=True).strip() == 'voxtype'
assert markers() == before
for name, expected in plan['protected'].items():
    assert hashlib.sha256((home / name).read_bytes()).hexdigest() == expected, name
# Optional stock units can already be enabled even when their tools were never
# installed on this Portal. Skip them cleanly; preserve their enabled state and
# allow normal starts automatically if the tools are deliberately installed later.
optional = {'bt-agent.service': '/usr/bin/bt-agent',
            'omarchy-fcitx5.service': '/usr/bin/fcitx5'}
skipped = []
for unit, executable in optional.items():
    if not Path(executable).is_file():
        subprocess.run(['systemctl', '--user', 'stop', unit], check=True)
        dropin = home / '.config/systemd/user' / (unit + '.d') / '10-odin-require-binary.conf'
        contents = '[Unit]\nConditionFileIsExecutable=' + executable + '\n'
        assert not dropin.exists() and not dropin.is_symlink()
        dropin.parent.mkdir(parents=True, exist_ok=True)
        dropin.write_text(contents)
        dropin.chmod(0o644)
        skipped.append(unit)
if skipped:
    subprocess.run(['systemctl', '--user', 'daemon-reload'], check=True)
    subprocess.run(['systemctl', '--user', 'reset-failed', *skipped], check=True)
    subprocess.run(['systemctl', '--user', 'start', *skipped], check=True)

bank = home / '.local/state/odin-portal-update' / plan['id']
bank.mkdir(parents=True, mode=0o700)
receipt = {'migrations': results, 'all_passed': True, 'stock_markers_unchanged': True,
           'native_voxtype_selected_without_install': True, 'protected_hashes_match': True,
           'optional_units_skip_missing_executables': skipped,
           'shell_after_sha256': hashlib.sha256(shell.read_bytes()).hexdigest()}
(bank / 'config-result.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
