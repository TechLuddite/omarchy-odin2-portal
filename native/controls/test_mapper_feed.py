"""Real local sockets plus the original mapper decoder/engine; no input devices.

No daemon constructor, keyboard backend, action runner or physical scanner runs.
"""
import io
import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

from mapper_feed import MappingFeed, mapper_classes, claimed_tokens

PLUGIN = Path(os.environ.get('ODIN_MAPPER_TEST_PLUGIN', Path(__file__).parents[2] / 'plugins/controller-control'))
BrokerPad, BrokerDaemon = mapper_classes(PLUGIN)
from engine.config import Config
from engine.combos import ComboEngine
from engine._codes import ABS_CODES as ABS, BTN_CODES as BTN
from engine.devices import DeviceGone


class FeedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runtime = Path(self.temp.name)
        directory = self.runtime / 'odin-controls'
        directory.mkdir()
        self.env = patch.dict(os.environ, XDG_RUNTIME_DIR=str(self.runtime))
        self.env.start(); self.addCleanup(self.env.stop)
        self.feed = MappingFeed()
        self.feed.start(directory / 'mapper.sock')
        self.addCleanup(self.feed.close)
        self.config = Config({'device': {'match': ['pure fixture']}, 'bindings': [{'combo': 'A', 'keys': 'ENTER'},
            {'combo': 'B', 'keys': 'ESC'}, {'combo': 'R2', 'keys': 'SUPER+CTRL+X'},
            {'combo': 'L + A', 'keys': 'CTRL+C'}]})
        self.snapshot = dict(connected=True, name='Pure fixture', path='/fixture/pad', keys=[],
            axes={str(ABS['Z']): dict(min=0, max=1552, value=0),
                  str(ABS['RZ']): dict(min=0, max=1552, value=0)})

    def connect(self):
        stop = threading.Event()
        def accept():
            while not stop.wait(.001): self.feed.poll(lambda: self.snapshot)
        thread = threading.Thread(target=accept)
        thread.start()
        try: pad = BrokerPad(self.config)
        finally: stop.set(); thread.join(timeout=3)
        self.addCleanup(pad.close)
        return pad

    def test_real_decoder_and_chord_engine_preserve_enter_esc_and_r2(self):
        pad = self.connect()
        daemon = BrokerDaemon.__new__(BrokerDaemon)
        daemon.config = self.config
        daemon.engine = ComboEngine(self.config.active_bindings(), self.config.settings)
        daemon.runner = Mock()
        daemon.runner.run.return_value = (True, 'mock output')
        daemon.paused = daemon._mode_release = False
        daemon.emit_buttons = True
        daemon.stream = io.StringIO()
        now = 1.0
        with patch('engine.daemon.mode_allowed', return_value=True):
            for rows, expected in (([[1, BTN['SOUTH'], 1]], 'ENTER'),
                    ([[1, BTN['SOUTH'], 0], [1, BTN['EAST'], 1]], 'ESC'),
                    ([[1, BTN['EAST'], 0], [3, ABS['RZ'], 900]], 'SUPER+CTRL+X')):
                self.feed.send(dict(events=rows))
                daemon._pump(pad, now)
                # A could grow into L+A, so use the original engine's settling timer.
                for activation in daemon.engine.tick(now + .1): daemon._fire(activation)
                self.assertEqual(daemon.runner.run.call_args.args[0].keys, expected)
                now += 1
        self.assertEqual(daemon.runner.run.call_count, 3)

    def test_home_shoulders_and_trigger_keys_use_original_mapper_actions(self):
        self.config = Config({'device': {'match': ['pure fixture']}, 'bindings': [
            {'combo': 'MODE', 'keys': 'SUPER+CTRL+X'},
            {'combo': 'L', 'keys': 'SUPER+SHIFT+TAB'}, {'combo': 'R', 'keys': 'SUPER+TAB'},
            {'combo': 'L2', 'keys': 'ESC'}, {'combo': 'R2', 'keys': 'ENTER'}]})
        pad = self.connect()
        daemon = BrokerDaemon.__new__(BrokerDaemon)
        daemon.config = self.config
        daemon.engine = ComboEngine(self.config.active_bindings(), self.config.settings)
        daemon.runner = Mock()
        daemon.runner.run.return_value = (True, 'mock output')
        daemon.paused = daemon._mode_release = False
        daemon.emit_buttons = True
        daemon.stream = io.StringIO()
        with patch('engine.daemon.mode_allowed', return_value=True):
            for code, expected in ((BTN['MODE'], 'SUPER+CTRL+X'),
                    (BTN['TL'], 'SUPER+SHIFT+TAB'), (BTN['TR'], 'SUPER+TAB')):
                self.feed.send(dict(events=[[1, code, 1], [1, code, 0]]))
                daemon._pump(pad, time.monotonic())
                self.assertEqual(daemon.runner.run.call_args.args[0].keys, expected)
        with patch('engine.daemon.mode_allowed', return_value=True):
            for code, expected in ((ABS['Z'], 'ESC'), (ABS['RZ'], 'ENTER')):
                self.feed.send(dict(events=[[3, code, 900], [3, code, 0]]))
                daemon._pump(pad, time.monotonic())
                self.assertEqual(daemon.runner.run.call_args.args[0].keys, expected)
        self.assertEqual(daemon.runner.run.call_count, 5)
        self.assertFalse({'A', 'B'} & set(claimed_tokens(self.config)))

    def test_held_snapshot_cannot_fire_on_reconnect(self):
        self.snapshot['keys'] = [BTN['SOUTH']]
        pad = self.connect()
        self.feed.send(dict(events=[[1, BTN['EAST'], 1], [1, BTN['SOUTH'], 0], [1, BTN['EAST'], 0]]))
        self.assertEqual(pad.read(), [])
        self.feed.send(dict(events=[[1, BTN['SOUTH'], 1]]))
        self.assertEqual(pad.read(), [('A', True)])

    def test_held_analog_trigger_also_requires_release(self):
        self.snapshot['axes'][str(ABS['RZ'])]['value'] = 1552
        pad = self.connect()
        self.feed.send(dict(events=[[3, ABS['RZ'], 1500], [3, ABS['RZ'], 0]]))
        self.assertEqual(pad.read(), [])
        self.feed.send(dict(events=[[3, ABS['RZ'], 1000]]))
        self.assertEqual(pad.read(), [('R2', True)])

    def test_disconnect_invalidates_input_source(self):
        pad = self.connect()
        self.feed.drop()
        with self.assertRaises(DeviceGone): pad.read()

    def test_pause_enable_and_binding_feedback_controls_pointer_defaults(self):
        pad = self.connect()
        state = dict(enabled=True, paused=False, bound=['A', 'R2'])
        pad.socket.sendall(json.dumps(state).encode()+b'\n')
        self.feed.poll(lambda: self.snapshot)
        self.assertTrue(self.feed.pointer_allowed)
        self.assertEqual(self.feed.bound_tokens, {'A', 'R2'})
        state['paused'] = True
        pad.socket.sendall(json.dumps(state).encode()+b'\n')
        self.feed.poll(lambda: self.snapshot)
        self.assertFalse(self.feed.pointer_allowed)
        state.update(paused=False, enabled=False)
        pad.socket.sendall(json.dumps(state).encode()+b'\n')
        self.feed.poll(lambda: self.snapshot)
        self.assertFalse(self.feed.pointer_allowed)

    def test_invalid_feedback_closes_peer(self):
        pad = self.connect()
        pad.socket.sendall(b'{"enabled":true,"paused":false,"bound":"bad"}\n')
        self.feed.poll(lambda: self.snapshot)
        self.assertIsNone(self.feed.peer)
        self.assertFalse(self.feed.pointer_allowed)

    def test_saved_chord_still_wins_over_single_button(self):
        pad = self.connect()
        engine = ComboEngine(self.config.active_bindings(), self.config.settings)
        self.feed.send(dict(events=[[1, BTN['SOUTH'], 1], [1, BTN['TL'], 1]]))
        fired = []
        for token, pressed in pad.read(): fired.extend(engine.press(token, 1) if pressed else engine.release(token, 1))
        self.assertEqual([a.binding.keys for a in fired], ['CTRL+C'])

    def test_aliased_button_claim_disables_conflicting_pointer_default(self):
        config = Config({'device': {'aliases': {'R': 'MODE'}},
                         'bindings': [{'combo': 'MODE', 'keys': 'SUPER+RETURN'}]})
        self.assertEqual(claimed_tokens(config), ['MODE', 'R'])

    def test_buffered_first_frame_is_processed_when_mapper_connects(self):
        daemon = BrokerDaemon.__new__(BrokerDaemon)
        daemon.config = self.config
        daemon.pads = {}
        daemon.engine = Mock()
        daemon.emit = Mock()
        daemon.emit_state = Mock()
        daemon._pump = Mock()
        # An event arrives in the same read as the initial snapshot.
        class PendingPad:
            path = '/fixture/pad'
            name = 'Pure fixture'
            pending = b'{"events":[[1,304,1]]}\n'
        # rescan's local BrokerPad closure is replaced only for this pure check.
        with patch.object(BrokerPad, '__init__', return_value=None), \
             patch.object(BrokerPad, 'path', PendingPad.path, create=True), \
             patch.object(BrokerPad, 'name', PendingPad.name, create=True), \
             patch.object(BrokerPad, 'pending', PendingPad.pending, create=True):
            daemon.rescan()
        daemon._pump.assert_called_once()


if __name__ == '__main__': unittest.main()
