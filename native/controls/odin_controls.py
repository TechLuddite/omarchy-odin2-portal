"""Shared, local-only Portal input state and a closed desktop command grammar.

No model, microphone, shell expansion or network requests live in this module.
"""
import json
import os
from pathlib import Path
import re
import socket
import subprocess

MAX_TEXT = 4000


KEYS = {
    "Backspace", "Return", "Tab", "Escape", "Left", "Right", "Up", "Down",
    "Home", "End", "Delete", "Insert", "Menu", "Page_Up", "Page_Down",
} | {f"F{number}" for number in range(1, 13)}
MODIFIERS = {"Shift_L", "Control_L", "Alt_L", "Super_L"}
MODIFIER_FLAGS = {"Shift_L": "shift", "Control_L": "ctrl", "Alt_L": "alt", "Super_L": "logo"}
KEYSYM_NAMES = dict(zip(
    " !\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~",
    ("space", "exclam", "quotedbl", "numbersign", "dollar", "percent", "ampersand", "apostrophe",
     "parenleft", "parenright", "asterisk", "plus", "comma", "minus", "period", "slash", "colon",
     "semicolon", "less", "equal", "greater", "question", "at", "bracketleft", "backslash", "bracketright",
     "asciicircum", "underscore", "grave", "braceleft", "bar", "braceright", "asciitilde")))


def runtime_directory():
    base = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
    directory = base / "odin-controls"
    directory.mkdir(mode=0o700, exist_ok=True)
    if directory.is_symlink() or directory.stat().st_uid != os.getuid():
        raise RuntimeError("Unsafe control runtime directory")
    directory.chmod(0o700)
    return directory


def request(command, **values):
    payload = json.dumps(dict(command=command, **values)).encode() + b"\n"
    if len(payload) > 32768:
        raise ValueError("Request too large")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(2)
        client.connect(str(runtime_directory() / "control.sock"))
        client.sendall(payload)
        response = bytearray()
        while b"\n" not in response:
            chunk = client.recv(4096)
            if not chunk:
                raise RuntimeError("Control connection closed")
            response.extend(chunk)
            if len(response) > 65536:
                raise RuntimeError("Control response too large")
        return json.loads(response.split(b"\n", 1)[0])


def normalize_phrase(text):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", text.lower()).split())


def active_target():
    """Private focus identity; callers must not print window titles or IDs."""
    result = subprocess.run(["hyprctl", "-j", "activewindow"], capture_output=True,
                            text=True, check=True, timeout=3)
    window = json.loads(result.stdout)
    address = window.get("address")
    if not isinstance(address, str) or not re.fullmatch(r"0x[0-9a-fA-F]+", address):
        raise RuntimeError("No focused application")
    return address


def dispatch(name, argument):
    """This Portal uses Lua Hyprland; quote data as JSON/Lua string literals."""
    if name not in {"workspace", "movefocus", "dpms", "focuswindow", "fullscreen"}:
        raise ValueError("Unsupported compositor action")
    fields = {"workspace": "workspace", "movefocus": "direction", "focuswindow": "window"}
    if name in fields:
        expression = "hl.dsp.focus({ " + fields[name] + " = " + json.dumps(str(argument)) + " })"
    elif name == "fullscreen":
        expression = "hl.dsp.window.fullscreen({ mode = " + json.dumps(str(argument)) + " })"
    elif name == "dpms":
        if argument not in {"enable", "disable"}:
            raise ValueError("Unsupported display action")
        expression = "hl.dsp.dpms({ action = " + json.dumps(argument) + " })"
    else:
        raise ValueError("Unsupported compositor action")
    code = "hl.dispatch(" + expression + ")"
    subprocess.run(["hyprctl", "eval", code], check=True, timeout=5,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


PHRASES = {
    "open terminal": "terminal", "open browser": "browser", "open files": "files",
    "open file manager": "files", "show keyboard": "keyboard-show", "hide keyboard": "keyboard-hide",
    "show stock keyboard": "keyboard-stock",
    "dictation mode": "voice-dictation", "command mode": "voice-commands", "voice mode": "voice-mode",
    "open menu": "menu", "open launcher": "menu",
    "next workspace": "workspace-next", "previous workspace": "workspace-previous",
    "focus left": "focus-left", "focus right": "focus-right", "focus up": "focus-up", "focus down": "focus-down",
    "scroll up": "scroll-up", "scroll down": "scroll-down", "left click": "click",
    "right click": "right-click", "press enter": "enter", "press escape": "escape",
    "press tab": "tab", "press backspace": "backspace", "copy selection": "copy",
    "paste clipboard": "paste", "select all": "select-all", "undo": "undo",
    "show controls": "panel", "desktop controls": "desktop-on", "game controls": "desktop-off",
}


def recognize(text):
    """Commands require complete matches; unknown speech never executes."""
    if not isinstance(text, str) or len(text) > MAX_TEXT:
        return None
    phrase = normalize_phrase(text)
    for prefix in ("odin ", "portal "):
        if phrase.startswith(prefix):
            phrase = phrase[len(prefix):]
            break
    if phrase in PHRASES:
        return PHRASES[phrase]
    if phrase.startswith("press "):
        tokens = phrase[6:].split()
        modifiers = []
        names = {"control": "Control_L", "ctrl": "Control_L", "shift": "Shift_L", "alt": "Alt_L", "super": "Super_L"}
        while tokens and tokens[0] in names:
            modifier = names[tokens.pop(0)]
            if modifier not in modifiers:
                modifiers.append(modifier)
        keyphrase = " ".join(tokens)
        keys = {"enter": "Return", "return": "Return", "escape": "Escape", "esc": "Escape", "space": "space",
                "page up": "Page_Up", "page down": "Page_Down", **{key.lower(): key for key in KEYS}}
        numbers = dict(zip(("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"), "0123456789"))
        key = keys.get(keyphrase, numbers.get(keyphrase))
        if key is None and len(keyphrase) == 1 and keyphrase.isascii() and keyphrase.isalnum():
            key = keyphrase
        if key is None and len(tokens) == 2 and tokens[0] == "f":
            number = numbers.get(tokens[1], {"ten": "10", "eleven": "11", "twelve": "12"}.get(tokens[1], tokens[1]))
            if number and number.isdigit() and 1 <= int(number) <= 12:
                key = "F" + str(int(number))
        if key:
            return "key|" + key + "|" + "+".join(modifiers)
    return None


def decode_chord(action):
    if not isinstance(action, str) or not action.startswith("key|"):
        return None
    parts = action.split("|")
    if len(parts) != 3:
        raise ValueError("Invalid voice key command")
    key = parts[1]
    modifiers = parts[2].split("+") if parts[2] else []
    if key not in KEYS | {"space"} and not (len(key) == 1 and key.isascii() and key.isalnum()):
        raise ValueError("Unsupported voice key")
    if any(mod not in MODIFIERS for mod in modifiers):
        raise ValueError("Unsupported voice modifier")
    return {"key": key, "modifiers": modifiers}


def friendly_action(action):
    chord = decode_chord(action)
    if chord:
        names = {"Control_L": "Ctrl", "Shift_L": "Shift", "Alt_L": "Alt", "Super_L": "Super"}
        return "Press " + " + ".join([names[m] for m in chord["modifiers"]] + [chord["key"]])
    return next((phrase.capitalize() for phrase, value in PHRASES.items() if value == action), "Command")


def type_input(text=None, key=None, modifiers=None):
    modifiers = modifiers or []
    if any(mod not in MODIFIERS for mod in modifiers):
        raise ValueError("Unsupported modifier")
    command = ["wtype"]
    for mod in modifiers:
        command += ["-M", MODIFIER_FLAGS[mod]]
    if key is not None:
        if key not in KEYS | {"space"} and not (len(key) == 1 and key.isascii() and key.isprintable()):
            raise ValueError("Unsupported key")
        command += ["-k", KEYSYM_NAMES.get(key, key)]
    elif not modifiers and isinstance(text, str) and len(text) <= MAX_TEXT and "\x00" not in text:
        command += ["--", text]
    else:
        raise ValueError("Unsupported text")
    for mod in reversed(modifiers):
        command += ["-m", MODIFIER_FLAGS[mod]]
    subprocess.run(command, check=True, timeout=10, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
