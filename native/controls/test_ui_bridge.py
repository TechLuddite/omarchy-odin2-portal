"""Actual local sockets: visible-front-end gating and bounded protocol checks."""
import json
import os
from pathlib import Path
import socket
import tempfile
import unittest
from unittest.mock import Mock, patch
from ui_bridge import View


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.environment = patch.dict(os.environ, XDG_RUNTIME_DIR=self.directory.name)
        self.environment.start()
        self.application = Mock()
        self.capture = Mock()
        self.view = View(self.application, 'voice', 'Fixture', {'listen': self.capture})
        self.client = socket.socket(socket.AF_UNIX)
        self.client.connect(str(self.view.path))
        self.view.accept()

    def tearDown(self):
        self.view.shutdown()
        self.client.close()
        self.environment.stop()
        self.directory.cleanup()

    def send(self, state):
        self.client.sendall(json.dumps(state).encode() + b'\n')
        self.view.read(None, 1)

    def test_actions_require_live_visible_heartbeat(self):
        self.send({'action': 'listen'})
        self.capture.assert_not_called()
        self.send({'action': 'ready'})
        self.assertTrue(self.view.visible)
        self.send({'action': 'listen'})
        self.capture.assert_called_once()

    def test_unknown_action_cannot_execute_a_command(self):
        self.send({'action': 'ready'})
        self.send({'action': 'sh -c arbitrary'})
        self.capture.assert_not_called()

    def test_dead_frontend_quits_backend(self):
        self.send({'action': 'ready'})
        self.view.heartbeat -= 3
        self.assertFalse(self.view.visible)
        self.assertFalse(self.view.publish())
        self.application.quit.assert_called_once()

    def test_frontend_that_never_renders_times_out(self):
        self.view.started -= 7
        self.assertFalse(self.view.publish())
        self.application.quit.assert_called_once()

    def test_malformed_or_oversized_request_quits(self):
        self.client.sendall(b'x' * 8192)
        self.view.read(None, 1)
        self.view.read(None, 1)
        self.client.sendall(b'x')
        self.assertFalse(self.view.read(None, 1))
        self.application.quit.assert_called_once()

    def test_private_mode_and_state_coalescing(self):
        self.assertEqual(self.view.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.view.directory.stat().st_mode & 0o777, 0o700)
        value = self.view.value('status', 'Microphone off')
        self.view.publish()
        state = json.loads(self.client.recv(65536))
        self.assertEqual(state['widgets']['status']['label'], 'Microphone off')
        value.set_fraction(2)
        self.assertEqual(value.state['fraction'], 1)


if __name__ == '__main__':
    unittest.main()
