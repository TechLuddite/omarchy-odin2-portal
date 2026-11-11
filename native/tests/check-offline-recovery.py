#!/usr/bin/env python3
"""Native ARM recovery tests: private RAM userspace, no physical device nodes.

Run as root on the Portal. Inputs are the minimal proven RAM runtime directory,
verified portable tar bundle and recovery script. All mutations use temporary
fixtures; no installed root, user HOME, session bus or input/audio is mounted.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tarfile
import tempfile

TREES = ('usr', 'etc', 'opt', 'root', 'var/lib', 'var/cache/pacman/pkg')
# Keep these six directory arguments identical to the archive contract.


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(root):
    result = {}
    for parent, directories, files in os.walk(root, followlinks=False):
        for name in sorted(directories + files):
            path = Path(parent) / name
            info = path.lstat()
            record = {'mode': stat.S_IMODE(info.st_mode), 'uid': info.st_uid,
                      'gid': info.st_gid, 'mtime': info.st_mtime_ns}
            if path.is_symlink():
                record['link'] = os.readlink(path)
            elif path.is_file():
                record['sha256'] = digest(path)
            elif path.is_dir():
                record['directory'] = True
            else:
                record['type'] = stat.S_IFMT(info.st_mode)
            record['xattrs'] = {
                key: os.getxattr(path, key, follow_symlinks=False).hex()
                for key in os.listxattr(path, follow_symlinks=False)
            }
            result[str(path.relative_to(root))] = record
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ram-runtime', type=Path, required=True)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--script', type=Path, required=True)
    args = parser.parse_args()
    assert os.getuid() == 0, 'Run natively as root for numeric ownership/ACL restoration'
    results = []
    with tempfile.TemporaryDirectory(prefix='odin-recovery-check-') as directory:
        base = Path(directory)
        ram = base / 'ram'
        shutil.copytree(args.ram_runtime, ram, symlinks=True)
        for name in ('dev', 'proc', 'tmp', 'fixture-target', 'restore-tools'):
            (ram / name).mkdir(exist_ok=True)
        # Install only this supplied BusyBox's applets into the disposable root.
        applets = subprocess.check_output([str(args.ram_runtime / 'usr/bin/busybox'), '--list'], text=True).splitlines()
        for name in applets:
            link = ram / 'usr/bin' / name
            if not link.exists() and not link.is_symlink():
                link.symlink_to('busybox')
        source = base / 'source'
        source.mkdir()
        for tree in TREES:
            (source / tree).mkdir(parents=True)
            (source / tree / 'baseline').write_text('verified archive content\n')
        data = source / 'usr/baseline'
        os.chown(data, 1000, 1001)
        os.chmod(data, 0o640)
        os.setxattr(data, 'user.fixture', b'preserve')
        subprocess.run(['setfacl', '-m', 'u:1002:r--', str(data)], check=True)
        os.link(data, source / 'usr/hardlink')
        (source / 'etc/symlink').symlink_to('baseline')
        shutil.copy2('/usr/bin/true', source / 'usr/capability')
        subprocess.run(['setcap', 'cap_net_bind_service=ep', str(source / 'usr/capability')], check=True)
        archive = base / 'system.tar'
        subprocess.run(['tar', '--acls', '--xattrs', '--xattrs-include=*', '--numeric-owner', '-cpf', str(archive), '-C', str(source), *TREES], check=True)
        sha = digest(archive)
        expected = {path: value for path, value in snapshot(source).items()
                    if any(path == tree or path.startswith(tree + '/') for tree in TREES)}

        def target(name):
            path = base / name
            path.mkdir()
            for tree in TREES:
                (path / tree).mkdir(parents=True)
                (path / tree / 'introduced-after-backup').write_text('keep in old-system bank\n')
            for tree in ('home/user/Documents/personal', 'boot', 'recovery'):
                (path / tree).mkdir(parents=True)
                (path / tree / 'sentinel').write_text('must remain unchanged\n')
            (path / '.odin-offline-recovery-fixture').write_text(sha)
            return path

        def invoke(path, phase, bank, raw=archive, expected_sha=sha, fixture=True, target_path='/fixture-target', expected_size=None):
            command = ['bwrap', '--bind', str(ram), '/', '--dev', '/dev', '--proc', '/proc', '--remount-ro', '/proc',
                       '--bind', str(path), target_path, '--ro-bind', str(args.bundle.resolve()), '/restore-tools',
                       '--ro-bind', str(args.script.resolve()), '/restore.sh', '--unshare-pid', '--unshare-net',
                       '--unshare-ipc', '--unshare-uts', '--cap-drop', 'ALL']
            for capability in ('CHOWN', 'DAC_OVERRIDE', 'FOWNER', 'FSETID', 'SETFCAP'):
                command += ['--cap-add', 'CAP_' + capability]
            command += ['--die-with-parent', '--new-session', '--clearenv', '--setenv', 'PATH', '/usr/bin:/bin',
                        '/bin/sh', '/restore.sh', phase, target_path, bank, '/restore-tools', expected_sha,
                        str(raw.stat().st_size if expected_size is None else expected_size), 'system-six-trees-v1']
            if fixture:
                command.append('--fixture')
            with raw.open('rb') as stream:
                result = subprocess.run(command, stdin=stream, capture_output=True, text=True, timeout=25)
            return result

        def record(label, condition, result):
            assert condition, (label, result.returncode, result.stdout, result.stderr)
            results.append({'check': label, 'passed': True})

        live = target('normal')
        before = snapshot(live)
        result = invoke(live, 'inspect', 'good')
        record('inspect does not mutate files', result.returncode == 0 and snapshot(live) == before, result)
        result = invoke(live, 'inspect', 'no-fixture', fixture=False)
        record('installed-system or wrong target refused', result.returncode != 0 and snapshot(live) == before, result)
        result = invoke(live, 'activate', 'unstaged')
        record('activation without verified stage refused', result.returncode != 0 and snapshot(live) == before, result)
        result = invoke(live, 'stage', 'good')
        record('archive and metadata compare before activation', result.returncode == 0, result)
        for tree in TREES:
            assert (live / tree / 'introduced-after-backup').read_text() == 'keep in old-system bank\n'
        protected = {tree: snapshot(live / tree) for tree in ('home', 'boot', 'recovery')}
        result = invoke(live, 'activate', 'good')
        record('verified system tree activation', result.returncode == 0, result)
        actual = snapshot(live)
        for path, value in expected.items():
            assert actual[path] == value, (path, actual[path], value)
        assert (live / 'usr/baseline').stat().st_ino == (live / 'usr/hardlink').stat().st_ino
        assert all(not (live / tree / 'introduced-after-backup').exists() for tree in TREES)
        assert all((live / '.odin-offline-recovery-good/old' / tree / 'introduced-after-backup').is_file() for tree in TREES)
        assert protected == {tree: snapshot(live / tree) for tree in protected}
        results.append({'check': 'ownership, ACLs, xattrs, capabilities, hardlinks and protected HOME/boot/recovery preserved', 'passed': True})
        after = snapshot(live)
        result = invoke(live, 'activate', 'good')
        record('second activation refuses later overwrite', result.returncode != 0 and snapshot(live) == after, result)

        interrupted = target('interrupted-swap')
        result = invoke(interrupted, 'stage', 'interrupted')
        record('interruption fixture staged', result.returncode == 0, result)
        saved = interrupted / '.odin-offline-recovery-interrupted'
        (interrupted / 'usr').rename(saved / 'old/usr')
        (saved / 'journal').write_text('swapping usr\n')
        result = invoke(interrupted, 'activate', 'interrupted')
        record('interrupted directory pair resumes from saved original', result.returncode == 0 and (interrupted / 'usr/baseline').read_bytes() == data.read_bytes() and (saved / 'old/usr/introduced-after-backup').is_file(), result)

        limited = target('insufficient-space')
        before_limited = snapshot(limited)
        result = invoke(limited, 'stage', 'space', expected_size=10**15)
        record('insufficient free space refused before creating bank', result.returncode != 0 and snapshot(limited) == before_limited, result)

        edited = target('edited-stage')
        result = invoke(edited, 'stage', 'edited')
        record('second fixture stage', result.returncode == 0, result)
        (edited / '.odin-offline-recovery-edited/staged/usr/baseline').write_text('later edit\n')
        result = invoke(edited, 'activate', 'edited')
        record('later staged edit refused before swaps', result.returncode != 0 and (edited / 'usr/introduced-after-backup').is_file(), result)

        bad = target('bad-digest')
        wrong = '0' * 64
        (bad / '.odin-offline-recovery-fixture').write_text(wrong)
        result = invoke(bad, 'stage', 'bad', expected_sha=wrong)
        record('wrong digest cannot activate or move system paths', result.returncode != 0 and not (bad / '.odin-offline-recovery-bad/READY').exists() and (bad / 'usr/introduced-after-backup').is_file(), result)

        unsafe = base / 'unsafe.tar'
        with tarfile.open(unsafe, 'w') as output:
            item = tarfile.TarInfo('home/user/Documents/personal/sentinel')
            item.size = 7
            output.addfile(item, io.BytesIO(b'changed'))
        outside = target('outside-scope')
        unsafe_sha = digest(unsafe)
        (outside / '.odin-offline-recovery-fixture').write_text(unsafe_sha)
        result = invoke(outside, 'stage', 'outside', raw=unsafe, expected_sha=unsafe_sha)
        record('HOME member refused without extraction', result.returncode != 0 and (outside / 'home/user/Documents/personal/sentinel').read_text() == 'must remain unchanged\n', result)
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
