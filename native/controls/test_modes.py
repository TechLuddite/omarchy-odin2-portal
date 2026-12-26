"""Gesture ordering, reconnect boundaries and responsive work-area checks."""
import unittest
from modes import PaddleCycle, MouseTrigger, LEFT_PADDLE as L, RIGHT_PADDLE as R
from layout import panel_bounds


class PaddleTests(unittest.TestCase):
    def test_left_hold_each_right_tap_cycles_once(self):
        gesture = PaddleCycle()
        self.assertFalse(gesture.event(L, 1))
        for _ in range(3):
            self.assertEqual(gesture.event(R, 1), 'controller')
            self.assertFalse(gesture.event(R, 1))
            self.assertFalse(gesture.event(R, 2))
            self.assertFalse(gesture.event(R, 0))
        self.assertFalse(gesture.event(L, 0))
        self.assertFalse(gesture.event(R, 1))

    def test_reverse_chord_never_reactivates_mobile(self):
        gesture = PaddleCycle()
        self.assertFalse(gesture.event(R, 1))
        for _ in range(3):
            self.assertIsNone(gesture.event(L, 1))
            for value in (1, 2, 0):
                self.assertFalse(gesture.event(L, value))
        self.assertFalse(gesture.event(R, 0))

    def test_right_only_release_dictates_once(self):
        gesture = PaddleCycle()
        for code, value in ((R, 1), (R, 1), (R, 2)):
            self.assertFalse(gesture.event(code, value))
        self.assertEqual(gesture.event(R, 0), 'dictation')
        self.assertIsNone(gesture.event(R, 0))

    def test_left_only_release_toggles_voice_once(self):
        gesture = PaddleCycle()
        for code, value in ((L, 1), (L, 1), (L, 2)):
            self.assertFalse(gesture.event(code, value))
        self.assertEqual(gesture.event(L, 0), 'voice')
        self.assertIsNone(gesture.event(L, 0))

    def test_any_chord_participation_cancels_solo_actions(self):
        for sequence in [((L,1),(R,1),(L,0),(R,0)),
                         ((L,1),(R,1),(R,0),(L,0)),
                         ((R,1),(L,1),(L,0),(R,0)),
                         ((R,1),(L,1),(R,0),(L,0))]:
            gesture = PaddleCycle()
            actions = [gesture.event(*event) for event in sequence]
            self.assertNotIn('dictation', actions)
            self.assertNotIn('voice', actions)
            gesture.event(R, 1)
            self.assertEqual(gesture.event(R, 0), 'dictation')
            gesture.event(L, 1)
            self.assertEqual(gesture.event(L, 0), 'voice')

    def test_anchor_release_cannot_reverse_direction_until_both_up(self):
        for first, second, action in ((L, R, 'controller'), (R, L, None)):
            gesture = PaddleCycle()
            gesture.event(first, 1)
            self.assertEqual(gesture.event(second, 1), action)
            for code, value in ((first, 0), (first, 1), (first, 0), (second, 0)):
                self.assertFalse(gesture.event(code, value))
            gesture.event(second, 1)
            self.assertEqual(gesture.event(first, 1), None if action == 'controller' else 'controller')

    def test_reconnect_or_overflow_requires_both_released(self):
        for down in ((L,), (R,), (L, R)):
            gesture = PaddleCycle()
            gesture.reset(down)
            for code, value in ((L, 1), (R, 1), (R, 0), (R, 1), (L, 0), (R, 0)):
                self.assertFalse(gesture.event(code, value))
            self.assertFalse(gesture.event(L, 1))
            self.assertEqual(gesture.event(R, 1), 'controller')


class MouseTriggerTests(unittest.TestCase):
    def test_click_holds_through_hysteresis_and_releases_once(self):
        trigger = MouseTrigger()
        self.assertIsNone(trigger.event(0, True))
        self.assertIs(trigger.event(.5, True), True)
        for value in (1, .44, .5, .3, .5):
            self.assertIsNone(trigger.event(value, True))
        self.assertIs(trigger.event(.2, True), False)
        self.assertIsNone(trigger.event(0, True))
        self.assertIs(trigger.event(.5, True), True)

    def test_startup_and_disable_require_release_before_new_click(self):
        trigger = MouseTrigger()
        self.assertIsNone(trigger.event(1, True))
        trigger.event(0, True)
        self.assertIs(trigger.event(1, True), True)
        self.assertIs(trigger.event(1, False), False)
        self.assertIsNone(trigger.event(1, True))
        trigger.event(0, True)
        self.assertIs(trigger.event(1, True), True)
        trigger.reset()
        self.assertIsNone(trigger.event(1, True))


class WorkAreaTests(unittest.TestCase):
    def monitor(self, **fields):
        return dict(width=1080, height=1920, scale=1.5, transform=1,
                    name='DSI-1', focused=True, reserved=[0, 26, 0, 20], **fields)

    def test_landscape_and_osk_work_area(self):
        monitor = self.monitor()
        self.assertEqual(panel_bounds([monitor]), (500, 650))
        monitor['reserved'][3] = 280
        self.assertEqual(panel_bounds([monitor]), (500, 390))

    def test_portrait_scale_and_small_area(self):
        monitor = self.monitor()
        monitor['transform'] = 0
        self.assertEqual(panel_bounds([monitor]), (500, 1210))
        monitor.update(width=300, height=200, scale=2)
        self.assertEqual(panel_bounds([monitor]), (126, 30))

    def test_selected_output_wins_over_focused_output(self):
        monitor = self.monitor()
        other = dict(monitor, name='external', width=400, height=300, transform=0)
        self.assertEqual(panel_bounds([monitor, other], 'external'), (242, 130))


if __name__ == '__main__':
    unittest.main()
