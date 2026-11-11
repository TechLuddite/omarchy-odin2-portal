"""No microphone I/O: native meter protocol and direct-toggle safety gates."""
import importlib.machinery
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import dictation

control_path = Path(__file__).resolve().parents[1] / 'odin-dictation'
control = importlib.machinery.SourceFileLoader(
    'direct_dictation_control', str(control_path)).load_module()


class DictationProtocol(unittest.TestCase):
    def test_partial_frames_are_reassembled_and_only_levels_returned(self):
        frame = dictation.FRAME.pack(4, -.1, .2, -14)
        peaks, pending = dictation.decode_frames(frame[:7])
        self.assertEqual(peaks, [])
        peaks, pending = dictation.decode_frames(pending + frame[7:] + frame[:3])
        self.assertEqual(peaks, [-14])
        self.assertEqual(pending, frame[:3])

    def test_nonfinite_and_invalid_samples_cannot_reach_qml(self):
        frames = [dictation.FRAME.pack(1, -.1, .2, math.nan),
                  dictation.FRAME.pack(2, -.1, math.inf, -2),
                  dictation.FRAME.pack(3, .2, -.1, -2)]
        self.assertEqual(dictation.decode_frames(b''.join(frames)), ([], b''))

    def test_missing_or_unrecognized_state_is_idle(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)
            self.assertEqual(dictation.read_state(path), 'idle')
            (path / 'state').write_text('recording')
            self.assertEqual(dictation.read_state(path), 'recording')
            (path / 'state').write_text('unrecognized')
            self.assertEqual(dictation.read_state(path), 'idle')

    @patch('dictation.read_state', return_value='recording')
    def test_frontend_shutdown_cancels_invisible_capture(self, state):
        obj = SimpleNamespace(directory=Path('/controlled'), disconnect_audio=Mock(), cancel=Mock())
        dictation.Dictation.shutdown(obj)
        obj.cancel.assert_called_once_with()

    @patch('dictation.read_state', return_value='transcribing')
    def test_frontend_shutdown_cancels_invisible_processing(self, state):
        obj = SimpleNamespace(directory=Path('/controlled'), disconnect_audio=Mock(), cancel=Mock())
        dictation.Dictation.shutdown(obj)
        obj.cancel.assert_called_once_with()

    @patch('dictation.read_state', return_value='idle')
    def test_idle_frontend_shutdown_has_no_capture_action(self, state):
        obj = SimpleNamespace(directory=Path('/controlled'), disconnect_audio=Mock(), cancel=Mock())
        dictation.Dictation.shutdown(obj)
        obj.cancel.assert_not_called()


class ToggleGate(unittest.TestCase):
    def invoke(self, phase, action, ready=True):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); (root / 'voxtype').mkdir()
            (root / 'voxtype/state').write_text(phase)
            def run(*args, **kwargs):
                if args[0] == ['voxtype', 'record', 'start']:
                    (root / 'voxtype/state').write_text('recording')
                return SimpleNamespace(returncode=0)
            with patch.dict(os.environ, XDG_RUNTIME_DIR=d), patch.object(sys, 'argv', ['odin-dictation', action]), \
                    patch.object(control, 'run', side_effect=lambda *args:
                        json.dumps({'connected': ready}) if args[1] == 'odin-native'
                        else (_ for _ in ()).throw(ValueError('No published frontend'))), \
                    patch.object(control.subprocess, 'run', side_effect=run) as spawned:
                if not ready and phase == 'idle' and action in {'toggle', 'start'}:
                    with self.assertRaises(RuntimeError): control.main()
                else:
                    control.main()
                return [c.args[0] for c in spawned.call_args_list]

    def test_idle_toggle_requires_frontend(self):
        self.assertEqual(self.invoke('idle', 'toggle', ready=False), [])

    def test_ready_toggle_starts_ordinary_dictation(self):
        self.assertEqual(self.invoke('idle', 'toggle'), [['voxtype', 'record', 'start']])

    def test_second_toggle_stops_even_without_frontend(self):
        self.assertEqual(self.invoke('recording', 'toggle', ready=False), [['voxtype', 'record', 'stop']])

    def test_processing_toggle_cannot_start_another_recording(self):
        self.assertEqual(self.invoke('transcribing', 'toggle'), [])

    def test_published_frontend_owns_serialized_commands(self):
        with patch.object(sys, 'argv', ['odin-dictation', 'toggle']), \
                patch.object(control, 'run', side_effect=['{"connected":true}', 'queued']) as run:
            control.main()
            self.assertEqual(run.call_args.args, ('omarchy-shell', 'luddite-voice-osd', 'toggle'))

    def test_published_frontend_failure_cannot_fall_back_to_capture(self):
        with patch.object(sys, 'argv', ['odin-dictation', 'start']), \
                patch.object(control, 'run', side_effect=['{"connected":false}', 'unavailable']), \
                patch.object(control.subprocess, 'run') as spawn:
            with self.assertRaises(RuntimeError):
                control.main()
            spawn.assert_not_called()

    def test_stop_remains_available_when_published_observer_is_down(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, XDG_RUNTIME_DIR=directory), \
                patch.object(sys, 'argv', ['odin-dictation', 'stop']), \
                patch.object(control, 'run', side_effect=['{"connected":false}', 'unavailable']), \
                patch.object(control.subprocess, 'run') as spawn:
            control.main()
            spawn.assert_called_once_with(['voxtype', 'record', 'stop'], check=True, timeout=4)


if __name__ == '__main__':
    unittest.main()
