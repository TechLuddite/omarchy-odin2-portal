"""Pure geometry selection: unrelated desktop surfaces never arm dismissal."""
import importlib.machinery
import importlib.util
from pathlib import Path
import unittest

loader = importlib.machinery.SourceFileLoader('osk_state', str(Path(__file__).parents[1] / 'odin-osk-state'))
spec = importlib.util.spec_from_loader(loader.name, loader)
osk = importlib.util.module_from_spec(spec)
loader.exec_module(osk)


class Geometry(unittest.TestCase):
    def test_absent_keyboard_has_no_gesture_region(self):
        self.assertEqual(osk.geometry({'DSI-1': {'levels': {'3': [dict(namespace='omarchy.bar', x=0, y=0)]}}}),
                         dict(visible=False))

    def test_uses_actual_keyboard_position_and_output(self):
        self.assertEqual(osk.geometry({'external': {'levels': {'2': [dict(namespace='moarchy-keyboard', x=1280, y=520)]}}}),
                         dict(visible=True, output='external', x=1280, y=520))


if __name__ == '__main__': unittest.main()
