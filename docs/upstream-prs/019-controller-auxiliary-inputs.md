# C019: Make auxiliary media-key input selection an explicit option

Target: [perminder-klair/omarchy-controller-control](https://github.com/perminder-klair/omarchy-controller-control).
Status: `needs_generalization`. Priority: 2. Reviewed October 15, 2026. No draft
and not submitted.

## Problem

Upstream's scanner normally includes gamepads and letter-key keyboards, so a
named handheld media/GPIO node can be excluded before its explicit name filter
is applied. The `find_pads()` change in
[TechLuddite/omarchy-gamepad-mapping](https://github.com/TechLuddite/omarchy-gamepad-mapping)
(`engine/devices.py`) scans all devices for explicit patterns and accepts nodes
with key capabilities. Its regressions check default gamepad filtering and a
named media-only node.

This is independent of [dedicated Back identity](002-controller-back.md): adding
a token does not make an auxiliary input node selectable. Keep the two patches
separate. No hardware policy or GPIO number belongs in the mapper change.

## Proposed change

The local implementation is broader than a good generic API. It uses the
existing `allow_keyboard` argument to admit any matching key-capable node,
including a mouse or touch device if a broad pattern matches one. Preserve the
existing meaning of keyboard selection and default scanning. Choose an explicit
auxiliary-device option or a narrower capability policy.

## Evidence

Upstream was `d5ac4cb41926fc93d2516a4f54bc5ec300d7838e`, with one open issue
(marketplace submission) and empty open and closed PR queues. The fork's 59-test
suite passes. No non-Portal physical acceptance or generic selection policy
exists yet.

## Before submission

Test wildcards, pointer and touch exclusion, keyboard-mode gamepads, hotplug and
rejection when the option is disabled.

## Credits

Parminder Klair/Controller Control (MIT) and Linux evdev/uinput contributors.
