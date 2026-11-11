#!/usr/bin/env python3
"""Show a mode using the shell's live theme and shared UI primitives."""
import subprocess
import sys
from modes import LABELS
if len(sys.argv) == 2 and sys.argv[1] == 'pointer': sys.argv[1] = 'os'
if len(sys.argv) != 2 or sys.argv[1] not in LABELS:
    raise SystemExit('Usage: odin-mode-toast game|os')
subprocess.run(['omarchy-shell', 'odin-native', 'modeToast', sys.argv[1]], check=True, timeout=4,
               stdout=subprocess.DEVNULL)
