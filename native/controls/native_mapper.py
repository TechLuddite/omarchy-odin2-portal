"""Portal-only delegation to Controller Control's native ownership test build.

This module opens no input devices and never synthesizes input. The marker is
read at broker startup; enabling/disabling it requires a coordinated restart.
"""
import json
import os
from pathlib import Path
import subprocess


def process_identity(pid):
    # starttime prevents a stale snapshot from becoming live after PID reuse.
    text = Path(f'/proc/{int(pid)}/stat').read_text()
    return text[text.rfind(')') + 2:].split()[19]


class NativeMapper:
    def __init__(self, home=None, runtime=None):
        self.home = Path(home or Path.home())
        self.runtime = Path(runtime or os.environ.get('XDG_RUNTIME_DIR', f'/run/user/{os.getuid()}'))
        self.config = self.home / '.config/controller-control/config.json'
        self.cli = self.home / '.config/omarchy/plugins/co.klair.controller-control/bin/controller-control'
        self.snapshot = self.runtime / 'odin-controls/native-mapper-state.json'
        marker = self.home / '.config/odin-controls/native-mapper.json'
        self.enabled = False
        if marker.exists():
            # A malformed marker fails startup rather than re-enabling a rival owner.
            data = json.loads(marker.read_text())
            if not isinstance(data, dict) or data.get('enabled') is not True:
                raise ValueError('Invalid native mapper ownership marker')
            self.enabled = True

    def state(self):
        result = dict(mode='game', controller=False, grabbed=False,
                      mapper_connected=False, mapper_ready=False,
                      input_status='unavailable', pointer_status='unavailable')
        try:
            config = json.loads(self.config.read_text())
            modes = config.get('modes', {})
            if modes.get('enabled') is True and modes.get('active') in {'game', 'os'}:
                result['mode'] = modes['active']
            state = json.loads(self.snapshot.read_text())
            if state['identity'] != process_identity(state['pid']):
                return result
            if state.get('event') != 'state':
                return result
            result.update(controller=state.get('connected') is True,
                          grabbed=state.get('effective_exclusive') is True,
                          mapper_connected=True,
                          mapper_ready=state.get('input_ready') is True,
                          input_status=state.get('input_status', 'unavailable'),
                          pointer_status=state.get('pointer_status', 'unavailable'),
                          active_profile=state.get('active_profile', 'Current'))
        except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
            pass
        return result

    def set_mode(self, mode):
        if mode not in {'game', 'os'}:
            raise ValueError('Unknown native mapper mode')
        subprocess.run([str(self.cli), 'mode', mode, '--json'], check=True,
                       capture_output=True, text=True, timeout=4)

