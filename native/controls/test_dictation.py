"""No microphone I/O: direct-toggle safety gates for Luddite Voice OSD and native Voxtype OSD."""
import importlib.machinery
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

control_path = Path(__file__).resolve().parents[1] / 'odin-dictation'
control = importlib.machinery.SourceFileLoader(
    'direct_dictation_control', str(control_path)).load_module()


class NativeOsdConfig(unittest.TestCase):
    def test_native_osd_enabled_reads_voxtype_toml(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = Path(d) / 'config.toml'
            self.assertFalse(control.native_osd_enabled(cfg))
            cfg.write_text('[osd]\nenabled = false\n')
            self.assertFalse(control.native_osd_enabled(cfg))
            cfg.write_text('[osd]\nenabled = true\nfrontend = "quickshell"\nstyle = "luddite"\n')
            self.assertTrue(control.native_osd_enabled(cfg))
            cfg.write_text('not = [valid toml')
            self.assertFalse(control.native_osd_enabled(cfg))


class ToggleGate(unittest.TestCase):
    def invoke(self, phase, action, native_osd=True):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'voxtype').mkdir()
            (root / 'voxtype/state').write_text(phase)

            def run(*args, **kwargs):
                if args[0] == ['voxtype', 'record', 'start']:
                    (root / 'voxtype/state').write_text('recording')
                return SimpleNamespace(returncode=0)

            with patch.dict(os.environ, XDG_RUNTIME_DIR=d), \
                    patch.object(sys, 'argv', ['odin-dictation', action]), \
                    patch.object(control, 'run', side_effect=ValueError('No published frontend')), \
                    patch.object(control, 'native_osd_enabled', return_value=native_osd), \
                    patch.object(control.subprocess, 'run', side_effect=run) as spawned:
                if not native_osd and phase == 'idle' and action in {'toggle', 'start'}:
                    with self.assertRaises(RuntimeError):
                        control.main()
                else:
                    control.main()
                return [c.args[0] for c in spawned.call_args_list]

    def test_idle_toggle_requires_frontend_or_native_osd(self):
        self.assertEqual(self.invoke('idle', 'toggle', native_osd=False), [])

    def test_ready_native_osd_toggle_starts_ordinary_dictation(self):
        self.assertEqual(self.invoke('idle', 'toggle', native_osd=True), [['voxtype', 'record', 'start']])

    def test_second_toggle_stops_even_without_frontend(self):
        self.assertEqual(self.invoke('recording', 'toggle', native_osd=False), [['voxtype', 'record', 'stop']])

    def test_processing_toggle_cannot_start_another_recording(self):
        self.assertEqual(self.invoke('transcribing', 'toggle', native_osd=True), [])

    def test_published_frontend_owns_serialized_commands(self):
        with patch.object(sys, 'argv', ['odin-dictation', 'toggle']), \
                patch.object(control, 'run', side_effect=['{"connected":true}', 'queued']) as run:
            control.main()
            self.assertEqual(run.call_args.args, ('omarchy-shell', 'luddite-voice-osd', 'toggle'))

    def test_published_frontend_failure_cannot_fall_back_to_capture(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.dict(os.environ, XDG_RUNTIME_DIR=directory), \
                patch.object(sys, 'argv', ['odin-dictation', 'start']), \
                patch.object(control, 'run', side_effect=['{"connected":false}', 'unavailable']), \
                patch.object(control.subprocess, 'run') as spawn:
            with self.assertRaises(RuntimeError):
                control.main()
            spawn.assert_not_called()

    def test_stop_remains_available_when_published_observer_is_down(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.dict(os.environ, XDG_RUNTIME_DIR=directory), \
                patch.object(sys, 'argv', ['odin-dictation', 'stop']), \
                patch.object(control, 'run', side_effect=['{"connected":false}', 'unavailable']), \
                patch.object(control.subprocess, 'run') as spawn:
            control.main()
            spawn.assert_called_once_with(['voxtype', 'record', 'stop'], check=True, timeout=4)


if __name__ == '__main__':
    unittest.main()
