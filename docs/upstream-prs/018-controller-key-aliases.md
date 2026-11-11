# C018: Accept additional Hyprland/XKB key names in mapper actions

Target: [perminder-klair/omarchy-controller-control](https://github.com/perminder-klair/omarchy-controller-control).
Status: `merged`. PR #4 was merged at `2026-10-18T10:34:51Z`, with upstream
`master` at `22234a9`. The contribution catalog also records follow-up PR #12,
"Pin key alias ABI expectations and clarify compatibility", as merged.
Priority: 1. Reviewed October 17, 2026.

## Problem

The upstream parser at `d5ac4cb41926fc93d2516a4f54bc5ec300d7838e` rejected 12
spellings that the Portal fork's `engine/keys.py` already handled:
`BRACKETLEFT`, `BRACKETRIGHT`, `XF86AudioPause`, `XF86Calculator`, `XF86Eject`,
`XF86KbdBrightnessDown`, `XF86KbdBrightnessUp`, `XF86KbdLightOnOff`,
`XF86PowerOff`, `XF86TouchpadOff`, `XF86TouchpadOn` and `XF86TouchpadToggle`.
Upstream already supports other XF86 aliases and suggests copying names from
Hyprland configuration, so these additions fit the existing parser interface.

## Change

Branch `pr/018-key-aliases`, head `c8ad84e`, base `53a496a`. The
[patch export](patches/018-controller-key-aliases.patch) adds the twelve
aliases, four pure parser tests, and documentation of physical-key and layout
assumptions and of isolated testing. Existing names and invalid-name rejection
are preserved. The searchable catalog, touch editor, mode handling and Portal
device selection are separate changes ([C003](003-controller-touch-editor.md),
[C014](014-gamepad-mode-isolation.md), [C019](019-controller-auxiliary-inputs.md)).

## Validation

- The four parser tests and the 19 existing chord tests pass.
- A pristine-source negative control gives twenty-four expected alias errors,
  while the compatibility and invalid-name checks still pass.
- A host comparison imported the pristine upstream engine and the fork
  separately: all 12 names fail upstream and resolve to Linux input codes in the
  fork. It does not open uinput or execute any mapped action.
- The full fork suite passed 59 tests.

Parser acceptance is not evidence of physical delivery, keyboard-layout
semantics or every firmware's media behavior. Physical delivery and layout
acceptance remain open.

## Credits

Parminder Klair/Controller Control (MIT), Linux input, XKB and Hyprland
contributors. Fork: [TechLuddite/omarchy-gamepad-mapping](https://github.com/TechLuddite/omarchy-gamepad-mapping).
