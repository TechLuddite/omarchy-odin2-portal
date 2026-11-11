"""Persistent evdev/uinput keyboard for quick ASCII keys and terminal chords.

Unicode text uses the existing Wayland wtype path. All pressed codes are
released in finally blocks; the device itself closes on daemon shutdown.
"""
import threading
import time
from evdev import UInput, ecodes as E
from odin_controls import MAX_TEXT, MODIFIERS, type_input


class InputCancelled(RuntimeError):
    pass

CHARACTERS = {
    **{chr(code): (getattr(E, "KEY_" + chr(code).upper()), False) for code in range(ord("a"), ord("z") + 1)},
    **{str(number): (getattr(E, "KEY_" + str(number)), False) for number in range(10)},
    " ": (E.KEY_SPACE, False), "\n": (E.KEY_ENTER, False), "\t": (E.KEY_TAB, False),
}
for ordinary, shifted, code in [
    ("-", "_", E.KEY_MINUS), ("=", "+", E.KEY_EQUAL), ("[", "{", E.KEY_LEFTBRACE),
    ("]", "}", E.KEY_RIGHTBRACE), ("\\", "|", E.KEY_BACKSLASH), (";", ":", E.KEY_SEMICOLON),
    ("'", '"', E.KEY_APOSTROPHE), (",", "<", E.KEY_COMMA), (".", ">", E.KEY_DOT),
    ("/", "?", E.KEY_SLASH), ("`", "~", E.KEY_GRAVE),
]:
    CHARACTERS[ordinary] = (code, False)
    CHARACTERS[shifted] = (code, True)
for ordinary, shifted in zip("1234567890", "!@#$%^&*()"):
    CHARACTERS[shifted] = (CHARACTERS[ordinary][0], True)
for lower in "abcdefghijklmnopqrstuvwxyz":
    CHARACTERS[lower.upper()] = (CHARACTERS[lower][0], True)

NAMED = {
    "Backspace": E.KEY_BACKSPACE, "Return": E.KEY_ENTER, "Tab": E.KEY_TAB, "Escape": E.KEY_ESC,
    "Left": E.KEY_LEFT, "Right": E.KEY_RIGHT, "Up": E.KEY_UP, "Down": E.KEY_DOWN,
    "Home": E.KEY_HOME, "End": E.KEY_END, "Delete": E.KEY_DELETE, "Insert": E.KEY_INSERT,
    "Menu": E.KEY_COMPOSE, "Page_Up": E.KEY_PAGEUP, "Page_Down": E.KEY_PAGEDOWN,
    "space": E.KEY_SPACE, **{f"F{number}": getattr(E, f"KEY_F{number}") for number in range(1, 13)},
}
MODS = {"Shift_L": E.KEY_LEFTSHIFT, "Control_L": E.KEY_LEFTCTRL,
        "Alt_L": E.KEY_LEFTALT, "Super_L": E.KEY_LEFTMETA}


class KeyboardInjector:
    def __init__(self):
        codes = {code for code, _ in CHARACTERS.values()} | set(NAMED.values()) | set(MODS.values())
        self.device = UInput({E.EV_KEY: sorted(codes)}, name="Odin Desktop Keyboard")
        self.lock = threading.Lock()
        self.pressed = set()

    def press(self, code):
        self.pressed.add(code)
        self.device.write(E.EV_KEY, code, 1)
        self.device.syn()

    def release(self, code):
        self.device.write(E.EV_KEY, code, 0)
        self.device.syn()
        self.pressed.discard(code)

    def tap(self, code):
        self.press(code)
        time.sleep(0.004)
        self.release(code)
        # GTK text-input commits on this Portal lose batched ASCII events when
        # several complete taps arrive in one compositor frame. Leave a frame
        # interval before the next key; individual thumb presses stay quick.
        time.sleep(0.025)

    def type(self, text=None, key=None, modifiers=None, guard=None):
        modifiers = modifiers or []
        if any(mod not in MODIFIERS for mod in modifiers):
            raise ValueError("Unsupported modifier")
        if key is not None:
            if key in NAMED:
                sequence = [(NAMED[key], False)]
            elif key in CHARACTERS:
                sequence = [CHARACTERS[key]]
            else:
                raise ValueError("Unsupported key")
        elif not modifiers and isinstance(text, str) and len(text) <= MAX_TEXT and "\x00" not in text:
            sequence = [CHARACTERS[character] for character in text] if all(character in CHARACTERS for character in text) else None
        else:
            raise ValueError("Unsupported text")
        with self.lock:
            try:
                if guard and not guard():
                    raise InputCancelled("Input cancelled")
                if sequence is None:
                    # Keep Unicode serialized too. Individual characters allow
                    # cancellation/focus checks between Wayland commits.
                    for character in text:
                        if guard and not guard():
                            raise InputCancelled("Input cancelled")
                        type_input(text=character)
                    return
                for modifier in modifiers:
                    self.press(MODS[modifier])
                for code, shifted in sequence:
                    if guard and not guard():
                        raise InputCancelled("Input cancelled")
                    temporary_shift = shifted and "Shift_L" not in modifiers
                    if temporary_shift:
                        self.press(E.KEY_LEFTSHIFT)
                    self.tap(code)
                    if temporary_shift:
                        self.release(E.KEY_LEFTSHIFT)
            finally:
                self.release_all()

    def release_all(self):
        failed = False
        for code in tuple(self.pressed):
            try:
                self.release(code)
            except OSError:
                failed = True
        if failed:
            # Destroying a broken uinput device releases its state in the seat.
            self.device.close()
            self.pressed.clear()
            raise OSError("Virtual keyboard output failed")

    def close(self):
        with self.lock:
            try:
                self.release_all()
            finally:
                self.device.close()
