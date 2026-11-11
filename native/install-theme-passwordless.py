#!/usr/bin/env python3
"""Permit only the reviewed browser theme-color helper without a password.

Usage: install-theme-passwordless.py --user DESKTOP_USER
"""
import argparse
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import pwd
import shutil
import stat
import subprocess
import tempfile

HELPER = Path('/usr/bin/omarchy-theme-set-browser-policy')
# basecamp/omarchy 0534987009061cbe2dacdde4ad564092ab698d12, inspected on Portal.
REVIEWED_SHA256 = '644aefa2176223e606c36552dd4c047be6ca8ded6635de90f298a3a086b89180'
# Must sort AFTER the existing password-required wheel rule: last match wins.
RULE = Path('/etc/sudoers.d/zz-odin-theme-browser')
BACKUPS = Path('/var/backups/odin2-portal')


def run(*args):
    return subprocess.run(args, check=True, capture_output=True, text=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--user', required=True, help='Desktop user who receives the grant')
    user = parser.parse_args().user
    if os.geteuid() != 0:
        raise SystemExit('Run as root on the native Portal (or its rootfs chroot).')
    try:
        entry = pwd.getpwnam(user)
    except KeyError:
        raise SystemExit(f'Unknown user: {user}') from None
    if entry.pw_uid == 0:
        raise SystemExit('Name the desktop user, not root.')
    # The sudo grant must never target a user-replaceable script or directory.
    for path in (HELPER, *HELPER.parents, RULE.parent, RULE.parent.parent):
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise SystemExit(f'Refusing untrusted path: {path}')
    if hashlib.sha256(HELPER.read_bytes()).hexdigest() != REVIEWED_SHA256:
        raise SystemExit('Browser helper changed; review its code before updating the pinned grant.')
    if RULE.is_symlink() or (RULE.exists() and not RULE.is_file()):
        raise SystemExit(f'Refusing nonregular rule: {RULE}')
    run('/usr/bin/visudo', '-c')
    content = (
        '# Portal theme colors only; ordinary wheel sudo still requires a password.\n'
        '# Digest pins the reviewed root-owned helper; re-review after helper updates.\n'
        f'{user} ALL=(root) NOPASSWD: sha256:{REVIEWED_SHA256} '
        f'{HELPER} ^[0-9a-f]{{6}}$\n'
    )
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    BACKUPS.mkdir(parents=True, exist_ok=True, mode=0o700)
    backup = BACKUPS / f'theme-passwordless-{stamp}'
    backup.mkdir(mode=0o700)
    previous = RULE.exists()
    if previous:
        shutil.copy2(RULE, backup / RULE.name)
    else:
        (backup / 'rule-was-absent').touch(mode=0o600)
    # Dots make sudoers ignore the staging file until the validated atomic rename.
    fd, temporary = tempfile.mkstemp(prefix='.odin-theme-', dir=RULE.parent)
    pending = Path(temporary)
    installed = False
    try:
        with os.fdopen(fd, 'w') as stream:
            stream.write(content)
            stream.flush()
            os.fchmod(stream.fileno(), 0o440)
            os.fsync(stream.fileno())
        run('/usr/bin/visudo', '-cf', str(pending))
        pending.replace(RULE)
        installed = True
        run('/usr/bin/visudo', '-c')
        # Ask the effective policy with no credential cache and execute nothing.
        prefix = ('/usr/bin/runuser', '-u', user, '--', '/usr/bin/sudo', '-k', '-n', '-l', '-l')
        allowed = run(*prefix, str(HELPER), '123abc')
        if '!authenticate' not in allowed.stdout:
            raise RuntimeError('Effective theme grant is not passwordless')
        for command in ((str(HELPER), 'ABCDEF'), (str(HELPER), '123abc', 'extra'),
                        (str(HELPER), '../123'), ('/usr/bin/id',)):
            denied = subprocess.run((*prefix, *command), capture_output=True, text=True)
            if denied.returncode == 0 and '!authenticate' in denied.stdout:
                raise RuntimeError(f'Unexpected passwordless grant: {command}')
    except BaseException:
        if installed:
            if previous:
                shutil.copy2(backup / RULE.name, RULE)
            else:
                RULE.unlink()
            run('/usr/bin/visudo', '-c')
        raise
    finally:
        pending.unlink(missing_ok=True)
    print(f'Theme-color grant installed and validated: {RULE}')
    print(f'Previous rule/absence recorded in {backup}')


if __name__ == '__main__':
    main()
