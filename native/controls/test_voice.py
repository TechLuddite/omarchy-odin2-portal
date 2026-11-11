"""No microphone/device I/O: verify cancellation and diagnostic boundaries."""
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
import voice


def fixture():
    obj = SimpleNamespace(process_lock=threading.RLock(), cancelled=threading.Event(),
                          input_job="controlled-job", recorder=None, transcriber=Mock(), busy=True,
                          closing=False, status=Mock(), stop_button=Mock(), result=Mock(), evidence=None,
                          fixture_source=None, mode="commands", pending_mode=None, start_pending=None, target="0x1")
    obj.cancel_input = lambda: voice.Voice.cancel_input(obj)
    obj.end_process = Mock()
    return obj


class VoiceBoundaries(unittest.TestCase):
    @patch("voice.subprocess.Popen")
    def test_missing_visible_frontend_refuses_capture(self, process):
        obj = fixture()
        obj.busy = False
        obj.start_pending = 42
        obj.frontend = SimpleNamespace(visible=False)
        obj.finished = Mock()
        self.assertFalse(voice.Voice.start_capture(obj))
        self.assertIsNone(obj.start_pending)
        obj.finished.assert_called_once_with('Recording refused — visible interface unavailable')
        process.assert_not_called()

    @patch("voice.GLib.source_remove")
    def test_stop_cancels_scheduled_capture_before_microphone_starts(self, remove):
        obj = fixture()
        obj.busy = False
        obj.start_pending = 42
        obj.finished = Mock()
        voice.Voice.stop_capture(obj)
        remove.assert_called_once_with(42)
        self.assertIsNone(obj.start_pending)
        obj.finished.assert_called_once_with("Cancelled")

    @patch("voice.active_target", side_effect=RuntimeError("no fixture focus"))
    @patch("voice.subprocess.Popen")
    def test_focus_failure_finishes_diagnostic_without_capture(self, process, target):
        obj = fixture()
        obj.busy = False
        obj.evidence = {"controlled": True}
        obj.finished = Mock()
        voice.Voice.start_capture(obj)
        obj.finished.assert_called_once_with("Focus an application before listening")
        process.assert_not_called()

    def test_dedicated_profile_rejects_remote_speech_mode(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.toml"
            path.write_text('[whisper]\nmode = "remote"\n')
            with self.assertRaises(ValueError):
                voice.local_profile(path)
            path.write_text('whisper = "invalid table"\n')
            with self.assertRaises(ValueError):
                voice.local_profile(path)
            path.write_text('[whisper]\nmode = "local"\nmodel = "base.en"\n')
            self.assertEqual(voice.local_profile(path), path)

    def test_two_busy_mode_toggles_preserve_parity_without_recording(self):
        obj = fixture()
        obj.activate = Mock()
        cmd = Mock()
        cmd.get_arguments.return_value = ["odin-voice", "--mode", "toggle"]
        self.assertEqual(voice.Voice.command_line(obj, None, cmd), 0)
        self.assertEqual(obj.pending_mode, "dictation")
        self.assertEqual(voice.Voice.command_line(obj, None, cmd), 0)
        self.assertEqual(obj.pending_mode, "commands")
        self.assertIsNone(obj.recorder)

    @patch("voice.time.monotonic", return_value=20)
    @patch("voice.threading.Thread")
    def test_natural_expiry_after_watchdog_does_not_cancel_asr(self, thread, now):
        obj = fixture()
        obj.started = 0
        obj.recorder = Mock()
        obj.recorder.poll.return_value = 0
        self.assertFalse(voice.Voice.tick(obj))
        self.assertFalse(obj.cancelled.is_set())
        thread.assert_not_called()

    @patch("voice.threading.Thread")
    @patch("voice.request", return_value={"ok": True})
    def test_stop_asr_cancels_process_and_known_job(self, request, thread):
        obj = fixture()
        voice.Voice.stop_capture(obj)
        self.assertTrue(obj.cancelled.is_set())
        self.assertTrue(obj.busy)
        request.assert_called_once_with("input-cancel", job="controlled-job")
        thread.assert_called_once_with(target=obj.end_process, args=(obj.transcriber,), daemon=True)

    @patch("voice.request", side_effect=[OSError("fixture IPC failure"), {"ok": True}])
    def test_poll_failure_cancels_known_job(self, request):
        obj = fixture()
        with self.assertRaises(OSError):
            voice.Voice.wait_input(obj, {"job": "controlled-job"})
        self.assertEqual(request.call_args.kwargs, {"job": "controlled-job"})
        self.assertEqual(request.call_args.args, ("input-cancel",))

    @patch("voice.request", return_value={"state": "complete"})
    def test_completed_job_not_cancelled(self, request):
        obj = fixture()
        self.assertTrue(voice.Voice.wait_input(obj, {"job": "controlled-job"})["ok"])
        request.assert_called_once_with("input-status", job="controlled-job")

    @patch("voice.request", return_value={"ok": True})
    def test_cancelled_job_not_polled_again(self, request):
        obj = fixture()
        obj.cancelled.set()
        self.assertFalse(voice.Voice.wait_input(obj, {"job": "controlled-job"})["ok"])
        request.assert_called_once_with("input-cancel", job="controlled-job")

    def test_busy_diagnostic_cannot_retain_another_capture(self):
        obj = fixture()
        obj.activate = Mock()
        cmd = Mock()
        cmd.get_arguments.return_value = ["odin-voice", "--diagnostic", "--record-once"]
        self.assertEqual(voice.Voice.command_line(obj, None, cmd), 1)
        self.assertIsNone(obj.evidence)
        self.assertIsNone(obj.fixture_source)

    @patch("voice.active_target", return_value="0x1")
    @patch("voice.subprocess.Popen", side_effect=OSError("fixture unavailable"))
    def test_capture_start_failure_clears_visible_state(self, process, target):
        obj = fixture()
        obj.busy = False
        obj.finished = Mock()
        self.assertFalse(voice.Voice.start_capture(obj))
        obj.finished.assert_called_once_with("Microphone unavailable — check the input route")


if __name__ == "__main__":
    unittest.main()
