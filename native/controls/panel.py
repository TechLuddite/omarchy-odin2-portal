#!/usr/bin/env python3
"""Backend for the Omarchy-native controls panel; no custom widget painting."""
import gi
gi.require_version('Gio', '2.0')
from gi.repository import Gio, GLib
from odin_controls import request
from ui_bridge import View


class Panel(Gio.Application):
    def __init__(self):
        super().__init__(application_id='org.techluddite.OdinControlPanel')
        self.frontend = None
        self.failure = None
        self.state = {}
        self.connect('activate', self.activate)

    def activate(self, _):
        if self.frontend:
            self.frontend.present()
            return
        actions = ('terminal', 'browser', 'files', 'keyboard-show', 'voice-toggle',
                   'dictation-toggle', 'workspace-previous', 'workspace-next',
                   'right-click', 'gamepad-mode-toggle')
        self.frontend = View(self, 'controls', 'Odin Controls',
            {name: (lambda action=name: self.action(action)) for name in actions},
            metadata=lambda: self.state)
        self.status = self.frontend.value('status', 'Checking controller…')
        self.poll()
        self.frontend.present()
        GLib.timeout_add(1000, self.poll)

    def action(self, action):
        try:
            self.failure = None if request('action', action=action).get('ok') else 'Action failed'
        except (OSError, ValueError, RuntimeError):
            self.failure = 'Control service unavailable'
        self.poll()

    def poll(self):
        try:
            self.state = request('status')
            self.status.set_label(self.failure or self.state.get('notice', 'Ready'))
        except (OSError, ValueError, RuntimeError):
            self.status.set_label('Control service unavailable')
        return True


if __name__ == '__main__':
    raise SystemExit(Panel().run([]))
