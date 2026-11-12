# C027: Document that OS mode hides the controller from other evdev readers

Target: [perminder-klair/omarchy-controller-control](https://github.com/perminder-klair/omarchy-controller-control).
Status: `submitted` on 2026-11-06 as
[Controller Control PR #15](https://github.com/perminder-klair/omarchy-controller-control/pull/15),
open, not a draft and mergeable at readback.

## Problem

In OS mode Controller Control holds an exclusive `EVIOCGRAB` on the pad, so any
other program that reads the pad through evdev stops receiving its events.
Omakade's `omakade-guide-button.service` watches `BTN_MODE` (316) on the
Portal's `AYN Odin2 Gamepad` (`/dev/input/event3`). The Home button therefore
did nothing for Omakade in OS mode and worked in Game mode (passthrough). Tyler
(btsouth), the Omakade maintainer, proposed the grab as the cause, and the Portal
logs confirmed it.

## Evidence

Three presses on the Portal on 2026-11-06, with the guide service enabled and
running:

1. OS mode: no guide-button log entry. A mapper binding
   `{"combo": "MODE", "keys": "SUPER+CTRL+G"}` ran Omakade's Game Mode shortcut
   and Omakade opened.
2. Game mode: the service logged `Guide pressed on event3` and Omakade closed.
3. OS mode: the binding opened Omakade again.

A first run was inconclusive because the service was disabled. One earlier
`result=fallback` entry with nothing opened is unexplained.

Ruled out: Linux has no `BTN_HOME`, so the Home button is `BTN_MODE`. The
`HOME` and `GUIDE` aliases in `engine/buttons.py` map to `MODE` and come from
upstream commit `1e9193b`, not from the alias PR in
[C018](018-controller-key-aliases.md).

## Change

Documentation only: one paragraph in `README.md`, after the note that a
transient capture pause can keep an existing OS grab. It says that other evdev
readers lose the pad in OS mode and get it back in Game mode, and it gives the
workaround: bind `MODE` to the other program's keyboard shortcut. Head `3eabf88`
on branch `docs/os-mode-hides-pad` of the fork
[TechLuddite/omarchy-gamepad-mapping](https://github.com/TechLuddite/omarchy-gamepad-mapping),
based on upstream master `8e22bcb`.

Omakade and Controller Control both have a feature named "Game Mode". The PR
names the Omakade one explicitly.

## Upstream check, 2026-11-12

Confirmed: PR #15 remains open with no submitted reviews. Its head `3eabf88`
and upstream `master` `8e22bcb` are unchanged. GitHub reports a clean merge.
The fork now defaults to the synced `master`, as approved by the maintainer.
Its older `main` was preserved. This does not change the PR's base. Await
upstream review.

## Open

- Upstream review of PR #15.
