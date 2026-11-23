#!/usr/bin/python3
"""Apply one reviewed Portal package update from its root-private bank.

The bank holds plan.json: the exact `pacman -Q` baseline and the absolute path
and SHA256 of every archive to install. This launcher checks the device, the
baseline, every archive and its detached signature, then publishes the
one-use permit that 00-odin-portal-transaction.hook requires and runs
`pacman -U` on exactly those archives. It runs no migration, hook replay,
boot writer or HOME change. Run it inside a unit that keeps /boot, /recovery
and /home read-only (see README.md).
"""
from pathlib import Path
import hashlib
import json
import os
import stat
import subprocess
import sys

BANKS = Path('/var/lib/odin-portal-update')


def main():
    bank = Path(sys.argv[1])
    assert os.getuid() == 0, 'run as root'
    assert bank.parent == BANKS and bank.is_dir() and not bank.is_symlink()
    assert not (bank / 'STARTED').exists(), 'bank already used'
    assert Path('/etc/omarchy-native/model').read_text().strip() == 'AYN Odin 2 Portal'
    plan = json.loads((bank / 'plan.json').read_text())
    assert subprocess.check_output(['pacman', '-Q'], text=True) == plan['baseline'], 'baseline changed'
    assert not Path('/var/lib/pacman/db.lck').exists()
    for runtime in (Path('/run'), Path('/run/lock')):
        info = runtime.stat()
        assert not runtime.is_symlink() and info.st_uid == 0
        assert not stat.S_IMODE(info.st_mode) & 0o022, str(runtime)
    subprocess.run(['sha256sum', '--quiet', '-c', 'backups.sha256'], cwd=bank, check=True)
    archives = plan['archives']
    assert archives and len(archives) == plan['archive_count']
    for name, expected in archives.items():
        path = Path(name)
        assert path.is_absolute() and path.parent == bank / 'packages' and not path.is_symlink()
        with path.open('rb') as stream:
            assert hashlib.file_digest(stream, 'sha256').hexdigest() == expected, name
        subprocess.run(['pacman-key', '--verify', name + '.sig', name], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    os.umask(0o077)
    (bank / 'STARTED').write_text('Package update started; consult the journal and backups before recovery.\n')
    run = Path('/run/odin-portal-update')
    run.mkdir(mode=0o700, exist_ok=True)
    info = run.lstat()
    assert not run.is_symlink() and info.st_uid == 0 and not stat.S_IMODE(info.st_mode) & 0o077
    # Publish a permit for this exact pacman PID, then exec it without an
    # intervening shell. The child waits on a pipe so hooks cannot race it.
    read_fd, write_fd = os.pipe()
    # plan['answers'] lists one reviewed answer per pacman prompt, in order
    # (for example a reviewed conflict removal, then the final confirmation).
    # A prompt beyond the list reads EOF, which pacman takes as "no".
    answers = plan['answers']
    assert answers and all(a in ('y', 'n') for a in answers) and answers[-1] == 'y'
    answer_read, answer_write = os.pipe()
    os.write(answer_write, ''.join(a + '\n' for a in answers).encode())
    os.close(answer_write)
    pid = os.fork()
    if pid == 0:
        os.close(write_fd)
        assert os.read(read_fd, 1) == b'1'
        os.close(read_fd)
        # The guard accepts only `-U` and the archives, so the reviewed
        # answers arrive on stdin instead of through --noconfirm.
        os.dup2(answer_read, 0)
        os.close(answer_read)
        os.execv('/usr/bin/pacman', ['/usr/bin/pacman', '-U', *sorted(archives)])
    os.close(answer_read)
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
    subprocess.run(['pacman', '-Q'], stdout=(bank / 'after.txt').open('w'), check=True)
    os.sync()
    # A host Mesa on a different release from the Steam guest Turnip hangs the
    # GPU on every translated game launch. The Steam launcher refuses to start
    # in that state. Record it here so the reviewer updates the guest next.
    check = Path('/usr/local/libexec/odin-steam-guest-mesa-check')
    if check.exists():
        try:
            result = subprocess.run([str(check)], capture_output=True, text=True, timeout=30)
            report = result.stdout + result.stderr if result.returncode else ''
        except (OSError, subprocess.TimeoutExpired) as error:
            report = f'Steam guest Mesa check did not run: {error}\n'
        if report:
            (bank / 'guest-mesa-check').write_text(report)
            print(report, end='', flush=True)
    if code:
        raise SystemExit(code)
    print('Reviewed package update completed. Migrations remain held.', flush=True)


if __name__ == '__main__':
    main()
