"""Temporary-home fixtures for install-portal-helpers.py; no session or device access."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('portal_helpers', SOURCE / 'install-portal-helpers.py')
helpers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(helpers)


class PortalHelpers(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)
        self.reloads = []

    def tearDown(self):
        self.temp.cleanup()

    def reload(self, check=True):
        self.reloads.append(check)

    def install(self):
        changes = helpers.plan(self.home, SOURCE)
        if changes:
            helpers.apply(self.home, changes, self.reload)
        return changes

    def test_fresh_install_then_repeat_is_noop(self):
        self.assertEqual(set(self.install()), set(helpers.ASSETS))
        self.assertEqual(self.reloads, [True])
        for key, (name, mode) in helpers.ASSETS.items():
            target = self.home / key
            self.assertEqual(target.read_bytes(), (SOURCE / name).read_bytes())
            self.assertEqual(target.stat().st_mode & 0o777, mode)
        managed = json.loads((self.home / helpers.STATE / 'managed.json').read_text())
        self.assertEqual(set(managed), set(helpers.ASSETS))
        self.assertEqual(self.install(), {})
        self.assertEqual(self.reloads, [True])

    def test_unrecognised_edit_stops_before_any_write(self):
        edited = self.home / helpers.STEAM_RULE
        edited.parent.mkdir(parents=True)
        edited.write_text('-- local edit\n')
        with self.assertRaisesRegex(RuntimeError, 'changed outside'):
            self.install()
        self.assertEqual(edited.read_text(), '-- local edit\n')
        self.assertFalse((self.home / '.local/bin/odin-osk-state').exists())

    def test_legacy_managed_hash_is_accepted(self):
        old = b'#!/usr/bin/env python3\nprint("old")\n'
        target = self.home / '.local/bin/odin-osk-state'
        target.parent.mkdir(parents=True)
        target.write_bytes(old)
        legacy = self.home / helpers.LEGACY_MANAGED
        legacy.parent.mkdir(parents=True)
        legacy.write_text(json.dumps({'.local/bin/odin-osk-state': hashlib.sha256(old).hexdigest()}))
        self.assertIn('.local/bin/odin-osk-state', self.install())
        self.assertEqual(target.read_bytes(), (SOURCE / 'odin-osk-state').read_bytes())

    def test_symlink_is_refused(self):
        target = self.home / '.config/hypr/steam-arm64.lua'
        target.parent.mkdir(parents=True)
        target.symlink_to(self.home / 'elsewhere.lua')
        with self.assertRaisesRegex(RuntimeError, 'symlink'):
            self.install()

    def test_failed_reload_restores_previous_files(self):
        rule = self.home / helpers.STEAM_RULE
        rule.parent.mkdir(parents=True)
        self.install()
        before = rule.read_bytes()
        managed = self.home / helpers.STATE / 'managed.json'
        record = json.loads(managed.read_text())
        rule.write_bytes(b'-- older managed rule\n')
        record[helpers.STEAM_RULE] = hashlib.sha256(b'-- older managed rule\n').hexdigest()
        managed.write_text(json.dumps(record))

        def failing(check=True):
            self.reloads.append(check)
            if check:
                raise RuntimeError('config error')
        changes = helpers.plan(self.home, SOURCE)
        with self.assertRaisesRegex(RuntimeError, 'config error'):
            helpers.apply(self.home, changes, failing)
        self.assertEqual(rule.read_bytes(), b'-- older managed rule\n')
        self.assertEqual(json.loads(managed.read_text()), record)
        self.assertEqual(self.reloads[-2:], [True, False])
        self.assertNotEqual(before, rule.read_bytes())


if __name__ == '__main__':
    unittest.main()
