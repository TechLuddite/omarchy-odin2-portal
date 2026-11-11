# Controls: physical acceptance checklist

This checklist covers the physical checks for the Portal's current controls.
As of 2026-11-06 the native Controller Control test build owns the gamepad,
Game and OS modes switch with the rear paddles, and Simon Schubert's stock
on-screen keyboard (moarchy-keyboard) is the only keyboard. Core controller
tests, the paddle mode chord, direct dictation, left-edge keyboard dismissal
and Orb right-click above the dock band are accepted. Sustained use, right-paddle
dictation in a full check, authentication dialogs, headset, cold boot and sleep
remain open.

## Current controls

| Control | Behavior |
|---|---|
| Gamepad owner | Native Controller Control test build, Portal profile. The mapping count changes with user edits (16 at the 2026-10-23 readback) |
| Game/OS mode | Hold the left rear paddle and tap the right. Game passes input to games. OS applies saved mappings plus stick pointer and scroll |
| Dictation | Right-paddle release toggles dictation in OS mode. Any left-paddle participation cancels it |
| On-screen keyboard | Stock moarchy-keyboard. The installer binds Super+I to `odin-stock-keyboard toggle`. A later user binding in `hyprland.lua` can override it, as on the test device, where Super+I opens the Infomarchy dashboard (read 2026-11-06). Left-to-right swipe from the keyboard's upper-left corner dismisses it, provided by the touch plugin |

Removed features have no checks here: the split keyboard (removed 2026-11-06),
OpenCode/Pi controls (removed 2026-11-06), mobile shell and Touch/Desktop
profile switching (retired 2026-10-19) and the A+R1 mode chord (removed
2026-10-14).

## Test conditions

- Perform voice checks while present, with recording feedback visible. Do not
  collect ambient recordings or ordinary keystroke logs.
- Use disposable text and windows before testing real documents.
- Keep a USB keyboard and mouse available as fallback.
- Report each check as: action, expected behavior, observed behavior, mode,
  physical label and approximate delay. Keep photos, audio and transcripts out of
  the repository.

## Controller and modes

- [x] Controller test build core tests T1 to T6: editor, pointer/drag/scroll,
  existing buttons, mode ownership with paddles, capture guard, profiles.
  Passed on the device on 2026-10-18. Later installed builds (`5773c59` on
  2026-10-18, upstream `8e22bcb` on 2026-10-20) have no separate physical pass
  recorded.
- [x] Profile delete with confirm and cancel. Confirmed on the device 2026-10-18.
- [x] Controller input reaches games after the udev classification fix.
  Confirmed on the device in a Steam game on 2026-10-18. [Classification](gamepad-classification.md)
- [ ] T7: in Game mode play a familiar game briefly with no desktop pointer or
  actions. Exit, return to OS and check pointer, A/B and the paddle chord.
- [ ] Hold a mapped button while switching mode, then release it. Confirm no
  stuck key or held click in either mode.
- [ ] OS-mode Select toggles the Infomarchy dashboard (binding added 2026-10-22).
- [ ] Sustain 20 to 30 minutes of mixed controller and touch use. Check latency,
  dropped or repeated input, modifier state, battery and comfort.

## Rear paddles

- [x] Hold left, tap right to change controller mode, with a short mode popup.
  Confirmed on the device on 2026-10-14 for the earlier three-mode cycle. The
  current two-mode toggle was part of T4, green on 2026-10-18.
- [ ] Right-paddle release in OS mode starts dictation, a second release stops
  it. Any left-paddle participation suppresses the action. Installed 2026-10-20.
  On mainline 7.4-rc1, right-paddle dictation worked during the mode gesture
  check (2026-11-07). The full check is still open.

## On-screen keyboard

- [x] Left-to-right swipe from the keyboard's upper-left corner dismisses it.
  Confirmed on the device on 2026-11-06, after the dismiss surface was shrunk
  to the edge handle.
- [x] With the keyboard shown, right-click between the top bar and the dock
  band opens Orb. Confirmed on the device on 2026-11-06. Right-click over the dock
  band still opens the background switcher, tracked as
  [C028](upstream-prs/028-orb-dock-right-click.md).
- [x] Super+I binding confirmed 2026-11-06: the live binding is a user
  Infomarchy override, set last in `hyprland.lua`. The keyboard
  opens from its handle and the Keyboard launcher.
- [ ] The Keyboard launcher opens the keyboard.
- [ ] Type disposable text in a native app. Test Shift, punctuation, arrows
  and copy/paste. Check app resizing and stale drawing while it shows and hides.

## Authentication dialogs

On 2026-10-13 a root password prompt appeared where tapping could not open the
on-screen keyboard. A USB keyboard and mouse were required. The
initiating operation, dialog type and cause are unconfirmed.

- [ ] In an attended session, identify the operation and prompt without
  collecting credentials.
- [ ] Verify the keyboard opens by touch and by its handle while the prompt is
  open. Check placement, password-field focus, typing, submit, cancel and dismissal.
  The operator enters any real password privately with capture disabled.
- [ ] Confirm ordinary app input and gamepad passthrough recover afterward.
  Keep physical input fallback until this passes.

## Voice and dictation

- [x] Direct Toggle dictation in OS mode: focus text, press the mapped Toggle
  action, speak, press again. Confirmed on the device on 2026-10-15.
  [Direct dictation](direct-dictation.md)
- [x] Onboard microphone normal use. Accepted on the device 2026-10-16.
- [ ] Cancel dictation with the × button during processing on the device.
- [ ] Compare onboard microphone in a quiet room and normal handheld use over
  several minutes. The intermittent noise/cutoff cause is unconfirmed.
- [ ] Insert a 3.5 mm headset with a microphone. Check jack detection, headset
  source selection, recognizable speech, headphone playback and source return
  after unplug.
- [ ] Listen to a fixture and normal app audio on both speakers. Check volume,
  clipping, noise and pops. Software playback success is not an audible test.
  Browser audio was heard on the speakers on mainline 7.4-rc1 (2026-11-07),
  which does not cover the per-speaker checks.

## Longer checks

- [ ] After a cold boot, check display, touch, Wi-Fi, Bluetooth, microphone and
  controls service startup. Preserve the V3 boot and recovery procedure.
  Shutdown and cold power-on were accepted on mainline 7.4-rc1 (2026-11-07),
  without this full list being recorded.
- [ ] Real sleep and resume, then repeat pointer, A/B and the paddle chord.
  s2idle was accepted on mainline 7.4-rc1 with controls returning (2026-11-07).
  The specific control checks after resume are not recorded.
- [ ] Full-screen OBS capture during a game. The black feed remains open.
