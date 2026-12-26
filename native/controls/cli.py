#!/usr/bin/env python3
"""Small control client. Status contains no endpoint, window title or speech."""
import argparse
import json
from odin_controls import PHRASES, request

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("action", choices=sorted(set(PHRASES.values()) | {"status", "desktop-toggle", "keyboard-toggle", "voice-toggle", "dictation-toggle", "gamepad-mode-toggle"}))
args = parser.parse_args()
try:
    response = request("status") if args.action == "status" else request("action", action=args.action)
except (OSError, ValueError, RuntimeError):
    raise SystemExit("Control service unavailable")
if args.action == "status":
    print(json.dumps(response))
elif not response.get("ok"):
    raise SystemExit("Control action failed")
