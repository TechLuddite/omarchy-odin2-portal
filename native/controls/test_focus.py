"""Focus events contain only addresses; missing connections fail closed."""
import unittest
from focus import FocusTracker


class FocusEvents(unittest.TestCase):
    def setUp(self):
        self.focus = FocusTracker()

    def test_unseeded_refuses_input(self):
        with self.assertRaises(RuntimeError):
            self.focus.current()

    def test_private_titles_are_not_retained(self):
        self.focus.accept(b'activewindow>>private class,private title')
        self.assertIsNone(self.focus.address)
        self.assertEqual(self.focus.generation, 0)

    def test_address_update_and_empty_focus(self):
        self.focus.seed(0, '0x123')
        self.focus.accept(b'activewindowv2>>abcd')
        self.assertEqual(self.focus.current(), '0xabcd')
        self.focus.accept(b'activewindowv2>>')
        with self.assertRaises(RuntimeError):
            self.focus.current()

    def test_invalid_event_clears_target(self):
        self.focus.seed(0, '0x123')
        self.focus.accept(b'activewindowv2>>not an address')
        with self.assertRaises(RuntimeError):
            self.focus.current()

    def test_snapshot_cannot_overwrite_newer_event(self):
        self.focus.accept(b'activewindowv2>>abcd')
        self.focus.seed(0, '0x123')
        self.assertEqual(self.focus.current(), '0xabcd')

    def test_disconnect_invalidates_cached_target(self):
        self.focus.seed(0, '0x123')
        self.focus.invalidate()
        with self.assertRaises(RuntimeError):
            self.focus.current()


class FocusSocketLifecycle(unittest.TestCase):
    def test_fragment_disconnect_and_reconnect_fail_closed(self):
        import os
        from pathlib import Path
        import socket
        import tempfile
        import threading
        import time
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            endpoint = Path(directory) / 'hypr' / 'fixture' / '.socket2.sock'
            endpoint.parent.mkdir(parents=True)
            server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            server.bind(str(endpoint))
            server.listen(2)
            server.settimeout(3)
            fragment = threading.Event()
            tracker = FocusTracker()
            snapshots = iter(['0x111', '0x222'])

            def snapshot():
                self.assertTrue(fragment.wait(2))
                return next(snapshots)

            def wait_for(check):
                deadline = time.monotonic() + 3
                while time.monotonic() < deadline:
                    if check():
                        return
                    time.sleep(.01)
                self.fail('Controlled focus socket state timed out')

            with patch.dict(os.environ, {'XDG_RUNTIME_DIR': directory, 'HYPRLAND_INSTANCE_SIGNATURE': 'fixture'}), patch('focus.active_target', side_effect=snapshot):
                tracker.start()
                peer, _ = server.accept()
                try:
                    peer.sendall(b'activewindowv2>>ab')
                    fragment.set()
                    time.sleep(.1)
                    self.assertFalse(tracker.ready())
                    with self.assertRaises(RuntimeError):
                        tracker.current()
                    peer.sendall(b'cd\n')
                    wait_for(tracker.ready)
                    self.assertEqual(tracker.current(), '0xabcd')
                    peer.sendall(b'activewindowv2>>12')
                    wait_for(lambda: not tracker.ready())
                    with self.assertRaises(RuntimeError):
                        tracker.current()
                    peer.sendall(b'34\n')
                    wait_for(tracker.ready)
                    self.assertEqual(tracker.current(), '0x1234')
                    peer.close()
                    wait_for(lambda: not tracker.ready())
                    with self.assertRaises(RuntimeError):
                        tracker.current()
                    peer, _ = server.accept()
                    peer.sendall(b'activewindowv2>>222\n')
                    wait_for(tracker.ready)
                    self.assertEqual(tracker.current(), '0x222')
                finally:
                    tracker.close()
                    peer.close()
                    server.close()

    def test_stop_during_snapshot_cannot_restore_readiness(self):
        tracker = FocusTracker()
        tracker.stop.set()
        tracker.seed(0, '0x111')
        self.assertFalse(tracker.ready())
        with self.assertRaises(RuntimeError):
            tracker.current()


if __name__ == '__main__':
    unittest.main()
