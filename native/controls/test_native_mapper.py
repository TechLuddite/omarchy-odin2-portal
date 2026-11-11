"""Pure file/process-status and mocked delegation checks; no input devices."""
import json
import importlib.machinery
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from native_mapper import NativeMapper, process_identity


class NativeMapperTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.runtime = self.home / 'runtime'
        self.mapper = NativeMapper(self.home, self.runtime)
        self.mapper.config.parent.mkdir(parents=True)
        self.mapper.config.write_text(json.dumps({'modes': {'enabled': True, 'active': 'os'}}))
        self.mapper.snapshot.parent.mkdir(parents=True)

    def snapshot(self, **extra):
        data = dict(event='state', pid=os.getpid(), identity=process_identity(os.getpid()),
                    connected=True, effective_exclusive=True, input_ready=True,
                    input_status='ready', pointer_status='ready', active_profile='Portal')
        self.mapper.snapshot.write_text(json.dumps({**data, **extra}))

    def test_absent_marker_keeps_existing_broker(self):
        self.assertFalse(self.mapper.enabled)

    def test_explicit_marker_and_bad_marker_fail_closed(self):
        path = self.home / '.config/odin-controls/native-mapper.json'
        path.parent.mkdir()
        path.write_text('{"enabled":true}')
        self.assertTrue(NativeMapper(self.home, self.runtime).enabled)
        path.write_text('{"enabled":false}')
        with self.assertRaises(ValueError): NativeMapper(self.home, self.runtime)

    def test_live_snapshot_reports_effective_owner(self):
        self.snapshot()
        state = self.mapper.state()
        self.assertEqual(state['mode'], 'os')
        self.assertTrue(state['grabbed'] and state['mapper_ready'])
        self.assertEqual(state['active_profile'], 'Portal')

    def test_stale_reused_missing_or_stopped_process_is_not_ready(self):
        for extra in ({'pid': 99999999}, {'identity': 'stale'}, {'event': 'stopped'}):
            self.snapshot(**extra)
            self.assertFalse(self.mapper.state()['mapper_ready'])
            self.assertFalse(self.mapper.state()['grabbed'])
        self.mapper.snapshot.write_text('{')
        self.assertFalse(self.mapper.state()['mapper_connected'])

    def test_mode_write_is_validated_and_uses_original_cli(self):
        with patch('native_mapper.subprocess.run') as run:
            self.mapper.set_mode('game')
            self.assertEqual(run.call_args.args[0], [str(self.mapper.cli), 'mode', 'game', '--json'])
            with self.assertRaises(ValueError): self.mapper.set_mode('other')
            self.assertEqual(run.call_count, 1)

    def test_bad_config_never_claims_readiness(self):
        self.snapshot()
        for data in ([], {'modes': []}, {'modes': None}):
            self.mapper.config.write_text(json.dumps(data))
            self.assertFalse(self.mapper.state()['mapper_ready'])


class LauncherTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).parents[1] / 'odin-native-mapper'
        cls.launcher = importlib.machinery.SourceFileLoader('native_mapper_launcher', str(source)).load_module()

    def test_stdout_snapshot_keeps_only_status_not_button_stream(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'state.json'
            output = io.StringIO()
            stream = self.launcher.StatusStream(output, path)
            stream.write(json.dumps({'event': 'button', 'button': 'A'}))
            self.assertFalse(path.exists())
            stream.write(json.dumps({'event': 'state', 'input_ready': True}))
            state = json.loads(path.read_text())
            self.assertEqual(state['identity'], process_identity(os.getpid()))
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(state['event'], 'state')
            stream.write(json.dumps({'event': 'stopped'}))
            self.assertEqual(json.loads(path.read_text())['event'], 'stopped')

    def test_portal_legacy_fallback_is_muted_without_scanning(self):
        from unittest.mock import Mock
        class Base:
            @property
            def firing(self): return True
            def rescan(self): self.scanned = True
        cls = self.launcher.portal_daemon_class(Base)
        obj = cls()
        obj.config = SimpleNamespace(modes_enabled=False)
        obj.pads = {'fixture': object()}
        obj._reset_outputs = Mock()
        obj._drop_pad = Mock()
        self.assertFalse(obj.firing)
        obj.rescan()
        self.assertFalse(hasattr(obj, 'scanned'))
        obj._reset_outputs.assert_called_once()
        obj._drop_pad.assert_called_once_with('fixture', 'native modes required on Portal')
        obj.config.modes_enabled = True
        self.assertTrue(obj.firing)
        obj.rescan()
        self.assertTrue(obj.scanned)

    def test_grip_detection_reads_the_capability_bitmap(self):
        with tempfile.TemporaryDirectory() as directory:
            sysfs = Path(directory)
            # Bitmap read from a Portal's ayn-odin2-gamepad.
            (sysfs / 'event3/device/capabilities').mkdir(parents=True)
            (sysfs / 'event3/device/capabilities/key').write_text(
                '3f00000000 0 0 0 7cdb000000400000 0 0 0 0\n')
            # The ROCKNIX rsinput pad: same buttons without grips.
            (sysfs / 'event4/device/capabilities').mkdir(parents=True)
            (sysfs / 'event4/device/capabilities/key').write_text(
                'f00000000 0 0 0 7cdb000000400000 0 0 0 0\n')
            self.assertTrue(self.launcher.has_grips('/dev/input/event3', sysfs))
            self.assertFalse(self.launcher.has_grips('/dev/input/event4', sysfs))
            self.assertFalse(self.launcher.has_grips('/dev/input/event9', sysfs))

    def test_paddle_relay_lifecycle_releases_held_paddles(self):
        from unittest.mock import Mock
        device = Mock()
        factory = Mock(return_value=device)
        relay = self.launcher.PaddleRelay(factory, log=Mock())
        self.assertFalse(relay.send('GRIPL', True))
        relay.sync(True)
        relay.sync(True)
        factory.assert_called_once()
        self.assertTrue(relay.send('GRIPL', True))
        device.write.assert_called_with(1, 704, 1)
        self.assertTrue(relay.send('GRIPR', True))
        self.assertTrue(relay.send('GRIPR', False))
        relay.sync(False)
        device.write.assert_called_with(1, 704, 0)
        device.close.assert_called_once()
        self.assertIsNone(relay.device)

    def test_reconcile_corrects_lost_edges_and_logs_them(self):
        from unittest.mock import Mock
        device, log = Mock(), Mock()
        relay = self.launcher.PaddleRelay(Mock(return_value=device), log=log)
        relay.reconcile({'GRIPL'})
        device.write.assert_not_called()
        relay.sync(True)
        relay.send('GRIPL', True)
        relay.send('GRIPR', True)
        device.write.reset_mock()
        # The right release was lost while the pad was regrabbed.
        relay.reconcile({'GRIPL'})
        device.write.assert_called_once_with(1, 705, 0)
        log.assert_called_with('GRIPR', False, 'reconciled')
        device.write.reset_mock()
        relay.reconcile({'GRIPL'})
        device.write.assert_not_called()

    def test_held_grips_reads_the_kernel_key_state(self):
        def ioctl(fd, request, buffer, mutate):
            self.assertEqual(request, self.launcher.EVIOCGKEY)
            buffer[548 // 8] |= 1 << (548 % 8)
            return 0
        with patch.object(self.launcher.fcntl, 'ioctl', side_effect=ioctl):
            self.assertEqual(self.launcher.held_grips(5), {'GRIPL'})

    def test_relay_log_is_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'odin-controls/paddle-relay.log'
            log = self.launcher.RelayLog(path)
            log.LIMIT = 40
            for _ in range(5):
                log('GRIPL', True, 'event')
            self.assertLessEqual(path.stat().st_size, 80)

    def test_grips_bypass_the_chord_engine_only_while_relayed(self):
        from unittest.mock import Mock
        class Base:
            def _feed(self, path, token, pressed, now, *, activate=True):
                self.fed = (token, pressed, activate)
                return ['activation']
        relay = Mock()
        relay.send.return_value = True
        cls = self.launcher.portal_daemon_class(Base, relay_factory=lambda: relay)
        obj = cls()
        self.assertIsNone(obj._feed('pad', 'GRIPL', True, 0.0))
        relay.send.assert_called_once_with('GRIPL', True)
        self.assertFalse(hasattr(obj, 'fed'))
        self.assertEqual(obj._feed('pad', 'A', True, 0.0, activate=False), ['activation'])
        self.assertEqual(obj.fed, ('A', True, False))
        relay.send.return_value = False
        self.assertEqual(obj._feed('pad', 'GRIPR', False, 0.0), ['activation'])
        self.assertEqual(obj.fed, ('GRIPR', False, True))

    def test_os_boot_default_runs_once_per_boot_and_preserves_shell_mode_changes(self):
        from unittest.mock import Mock
        with tempfile.TemporaryDirectory() as directory:
            runtime = Path(directory)
            config = Mock()
            self.assertTrue(self.launcher.os_boot_default(config, runtime, 'boot-one'))
            config.set_mode.assert_called_once_with('os')
            config.save.assert_called_once()
            self.assertFalse(self.launcher.os_boot_default(config, runtime, 'boot-one'))
            self.assertEqual(config.save.call_count, 1)
            self.assertTrue(self.launcher.os_boot_default(config, runtime, 'boot-two'))
            self.assertEqual(config.save.call_count, 2)

    def test_launcher_passes_shell_stdin_lifecycle_flag_to_original_cli(self):
        import sys
        from contextlib import redirect_stdout
        from types import ModuleType
        from unittest.mock import Mock
        for extra in ([], ['--exit-with-stdin']):
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as directory:
                engine = ModuleType('engine')
                cli = ModuleType('engine.cli')
                daemon = ModuleType('engine.daemon')
                daemon.Daemon = type('FakeDaemon', (), {})
                cli.load = Mock(return_value=object())
                cli.main = Mock(return_value=7)
                engine.cli = cli
                with patch.dict(sys.modules, {'engine': engine, 'engine.cli': cli, 'engine.daemon': daemon}), \
                        patch.object(sys, 'argv', ['odin-native-mapper', 'engine', 'daemon', *extra]), \
                        patch.object(sys, 'path', list(sys.path)), \
                        patch.dict(os.environ, {'XDG_RUNTIME_DIR': directory}), \
                        patch.object(self.launcher, 'os_boot_default') as boot, \
                        patch.object(self.launcher, 'process_identity', return_value='fixture-identity'), \
                        patch.object(self.launcher.Path, 'read_text', return_value='fixture-boot'), \
                        redirect_stdout(io.StringIO()):
                    self.assertEqual(self.launcher.main(), 7)
                cli.main.assert_called_once_with(['daemon', *extra])
                boot.assert_called_once()

    def test_launcher_rejects_unknown_arguments_before_loading_an_engine(self):
        import sys
        with patch.object(sys, 'argv', ['odin-native-mapper', 'engine', 'daemon', '--unknown']):
            with self.assertRaisesRegex(SystemExit, 'Usage'):
                self.launcher.main()


if __name__ == '__main__': unittest.main()
