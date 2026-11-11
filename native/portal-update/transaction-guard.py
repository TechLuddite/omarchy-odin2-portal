#!/usr/bin/python3
"""Allow only the root launcher's one exact, hashed Portal adoption transaction."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys


def main():
    permit = Path('/run/odin-portal-update/permit.json')
    for path in (permit.parent, permit):
        info = path.lstat()
        assert not path.is_symlink() and info.st_uid == 0
        assert not stat.S_IMODE(info.st_mode) & 0o077
    allowed = json.loads(permit.read_text())
    pid = os.getppid()
    for _ in range(8):
        argv = (Path('/proc') / str(pid) / 'cmdline').read_bytes().split(b'\0')
        if argv[0] == b'/usr/bin/pacman':
            break
        fields = (Path('/proc') / str(pid) / 'stat').read_text().rsplit(')', 1)[1].split()
        pid = int(fields[1])
    else:
        raise AssertionError('no pacman ancestor')
    assert pid == allowed['pacman_pid'], 'unexpected pacman process'
    arguments = [a.decode() for a in argv[1:] if a]
    assert arguments[0] == '-U' and len(arguments) == len(allowed['archives']) + 1
    assert set(arguments[1:]) == set(allowed['archives'])
    for name, expected in allowed['archives'].items():
        path = Path(name)
        assert path.is_absolute() and not path.is_symlink()
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        assert digest == expected, 'archive changed'
    print('Exact signed-archive transaction authorized; Portal boot policy preserved.')


try:
    main()
except (OSError, ValueError, KeyError, AssertionError) as error:
    print('Portal transaction refused: ' + str(error), file=sys.stderr)
    print('Use a reviewed Portal update; ordinary package upgrades and bulk migrations are held.', file=sys.stderr)
    sys.exit(1)
