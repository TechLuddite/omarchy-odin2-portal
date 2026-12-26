"""Focused regression checks for state, scoped input and speech boundaries.

Runs on the Portal; UInput and evdev device opening are mocked in these tests.
"""
import json
import subprocess
import unittest
from unittest.mock import ANY, Mock, patch

import odin_controls as core
import daemon
import injector
from evdev import ecodes as E


class SpeechGrammar(unittest.TestCase):
    def test_exact_command(self):
        self.assertEqual(core.recognize("Odin, open terminal."), "terminal")

    def test_unrelated_speech_never_executes(self):
        for text in ("do not open terminal", "open terminal and remove files", "rm -rf /", "type open terminal", "", None, "x" * 4001):
            with self.subTest(text=text if text is None else str(text)[:40]):
                self.assertIsNone(core.recognize(text))

    def test_command_catalog_is_closed(self):
        for phrase, action in core.PHRASES.items():
            self.assertEqual(core.recognize(phrase), action)

    def test_voice_chords_are_explicit_and_bounded(self):
        self.assertEqual(core.decode_chord(core.recognize("Press Control + Shift + P.")),
                         {"key": "p", "modifiers": ["Control_L", "Shift_L"]})
        self.assertEqual(core.decode_chord(core.recognize("Press F twelve")), {"key": "F12", "modifiers": []})
        for speech in ("press f13", "hold super", "press control and remove files", "press ctrl $(echo private)"):
            self.assertIsNone(core.recognize(speech))

    def test_voice_chord_cannot_smuggle_arguments(self):
        for action in ("key|--help|", "key|a|arbitrary", "key|a||control"):
            with self.assertRaises(ValueError):
                core.decode_chord(action)


class InputArguments(unittest.TestCase):
    @patch("odin_controls.subprocess.run")
    def test_text_cannot_be_options(self, run):
        core.type_input(text="-d 999 $(echo dangerous)")
        self.assertEqual(run.call_args.args[0], ["wtype", "--", "-d 999 $(echo dangerous)"])
        self.assertNotIn("shell", run.call_args.kwargs)

    @patch("odin_controls.subprocess.run")
    def test_canonical_modifier_and_punctuation(self, run):
        core.type_input(key=";", modifiers=["Control_L"])
        self.assertEqual(run.call_args.args[0], ["wtype", "-M", "ctrl", "-k", "semicolon", "-m", "ctrl"])

    @patch("odin_controls.subprocess.run")
    def test_unknown_keys_rejected(self, run):
        for kwargs in ({"key": "--help"}, {"text": "\x00"}, {"text": "x" * 4001},
                       {"key": "c", "modifiers": ["bad"]}, {"text": "c", "modifiers": ["Control_L"]}):
            with self.assertRaises(ValueError):
                core.type_input(**kwargs)
        run.assert_not_called()

    @patch("odin_controls.subprocess.run")
    def test_focus_id_is_not_a_title(self, run):
        run.return_value = Mock(stdout=json.dumps({"address": "0xab12", "title": "private"}))
        self.assertEqual(core.active_target(), "0xab12")

    @patch("odin_controls.subprocess.run")
    def test_missing_focus_refused(self, run):
        run.return_value = Mock(stdout="{}")
        with self.assertRaises(RuntimeError):
            core.active_target()


class BrokerBoundaries(unittest.TestCase):
    def setUp(self):
        self.patch = patch("daemon.UInput")
        self.ui = self.patch.start().return_value
        self.keyboard_patch = patch("daemon.KeyboardInjector")
        self.typing = self.keyboard_patch.start().return_value
        self.focus_patch = patch("daemon.FocusTracker")
        monitor = self.focus_patch.start().return_value
        monitor.current.return_value = "0x1"
        monitor.ready.return_value = True
        self.worker_patch = patch("daemon.ThreadPoolExecutor")
        executor = self.worker_patch.start().return_value
        executor.submit.side_effect = lambda function: function()
        self.controls = daemon.Controls()
        self.mode_patch = patch.object(self.controls, "publish_mode")
        self.mode_patch.start()
        self.controls.pad = Mock()
        self.controls.pad.active_keys.return_value = []
        self.controls.pad.absinfo.return_value = Mock(value=0, min=0, max=255)
        self.controls.launch = Mock()
        self.controls.mapping = Mock(pointer_allowed=True, peer=object(),
            bound_tokens={'L2', 'R2', 'X', 'Y', 'MODE', 'THUMBL', 'THUMBR', 'L', 'R',
                          'DPAD_LEFT', 'DPAD_RIGHT', 'DPAD_UP', 'DPAD_DOWN'})

    def tearDown(self):
        self.mode_patch.stop()
        self.worker_patch.stop()
        self.focus_patch.stop()
        self.keyboard_patch.stop()
        self.patch.stop()

    def test_default_is_os_without_grabbing_during_construction(self):
        state = self.controls.handle({"command": "status"})
        self.assertTrue(state["desktop"])
        self.assertEqual(state["mode"], "os")
        self.assertTrue(state["os_mode"])
        self.assertFalse(state["grabbed"])
        self.controls.pad.grab.assert_not_called()

    def test_default_os_waits_for_held_input_before_grabbing(self):
        self.controls.down = {E.BTN_SOUTH}
        self.controls.sync_grab()
        self.controls.pad.grab.assert_not_called()
        self.controls.down.clear()
        self.controls.sync_grab()
        self.controls.pad.grab.assert_called_once()
        self.assertTrue(self.controls.grabbed)

    def test_explicit_game_is_passthrough(self):
        self.controls.set_mode('game')
        state = self.controls.handle({"command": "status"})
        self.assertFalse(state["desktop"])
        self.assertFalse(state["grabbed"])
        self.controls.pad.grab.assert_not_called()

    def test_native_owner_never_opens_main_pad_but_keeps_paddles(self):
        self.controls.native_mapper = Mock(enabled=True)
        self.controls.native_mapper.state.return_value = {'mode': 'os'}
        self.controls.refresh_mapping = Mock()
        self.controls.read_paddles = Mock()
        self.controls.find_pad = Mock()
        self.controls.stop = Mock()
        self.controls.stop.wait.side_effect = [False, True]
        self.controls.gamepad_loop()
        self.controls.read_paddles.assert_called_once()
        self.controls.find_pad.assert_not_called()
        self.controls.pad.read.assert_not_called()
        self.controls.pad.grab.assert_not_called()

    def test_native_mode_routes_gesture_to_original_plugin_cli(self):
        self.controls.native_mapper = Mock(enabled=True)
        self.controls.native_mapper.state.return_value = {'mode': 'os'}
        self.controls.cycle_mode()
        self.controls.native_mapper.set_mode.assert_called_once_with('game')
        self.controls.pad.grab.assert_not_called()

    def test_native_status_uses_effective_plugin_state(self):
        self.controls.native_mapper = Mock(enabled=True)
        self.controls.native_mapper.state.return_value = dict(mode='game', controller=True,
            grabbed=False, mapper_connected=True, mapper_ready=False, input_status='game', pointer_status='requires_os')
        state = self.controls.handle({'command': 'status'})
        self.assertEqual(state['input_owner'], 'controller-control')
        self.assertEqual(state['mode'], 'game')
        self.assertFalse(state['grabbed'] or state['mapper_ready'] or state['os_mode'])

    def test_cycle_has_two_modes_and_os_is_exclusive(self):
        self.controls.os_mode = False
        for expected in ('os', 'game', 'os', 'game'):
            self.controls.cycle_mode()
            self.assertEqual(self.controls.mode, expected)
            self.assertEqual(self.controls.grabbed, expected == 'os')

    def test_both_mouse_buttons_hold_and_release_once(self):
        for code, button in ((E.BTN_SOUTH, E.BTN_LEFT), (E.BTN_EAST, E.BTN_RIGHT)):
            with self.subTest(code=code):
                self.controls.set_mode('os')
                self.ui.reset_mock()
                for value in (0, 1, 2, 1):
                    self.controls.button(code, value)
                self.assertEqual(self.ui.write.call_args_list, [unittest.mock.call(E.EV_KEY, button, 1)])
                self.controls.button(code, 0)
                self.assertEqual(self.ui.write.call_args_list[-1], unittest.mock.call(E.EV_KEY, button, 0))

    def test_held_a_waits_for_release_and_game_releases_click(self):
        self.controls.down = {E.BTN_SOUTH}
        self.controls.set_mode('os')
        self.assertFalse(self.controls.grabbed)
        self.controls.button(E.BTN_SOUTH, 0)
        self.controls.sync_grab()
        self.ui.reset_mock()
        self.controls.button(E.BTN_SOUTH, 1)
        self.ui.write.assert_called_once_with(E.EV_KEY, E.BTN_LEFT, 1)
        self.controls.set_mode('game')
        self.ui.write.assert_any_call(E.EV_KEY, E.BTN_LEFT, 0)

    def test_held_b_across_mapper_pause_requires_release(self):
        self.controls.set_mode('os')
        self.controls.button(E.BTN_EAST, 1)
        self.controls.mapping.poll.side_effect = lambda _: setattr(self.controls.mapping, 'pointer_allowed', False)
        self.controls.refresh_mapping()
        self.ui.write.assert_any_call(E.EV_KEY, E.BTN_RIGHT, 0)
        self.controls.mapping.poll.side_effect = lambda _: setattr(self.controls.mapping, 'pointer_allowed', True)
        self.controls.refresh_mapping()
        self.ui.reset_mock()
        self.controls.button(E.BTN_EAST, 1)
        self.controls.button(E.BTN_EAST, 0)
        self.ui.write.assert_not_called()
        self.controls.button(E.BTN_EAST, 1)
        self.ui.write.assert_called_once_with(E.EV_KEY, E.BTN_RIGHT, 1)

    def test_unassigned_shoulders_switch_desktops_without_clicking(self):
        self.controls.set_mode('os')
        self.controls.mapping.bound_tokens -= {'L', 'R'}
        self.ui.reset_mock()
        with patch.object(self.controls, 'action') as action:
            for code in (E.BTN_TL, E.BTN_TR):
                self.controls.button(code, 1)
                self.controls.button(code, 0)
            self.assertEqual(action.call_args_list, [unittest.mock.call('workspace-previous'),
                unittest.mock.call('workspace-next')])
        self.ui.write.assert_not_called()

    def test_first_a_press_after_mapper_connect_uses_sampled_idle_keys(self):
        self.controls.set_mode('os')
        self.controls.mapping.pointer_allowed = False
        self.controls.mapping.poll.side_effect = lambda _: setattr(self.controls.mapping, 'pointer_allowed', True)
        self.controls.refresh_mapping()
        self.ui.reset_mock()
        self.controls.button(E.BTN_SOUTH, 1)
        self.ui.write.assert_called_once_with(E.EV_KEY, E.BTN_LEFT, 1)

    def test_saved_buttons_have_no_duplicate_pointer_or_voice_action(self):
        self.controls.set_mode('os')
        self.controls.launch.reset_mock()
        self.ui.reset_mock()
        for code in (E.BTN_WEST, E.BTN_NORTH, E.BTN_THUMBR, E.BTN_MODE, E.BTN_TL, E.BTN_TR):
            self.controls.button(code, 1)
            self.controls.button(code, 0)
        self.controls.launch.assert_not_called()
        self.ui.write.assert_not_called()
        self.typing.type.assert_not_called()

    def test_mouse_buttons_disabled_in_game_ungrabbed_and_mapper_pause(self):
        for code, button in ((E.BTN_SOUTH, E.BTN_LEFT), (E.BTN_EAST, E.BTN_RIGHT)):
            for mode, grabbed, permitted in (('game', False, True), ('os', False, True), ('os', True, False)):
                with self.subTest(code=code, mode=mode, permitted=permitted):
                    self.controls.os_mode = mode != 'game'
                    self.controls.grabbed = grabbed
                    self.controls.mapping.pointer_allowed = permitted
                    self.ui.reset_mock()
                    self.controls.button(code, 0)
                    self.controls.button(code, 1)
                    self.assertNotIn(unittest.mock.call(E.EV_KEY, button, 1), self.ui.write.call_args_list)

    def test_future_saved_face_mapping_overrides_mouse_default(self):
        for code, token in ((E.BTN_SOUTH, 'A'), (E.BTN_EAST, 'B')):
            self.controls.down.clear()
            self.controls.set_mode('os')
            self.controls.mapping.bound_tokens.add(token)
            self.ui.reset_mock()
            self.controls.button(code, 0)
            self.controls.button(code, 1)
            self.ui.write.assert_not_called()

    def test_triggers_no_longer_have_mouse_fallbacks(self):
        self.controls.set_mode('os')
        self.controls.mapping.bound_tokens -= {'L2', 'R2'}
        self.controls.launch.reset_mock()
        self.ui.reset_mock()
        for code in (E.ABS_Z, E.ABS_RZ):
            for value in (0, 1, 0): self.controls.trigger(code, value)
        self.ui.write.assert_not_called()
        self.controls.launch.assert_not_called()

    def test_legacy_pointer_name_enters_os(self):
        self.controls.set_mode('pointer')
        self.assertEqual(self.controls.mode, 'os')

    def test_paddle_reader_routes_each_order_to_one_action(self):
        from modes import LEFT_PADDLE as L, RIGHT_PADDLE as R
        for first, second, profile in ((L, R, False), (R, L, True)):
            self.controls.paddle_gesture.reset()
            self.controls.paddles = Mock()
            self.controls.paddles.read.return_value = [Mock(type=E.EV_KEY, code=c, value=v)
                for c, v in ((first, 1), (second, 1), (second, 0), (first, 0))]
            self.controls.launch.reset_mock()
            with patch.object(self.controls, 'cycle_mode') as cycle:
                self.controls.read_paddles()
                self.assertEqual(cycle.call_count, 0 if profile else 1)
            self.controls.launch.assert_not_called()

    def test_old_a_r1_chord_never_switches(self):
        self.controls.os_mode = False
        self.controls.down = {E.BTN_SOUTH, E.BTN_TR}
        self.controls.mode_tick(10)
        self.controls.mode_tick(300)
        self.assertEqual(self.controls.mode, 'game')

    def test_solo_right_dictation_is_os_only_and_chord_safe(self):
        from modes import LEFT_PADDLE as L, RIGHT_PADDLE as R
        for os_mode, sequence, expected in [
            (True, [(R, 1), (R, 2), (R, 0)], 1),
            (False, [(R, 1), (R, 0)], 0),
            (True, [(R, 1), (L, 1), (L, 0), (R, 0)], 0),
        ]:
            self.controls.os_mode = os_mode
            self.controls.paddle_gesture.reset()
            self.controls.launch.reset_mock()
            self.controls.paddles = Mock()
            self.controls.paddles.read.return_value = [
                Mock(type=E.EV_KEY, code=code, value=value) for code, value in sequence]
            self.controls.read_paddles()
            self.assertEqual(self.controls.launch.call_count, expected)
            if expected:
                self.assertEqual(self.controls.launch.call_args.args[0][-1], 'toggle')

    def test_solo_left_omavoice_is_os_only_and_chord_safe(self):
        from modes import LEFT_PADDLE as L, RIGHT_PADDLE as R
        for os_mode, sequence, expected in [
            (True, [(L, 1), (L, 2), (L, 0)], 1),
            (False, [(L, 1), (L, 0)], 0),
            (True, [(L, 1), (R, 1), (R, 0), (L, 0)], 0),
            (True, [(L, 1), (R, 1), (L, 0), (R, 0)], 0),
        ]:
            self.controls.os_mode = os_mode
            self.controls.paddle_gesture.reset()
            self.controls.launch.reset_mock()
            self.controls.paddles = Mock()
            self.controls.paddles.read.return_value = [
                Mock(type=E.EV_KEY, code=code, value=value) for code, value in sequence]
            with patch.object(self.controls, 'cycle_mode'):
                self.controls.read_paddles()
            self.assertEqual(self.controls.launch.call_count, expected)
            if expected:
                self.assertEqual(self.controls.launch.call_args.args[0], ['omarchy-voice', 'toggle'])

    def test_solo_left_omavoice_checks_native_mapper_mode(self):
        from modes import LEFT_PADDLE as L
        self.controls.native_mapper = Mock(enabled=True)
        for mode, expected in (('os', 1), ('game', 0)):
            self.controls.native_mapper.state.return_value = {'mode': mode}
            self.controls.paddle_gesture.reset()
            self.controls.launch.reset_mock()
            self.controls.paddles = Mock()
            self.controls.paddles.read.return_value = [
                Mock(type=E.EV_KEY, code=L, value=1),
                Mock(type=E.EV_KEY, code=L, value=0),
            ]
            self.controls.read_paddles()
            self.assertEqual(self.controls.launch.call_count, expected)
            if expected:
                self.assertEqual(self.controls.launch.call_args.args[0], ['omarchy-voice', 'toggle'])

    def test_pointer_transition_waits_for_physical_button_release(self):
        self.controls.down = {E.BTN_SOUTH}
        self.controls.set_mode('pointer')
        self.assertFalse(self.controls.grabbed)
        self.assertTrue(self.controls.mode_wait_release)
        self.controls.button(E.BTN_SOUTH, 0)
        self.controls.sync_grab()
        self.assertTrue(self.controls.grabbed)
        self.controls.button(E.BTN_SOUTH, 1)
        self.controls.set_mode('game')
        self.assertFalse(self.controls.grabbed)
        self.assertEqual(self.controls.down, {E.BTN_SOUTH})
        self.assertTrue(self.controls.mode_wait_release)

    @patch("daemon.subprocess.run")
    def test_keyboard_actions_route_to_luddite_osk(self, run):
        self.controls.action("keyboard-show")
        self.controls.launch.assert_not_called()
        self.assertEqual(run.call_args.args[0], ["omarchy-shell", "luddite-osk", "show"])

    def test_voice_and_dictation_actions_route_to_omavoice_and_odin_dictation(self):
        self.controls.action("voice-toggle")
        self.controls.launch.assert_called_with(["omarchy-voice", "toggle"])
        self.controls.action("dictation-toggle")
        self.assertEqual(self.controls.launch.call_args.args[0][-1], "toggle")
        self.assertTrue(self.controls.launch.call_args.args[0][0].endswith("/.local/bin/odin-dictation"))
        for retired in ("voice-mode", "voice-dictation", "voice-commands"):
            with self.assertRaises(ValueError):
                self.controls.action(retired)

    def test_game_mode_back_button_toggles_osk_without_grab(self):
        from types import SimpleNamespace
        fake_pad = Mock()
        fake_pad.active_keys.return_value = []
        fake_pad.read.side_effect = [
            [SimpleNamespace(type=E.EV_KEY, code=E.BTN_BACK, value=1),
             SimpleNamespace(type=E.EV_KEY, code=E.BTN_BACK, value=2)],
            [SimpleNamespace(type=E.EV_KEY, code=E.BTN_BACK, value=0)],
            [SimpleNamespace(type=E.EV_KEY, code=E.BTN_BACK, value=1)],
        ]
        self.controls.native_mapper = Mock(enabled=True)
        self.controls.native_mapper.state.return_value = {"mode": "os"}
        with patch.object(self.controls, "find_pad", return_value=fake_pad) as find_pad:
            self.controls.read_game_back_button()
            find_pad.assert_not_called()
            self.controls.native_mapper.state.return_value = {"mode": "game"}
            self.controls.game_back_mode_checked = 0.0
            self.controls.read_game_back_button()
            self.controls.read_game_back_button()
            self.controls.read_game_back_button()
            fake_pad.grab.assert_not_called()
            self.assertEqual(self.controls.launch.call_count, 2)
            self.controls.launch.assert_called_with(["omarchy-shell", "luddite-osk", "toggle"])
            self.controls.native_mapper.state.return_value = {"mode": "os"}
            self.controls.game_back_mode_checked = 0.0
            self.controls.read_game_back_button()
            fake_pad.close.assert_called_once()
            self.assertIsNone(self.controls.game_back_pad)

    def test_invalid_ipc_frames_rejected(self):
        for payload in ([], None, 4, "status"):
            with self.assertRaises(ValueError):
                self.controls.handle(payload)

    def test_split_keyboard_ipc_is_removed(self):
        for command in ("keyboard-poll", "keyboard-closed", "keyboard-event"):
            with self.assertRaises(ValueError):
                self.controls.handle({"command": command, "event": {"kind": "hide"}})
        self.assertFalse(self.controls.handle({"command": "status"})["keyboard"])

    @patch("daemon.type_input")
    def test_dictation_focus_change_blocks_input(self, typing):
        self.controls.focus.current.return_value = "0x2"
        reply = self.controls.handle({"command": "type", "text": "private speech", "expected_target": "0x1"})
        self.assertFalse(reply["ok"])
        typing.assert_not_called()

    @patch("daemon.type_input")
    def test_edit_command_focus_change_blocks_input(self, typing):
        self.controls.focus.current.return_value = "0x2"
        reply = self.controls.handle({"command": "action", "action": "paste", "expected_target": "0x1"})
        self.assertFalse(reply["ok"])
        typing.assert_not_called()

    def test_unrecognized_action_refused(self):
        with self.assertRaises(ValueError):
            self.controls.action("delete-files")
        self.controls.launch.assert_not_called()

    @patch("daemon.type_input")
    def test_mode_chord_has_no_enter_or_escape(self, typing):
        self.controls.desktop = True
        self.controls.sync_grab()
        for code, value in ((E.BTN_SELECT, 1), (E.BTN_START, 1), (E.BTN_SELECT, 0), (E.BTN_START, 0)):
            self.controls.button(code, value)
        self.typing.type.assert_not_called()
        self.assertFalse(self.controls.combo_consumed)

    @patch("daemon.type_input")
    def test_single_start_acts_on_release(self, typing):
        self.controls.desktop = True
        self.controls.sync_grab()
        self.controls.button(E.BTN_START, 1)
        self.typing.type.assert_not_called()
        self.controls.button(E.BTN_START, 0)
        self.typing.type.assert_called_once_with(text=None, key="Return", modifiers=[], guard=ANY)

    def test_keyboard_status_hides_private_state(self):
        state = self.controls.handle({"command": "status"})
        self.assertNotIn("target", state)
        self.assertNotIn("endpoint", state)
        self.assertNotIn("transcript", state)

    def test_scope_entry_waits_for_held_button_release(self):
        self.controls.down.add(E.BTN_BACK)
        self.controls.sync_grab()
        self.controls.pad.grab.assert_not_called()
        self.assertFalse(self.controls.grabbed)
        self.controls.button(E.BTN_BACK, 0)
        self.controls.sync_grab()
        self.controls.pad.grab.assert_called_once()

    def test_ipc_grab_resamples_press_not_yet_read(self):
        self.controls.pad.active_keys.return_value = [E.BTN_BACK]
        self.controls.sync_grab()
        self.controls.pad.grab.assert_not_called()
        self.assertFalse(self.controls.grabbed)

    def test_dropped_input_releases_pointer_and_keeps_jobs(self):
        import threading
        self.controls.jobs = {"voice": {"origin": "voice", "cancel": threading.Event()}}
        self.controls.lose_sync()
        self.assertTrue(self.controls.resyncing)
        self.assertFalse(self.controls.jobs["voice"]["cancel"].is_set())
        self.ui.write.assert_any_call(E.EV_KEY, E.BTN_LEFT, 0)

    def test_input_resync_samples_held_keys_and_axes(self):
        self.controls.pad.active_keys.return_value = [E.BTN_START]
        self.controls.pad.absinfo.side_effect = lambda code: Mock(
            min=0 if code in (E.ABS_Z, E.ABS_RZ) else -1408,
            max=1552 if code in (E.ABS_Z, E.ABS_RZ) else 1408,
            value=1552 if code in (E.ABS_Z, E.ABS_RZ) else 0)
        self.controls.resyncing = True
        self.controls.resync_pad()
        self.assertFalse(self.controls.resyncing)
        self.assertEqual(self.controls.down, {E.BTN_START})
        self.assertEqual(self.controls.axes[E.ABS_Z], 1)
        self.assertEqual(self.controls.axes[E.ABS_X], 0)
        self.assertTrue(self.controls.combo_consumed)

    def test_mode_chord_entry_waits_for_both_releases(self):
        self.controls.down.update((E.BTN_SELECT, E.BTN_START))
        self.controls.combo_consumed = True
        self.controls.desktop = True
        self.controls.sync_grab()
        self.controls.pad.grab.assert_not_called()
        self.controls.button(E.BTN_SELECT, 0)
        self.controls.sync_grab()
        self.controls.pad.grab.assert_not_called()
        self.controls.button(E.BTN_START, 0)
        self.controls.sync_grab()
        self.controls.pad.grab.assert_called_once()
        self.typing.type.assert_not_called()

    def test_short_chord_does_not_swallow_mouse_release(self):
        self.controls.desktop = True
        self.controls.sync_grab()
        self.controls.button(E.BTN_SOUTH, 0)
        self.controls.button(E.BTN_SOUTH, 1)
        self.controls.button(E.BTN_SELECT, 1)
        self.controls.button(E.BTN_START, 1)
        self.ui.reset_mock()
        self.controls.button(E.BTN_SOUTH, 0)
        self.ui.write.assert_any_call(E.EV_KEY, E.BTN_LEFT, 0)


class NativeInjector(unittest.TestCase):
    def setUp(self):
        self.patch = patch("injector.UInput")
        self.device = self.patch.start().return_value
        self.typing = injector.KeyboardInjector()

    def tearDown(self):
        self.patch.stop()

    def test_ascii_text_is_not_a_shell_command(self):
        self.typing.type(text="$(echo safe)")
        self.assertFalse(self.typing.pressed)
        self.device.write.assert_any_call(E.EV_KEY, E.KEY_4, 1)

    def test_chord_always_releases_modifier(self):
        self.typing.type(key="c", modifiers=["Control_L"])
        self.device.write.assert_any_call(E.EV_KEY, E.KEY_LEFTCTRL, 0)
        self.assertFalse(self.typing.pressed)

    def test_shifted_symbol_releases_shift(self):
        self.typing.type(text="A!")
        self.device.write.assert_any_call(E.EV_KEY, E.KEY_LEFTSHIFT, 0)
        self.assertFalse(self.typing.pressed)

    @patch("injector.type_input")
    def test_unicode_uses_wayland_fallback(self, fallback):
        self.typing.type(text="café")
        self.assertEqual([call.kwargs["text"] for call in fallback.call_args_list], list("café"))

    def test_invalid_text_rejected(self):
        with self.assertRaises(ValueError):
            self.typing.type(text="\x00")

    def test_focus_change_stops_remaining_keys(self):
        guard = Mock(side_effect=[True, True, False])
        with self.assertRaises(injector.InputCancelled):
            self.typing.type(text="ABC", guard=guard)
        self.assertFalse(self.typing.pressed)
        self.device.write.assert_any_call(E.EV_KEY, E.KEY_LEFTSHIFT, 0)
        self.assertNotIn(unittest.mock.call(E.EV_KEY, E.KEY_B, 1), self.device.write.call_args_list)

    def test_sync_failure_still_releases_modifier(self):
        self.device.syn.side_effect = [OSError("fixture sync failure"), None]
        with self.assertRaises(OSError):
            self.typing.type(key="c", modifiers=["Control_L"])
        self.device.write.assert_any_call(E.EV_KEY, E.KEY_LEFTCTRL, 0)
        self.assertFalse(self.typing.pressed)

    def test_all_function_keys_supported(self):
        for number in range(1, 13):
            self.typing.type(key=f"F{number}")
            self.device.write.assert_any_call(E.EV_KEY, getattr(E, f"KEY_F{number}"), 1)


if __name__ == "__main__":
    unittest.main()
