import argparse
import importlib.util
from pathlib import Path
import unittest

path = Path(__file__).resolve().parents[1] / 'scripts/portal-panel.py'
spec = importlib.util.spec_from_file_location('portal_panel', path)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


class PanelBridgeTests(unittest.TestCase):
    def args(self, **changes):
        result = dict(panel='hardware', command='inspect', value=None, count=3, interval=1, changes_only=False)
        return argparse.Namespace(**(result | changes))

    def test_inspection_and_status_routes_are_scoped(self):
        self.assertEqual(bridge.request_for(self.args())['target'], 'odin2-portal-hardware')
        request = bridge.request_for(self.args(panel='status', command='watch'))
        self.assertEqual((request['target'], request['method'], request['watch']), ('odin-native', 'status', True))

    def test_navigation_cannot_execute_code_or_write_hardware(self):
        import json
        request = bridge.request_for(self.args(command='section', value='fan'))
        self.assertEqual(json.loads(request['args'][0]), {'op': 'section', 'value': 'fan'})
        self.assertEqual(request['method'], 'navigate')
        for changes in [dict(command='section', value='Qt.quit()'), dict(command='scroll', value='nan'),
                        dict(panel='status', command='open'), dict(command='open', value='unexpected')]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                bridge.request_for(self.args(**changes))

    def test_summary_includes_visible_geometry_and_marks_failure(self):
        value = {'open': True, 'tab': 'controls', 'section': 'fan', 'stale': False,
                 'scene': {'nodes': [{'in_view': True, 'text': 'Speed', 'bounds': dict(x=1, y=2, width=30, height=10)},
                                     {'in_view': False, 'text': 'hidden'}], 'truncated': False}}
        text = bridge.summary(value, 'hardware')
        self.assertIn('1,2 30x10', text)
        self.assertNotIn('hidden', text)
        self.assertTrue(bridge.summary({'bridge_error': 'offline'}, 'hardware').startswith('STALE:'))

    def test_status_summary_lists_open_views(self):
        value = {'views': ['controls', 'voice'], 'sizes': {'controls': dict(width=400, height=300)},
                 'width': 1080, 'height': 1240}
        self.assertEqual(bridge.summary(value, 'status'), 'odin-ui views=[controls 400x300, voice] area=1080x1240')

    def test_summary_deduplicates_control_label_and_bounds_parent_cycles(self):
        bounds = dict(x=0, y=0, width=100, height=30)
        value = {'scene': {'nodes': [
            dict(path='button', parent='', text='Power', in_view=True, bounds=bounds),
            dict(path='button/label', parent='button', text='Power', in_view=True, bounds=bounds),
            dict(path='cycle', parent='cycle', text='Other', in_view=True, bounds=bounds)]}}
        text = bridge.summary(value, 'hardware')
        self.assertEqual(text.count('Power'), 1)


if __name__ == '__main__':
    unittest.main()
