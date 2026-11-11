"""Isolated updater success/rollback checks; no processes or device access."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from contextlib import redirect_stdout


class UpdateTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('controller_update', Path(__file__).with_name('update-controller-test.py'))
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.bundle = self.root / 'bundle'
        home = self.root / 'home'
        state = home / '.local/state/odin-controller-test'
        plugin = home / '.config/omarchy/plugins/co.klair.controller-control'
        marker = home / '.config/odin-controls/native-mapper.json'
        managed = home / '.local/state/odin-portal-desktop/managed.json'
        config = home / '.config/controller-control/config.json'
        self.launcher = home / '.local/bin/odin-native-mapper'
        files = {plugin / 'Service.qml': b'old plugin', self.launcher: b'old launcher',
                 config: b'{"preserve":true}\n', marker: b'{"enabled":true}',
                 managed: json.dumps({'unrelated': 'kept'}).encode(),
                 self.bundle / 'plugin/Service.qml': b'new plugin', self.bundle / 'odin-native-mapper': b'new launcher'}
        for path, data in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.launcher.chmod(0o755)
        state.mkdir(parents=True)
        digest = lambda data: hashlib.sha256(data).hexdigest()
        (state / 'active.json').write_text(json.dumps({'backup': 'original rollback', 'build': {'source_sha256': {
            'plugin/Service.qml': digest(b'old plugin'), 'odin-native-mapper': digest(b'old launcher')}}}))
        (self.bundle / 'build.json').write_text(json.dumps({'source_sha256': {
            'plugin/Service.qml': digest(b'new plugin'), 'odin-native-mapper': digest(b'new launcher')}}))
        def atomic(path, data, mode=0o600):
            path.write_bytes(data)
            path.chmod(mode)
        def run(*args):
            if str(args[0]).endswith('odin-control'):
                return json.dumps({'mode': 'os'})
            return '{}'
        self.deploy = SimpleNamespace(HOME=home, STATE=state, PLUGIN=plugin, MARKER=marker, MANAGED=managed,
                                     CONFIG=config, os=os, session=Mock(), run=run, stop_shell=Mock(),
                                     start_shell=Mock(), wait_status=Mock(return_value={'ready': True}),
                                     preserve=Mock(return_value={'hashes': {'preference': 'unchanged'}, 'ui': {}}),
                                     atomic=atomic)
        self.paths = [plugin / 'Service.qml', self.launcher, config, marker, managed, state / 'active.json']
        self.original = {path: path.read_bytes() for path in self.paths}

    def update(self):
        loader = Mock()
        loader.load_module.return_value = self.deploy
        with patch.object(self.module, '__file__', str(self.bundle / 'update-controller-test.py')), \
                patch.object(self.module.importlib.machinery, 'SourceFileLoader', return_value=loader), \
                patch.dict(os.environ, {'XDG_RUNTIME_DIR': str(self.root)}), redirect_stdout(io.StringIO()):
            self.module.main()

    def test_update_replaces_launcher_with_plugin_and_preserves_config_and_rollback(self):
        self.update()
        self.assertEqual(self.launcher.read_bytes(), b'new launcher')
        self.assertEqual((self.deploy.PLUGIN / 'Service.qml').read_bytes(), b'new plugin')
        self.assertEqual(self.deploy.CONFIG.read_bytes(), self.original[self.deploy.CONFIG])
        active = json.loads((self.deploy.STATE / 'active.json').read_text())
        self.assertEqual(active['backup'], 'original rollback')
        ledger = json.loads(self.deploy.MANAGED.read_text())
        self.assertEqual(ledger['unrelated'], 'kept')
        self.assertEqual(ledger['.local/bin/odin-native-mapper'], hashlib.sha256(b'new launcher').hexdigest())
        backup = next((self.deploy.STATE / 'updates').iterdir())
        self.assertEqual((backup / 'odin-native-mapper').read_bytes(), b'old launcher')
        self.assertEqual((backup / 'config.json').read_bytes(), self.original[self.deploy.CONFIG])

    def test_start_failure_restores_plugin_launcher_metadata_and_config(self):
        self.deploy.start_shell.side_effect = [RuntimeError('synthetic shell start failure'), None]
        with self.assertRaisesRegex(RuntimeError, 'synthetic shell start'):
            self.update()
        for path, data in self.original.items():
            self.assertEqual(path.read_bytes(), data, str(path))
        self.assertEqual(self.launcher.stat().st_mode & 0o777, 0o755)
        self.assertEqual(self.deploy.start_shell.call_count, 2)
        self.deploy.wait_status.assert_called_once_with(True, 'os')

    def test_changed_launcher_is_refused_before_stopping_shell(self):
        self.launcher.write_bytes(b'user changed launcher')
        with self.assertRaisesRegex(RuntimeError, 'Installed launcher changed'):
            self.update()
        self.deploy.stop_shell.assert_not_called()
        self.assertFalse((self.deploy.STATE / 'updates').exists())


if __name__ == '__main__':
    unittest.main()
