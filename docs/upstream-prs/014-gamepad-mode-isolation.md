# C014: Gate desktop gamepad actions while games own controller input

Target: [perminder-klair/omarchy-controller-control](https://github.com/perminder-klair/omarchy-controller-control).
Status: `merged`. Submitted October 18, 2026 as PRs #9 to #11, stacked on #8
([C003](003-controller-touch-editor.md)). The contribution catalog records all
three as merged. Priority: 2.

| Part | PR | Scope |
|---|---|---|
| 014A | #9 | Opt-in Game/OS controller modes |
| 014B | #10 | Optional pointer and scrolling in OS mode |
| 014C | #11 | Named OS profiles with confirmed deletion |

## Problem

On the Portal, a separate control broker advertised game passthrough while the
mapper independently executed OS bindings. A pad exposing `BTN_BACK` also
appeared as a libinput mouse, which allowed application navigation outside both
mapping systems. A mapper master switch alone did not coordinate the input
owners or show which OS mappings were active.

## Change

The stack keeps legacy behavior until explicit opt-in, shows the mode switch at
the top, and keeps physical ownership and desktop output in one mapper daemon.

- Game releases grabs and suppresses desktop actions.
- OS waits for neutral and exclusive ownership, then combines saved mappings
  with optional pointer output: left-stick pointer movement, right-stick
  scrolling and A/B mouse buttons.
- Profiles hold OS bindings and pointer settings. Game stays passthrough.
  Existing assignments migrate to a Current profile on first explicit profile
  use. Deletion takes two clicks, protects the last profile and replaces the
  active profile atomically.

Touch/Desktop is an independent shell presentation choice, not a third input
mode. Portal paddle GPIOs, hard-coded Portal names and paths, raw-pointer device
policy and the default paddle mode cycle stay in the device port.

## Portal integration

On the Portal, a broker reads the pad exclusively in OS mode and sends bounded
raw events over a same-user Unix socket to an adapter around Parminder Klair's
installed engine. The engine stays responsible for aliases, decoding,
chords/hold/repeat and saved actions. It reports enabled/paused state and claimed
button tokens back to the broker, so saved assignments override mouse-button
defaults. Disabling the mapper or capturing a combo also pauses pointer output.
Mode boundaries and disconnects release held mouse buttons, and reconnect waits
for previously held controls to return to neutral.

## Validation

Pure/mocked and isolated Qt fixtures validate the generic source. Earlier Portal
evidence includes 58 ARM mapper regressions, 70 native controls regressions and
a real broker, dry-run mapper and synthetic-pad test of both mode transitions,
action suppression, evdev availability and stale-lease failure. A Portal test
build combining these proposals with device integration passed its core tests on
the device.

Open: physical profile-deletion confirmation, sustained game input, printed
labels and hold timing, native Back suppression, sleep/disconnect, next boot and
non-Portal desktop behavior.

## Credits

Parminder Klair/Controller Control (MIT), Hyprland and evdev/uinput
contributors. The external ownership and conflict design of
TechLuddite/Luddite Gestures (MIT) was inspected, and no gesture source was
copied. Fork: [TechLuddite/omarchy-gamepad-mapping](https://github.com/TechLuddite/omarchy-gamepad-mapping).
See the [upstream review record](upstream-review.json).
