"""Game/OS modes and direction-locked rear-paddle gestures."""
MODES = ('game', 'os')
LABELS = {'game': 'Game Mode', 'os': 'OS Mode'}
DESCRIPTIONS = {
    'game': 'Gamepad passes through to games',
    'os': 'Mouse + keyboard',
}
LEFT_PADDLE, RIGHT_PADDLE = 704, 705  # BTN_TRIGGER_HAPPY1 / 2


class PaddleCycle:
    def __init__(self):
        self.reset()

    def reset(self, down=()):
        self.down = set(down) & {LEFT_PADDLE, RIGHT_PADDLE}
        self.blocked = bool(self.down)
        self.anchor = None
        self.solo = None

    def event(self, code, value):
        if code not in (LEFT_PADDLE, RIGHT_PADDLE) or value not in (0, 1):
            return None
        if bool(value) == (code in self.down):
            return None
        was_empty = not self.down
        if value:
            self.down.add(code)
        else:
            self.down.discard(code)
        if self.blocked:
            if not self.down:
                self.blocked = False
            return None
        if was_empty and value:
            self.anchor = code
            self.solo = code
            return None
        if value and code != self.anchor:
            self.solo = None
        if code == self.anchor and not value:
            action = None
            if self.solo == RIGHT_PADDLE and not self.down:
                action = 'dictation'
            elif self.solo == LEFT_PADDLE and not self.down:
                action = 'voice'
            self.anchor = None
            self.solo = None
            self.blocked = bool(self.down)
            return action
        if value and self.anchor in self.down:
            return 'controller' if self.anchor == LEFT_PADDLE else None
        return None


class MouseTrigger:
    """Hold-to-drag with hysteresis and release before rearming."""
    def __init__(self): self.reset()

    def reset(self, released=False):
        self.ready = released
        self.pressed = False

    def event(self, value, enabled):
        if not enabled:
            changed = False if self.pressed else None
            self.reset(value <= 0.25)
            return changed
        if value <= 0.25:
            self.ready = True
            if self.pressed:
                self.pressed = False
                return False
        elif value >= 0.45 and self.ready and not self.pressed:
            self.pressed = True
            return True
        return None
