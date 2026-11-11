#!/usr/bin/python3
"""Apply one preflighted Portal package adoption from its root-private bank.

Run only after fresh backups, pinned signed-archive verification and offline
recovery acceptance. The bank carries the exact reviewed manifest. No updater,
bulk migration, boot/slot writer or user HOME mutation is invoked here.

Usage: adopt-system.py BANK REHEARSAL

BANK is the preflight bank under /var/lib/odin-portal-update. REHEARSAL is the
root-private rehearsal directory that holds the verified packages/, the
rehearsal manifests under root/rehearsal/, directory-mode-corrections.json and
the independently verified omarchy.gpg public key.
"""
from pathlib import Path
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys

if len(sys.argv) != 3:
    raise SystemExit(__doc__)
bank = Path(sys.argv[1])
rehearsal = Path(sys.argv[2])
assert rehearsal.is_absolute() and rehearsal.is_dir() and not rehearsal.is_symlink()
assert rehearsal.stat().st_uid == 0 and not stat.S_IMODE(rehearsal.stat().st_mode) & 0o022
assert os.getuid() == 0 and bank.parent == Path('/var/lib/odin-portal-update')
assert bank.is_dir() and not bank.is_symlink() and not (bank / 'STARTED').exists()
plan = json.loads((bank / 'plan.json').read_text())
assert Path('/etc/omarchy-native/model').read_text().strip() == 'AYN Odin 2 Portal'
assert subprocess.check_output(['pacman', '-Q'], text=True) == plan['baseline']
assert not Path('/var/lib/pacman/db.lck').exists()
for runtime in (Path('/run'), Path('/run/lock')):
    info = runtime.stat()
    assert not runtime.is_symlink() and info.st_uid == 0
    assert not stat.S_IMODE(info.st_mode) & 0o022, str(runtime)
subprocess.run(['sha256sum', '-c', 'fresh-backups.sha256'], cwd=bank, check=True)
packages = rehearsal / 'packages'
archives = {str(packages / name): sha for name, sha in plan['archives'].items()}
assert len(archives) == 96
for name, sha in archives.items():
    path = Path(name)
    assert not path.is_symlink()
    assert hashlib.file_digest(path.open('rb'), 'sha256').hexdigest() == sha
owned = set()
for database in Path('/var/lib/pacman/local').glob('*/files'):
    owned.update(database.read_text().splitlines())
takeovers = [r for r in plan['takeovers'] if r['exists'] and not r['owner']]
assert len(takeovers) == 1257
retired = json.loads((rehearsal / 'root/rehearsal/retired-defaults.json').read_text())
for row in takeovers:
    path = Path(row['path'])
    assert row['path'].lstrip('/') not in owned
    assert not any(parent.is_symlink() for parent in list(path.parents)[:-1])
    if 'before_link' in row:
        assert path.is_symlink() and str(path.readlink()) == row['before_link']
    else:
        assert not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest() == row['before_sha256']
for row in retired:
    path = Path(row['path'])
    assert str(path).lstrip('/') not in owned and not path.is_symlink()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256']
directories = json.loads((rehearsal / 'directory-mode-corrections.json').read_text())
assert len(directories) == 225
for row in directories:
    path = Path(row['path'])
    assert path.is_dir() and not path.is_symlink()
    assert stat.S_IMODE(path.stat().st_mode) == row['before']


def install(path, contents, mode=0o644):
    path = Path(path)
    assert not path.exists() and not path.is_symlink(), str(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(contents)
    path.chmod(mode)


os.umask(0o077)
(bank / 'STARTED').write_text('Package adoption started; consult journal and backups before recovery.\n')
print('Installing Portal guards and preserving fonts/tuning.', flush=True)
for directory in ('/usr/local/lib/odin-portal-update', '/usr/local/share/odin-portal-update'):
    Path(directory).mkdir(mode=0o755)
    Path(directory).chmod(0o755)
for name, mode in [('transaction-guard.py', 0o755), ('omarchy-portal-command', 0o755)]:
    install('/usr/local/lib/odin-portal-update/' + name, plan['files'][name], mode)
for name in ('omarchy', 'omarchy-update', 'omarchy-migrate'):
    link = Path('/usr/local/bin') / name
    assert not link.exists() and not link.is_symlink()
    link.symlink_to('/usr/local/lib/odin-portal-update/omarchy-portal-command')
install('/etc/pacman.d/hooks/00-odin-portal-transaction.hook', plan['files']['00-odin-portal-transaction.hook'])
install('/etc/sysctl.d/zz-odin-portal-qdisc.conf', plan['files']['zz-odin-portal-qdisc.conf'])
install('/etc/tmpfiles.d/00-odin-runtime-directory.conf', plan['files']['00-odin-runtime-directory.conf'])
install('/etc/sysctl.d/zz-odin-portal-preserved-tuning.conf', (bank / 'zz-odin-portal-preserved-tuning.conf').read_text())
# Mask the stock bulk-replay invitation, not the migrations or their provenance.
# Package systemd marks boot-update alongside running services. This custom
# boot chain has no systemd-boot ownership; defer broad restarts to reboot.
assert not Path('/etc/pacman.d/hooks/35-systemd-enqueue-marked.hook').exists()
assert not Path('/etc/pacman.d/hooks/35-systemd-enqueue-marked.hook').is_symlink()
Path('/etc/pacman.d/hooks/35-systemd-enqueue-marked.hook').symlink_to('/dev/null')
boot_mask = Path('/etc/systemd/system/systemd-boot-update.service')
assert not boot_mask.exists() and not boot_mask.is_symlink()
boot_mask.symlink_to('/dev/null')
for name in ('omarchy-migrate-notify.service', 'omarchy-update-user-notify.service'):
    path = Path('/etc/systemd/user') / name
    assert not path.exists() and not path.is_symlink()
    path.symlink_to('/dev/null')
fonts = json.loads((rehearsal / 'root/rehearsal/font-preservation.json').read_text())
source = rehearsal / 'root' / fonts['destination'].lstrip('/')
destination = Path(fonts['destination'])
assert not destination.exists()
if not destination.parent.exists():
    destination.parent.mkdir(mode=0o755)
    destination.parent.chmod(0o755)
shutil.copytree(source, destination)
destination.chmod(0o755)
for row in fonts['files']:
    assert hashlib.sha256((destination / row['name']).read_bytes()).hexdigest() == row['sha256']
# Preserve current accepted runtime settings until all explicit user transforms land.
subprocess.run(['/usr/bin/omarchy-hyprland-reload-guard', 'pause'], check=True)
shutil.copy2('/usr/bin/omarchy-hyprland-reload-guard', bank / 'reload-guard-before')
for row in takeovers + retired:
    path = Path(row['path'])
    target = bank / 'replaced' / str(path).lstrip('/')
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(path, target)
for row in directories:
    Path(row['path']).chmod(row['after'])
(bank / 'takeover-manifest.json').write_text(json.dumps(takeovers + retired, indent=2) + '\n')
# The public key was independently verified against the pinned upstream keyring.
key = str(rehearsal / 'omarchy.gpg')
subprocess.run(['pacman-key', '--add', key], check=True)
subprocess.run(['pacman-key', '--lsign-key', '40DFB630FF42BCFFB047046CF0134EE680CAC571'], check=True)
run = Path('/run/odin-portal-update')
run.mkdir(mode=0o700)
# Publish a permit for this exact pacman PID, then exec it without an intervening
# shell. The child waits on a pipe so hooks cannot race permit publication.
read_fd, write_fd = os.pipe()
pid = os.fork()
if pid == 0:
    os.close(write_fd)
    assert os.read(read_fd, 1) == b'1'
    os.close(read_fd)
    os.execv('/usr/bin/pacman', ['/usr/bin/pacman', '-U', *sorted(archives)])
os.close(read_fd)
permit = run / 'permit.json'
permit.write_text(json.dumps({'pacman_pid': pid, 'archives': archives}))
permit.chmod(0o600)
os.write(write_fd, b'1')
os.close(write_fd)
_, status = os.waitpid(pid, 0)
permit.unlink()
code = os.waitstatus_to_exitcode(status)
(bank / 'package-exit').write_text(str(code) + '\n')
if code:
    raise SystemExit(code)
print('Exact package transaction completed. User transforms and desktop checks follow.', flush=True)
audit = dict(plan['audit'], source_sha=plan['source_sha'], packages_adopted=True,
             user_transforms_completed=False, ordinary_updater_accepted=False,
             stock_completion_markers_created=0)
(bank / 'audit.json').write_text(json.dumps(audit, indent=2) + '\n')
install('/usr/local/share/odin-portal-update/audit.json', json.dumps(audit, indent=2) + '\n')
current = bank.parent / 'current'
assert not current.exists() and not current.is_symlink()
current.symlink_to(bank.name)
# No sync refresh: install the explicit edge mirror for subsequent reviewed plans.
config = Path('/etc/pacman.conf')
text = config.read_text()
assert '[omarchy]' not in text
index = text.index('[core]')
text = text[:index] + '[omarchy]\nSigLevel = Required DatabaseOptional\nServer = https://pkgs.omarchy.org/edge/$arch\n\n' + text[index:]
config.write_text(text)
config.chmod(0o644)
os.sync()
