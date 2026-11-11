# C033: SDL gamepad mapping for the AYN Odin 2 gamepad

Target: SDL gamepad database.
Status: Not yet submitted upstream. Found 2026-11-07 while testing mainline
7.4-rc1 candidate A.

## Problem

X and Y were swapped in Steam. The kernel side is correct: a 2026-11-07 capture
shows the top face button (labelled Y) sends `BTN_NORTH` 0x133 and the left one
(labelled X) sends `BTN_WEST` 0x134, as `Documentation/input/gamepad.rst`
requires. The swap was in Steam's stored SDL mapping in
`~/.local/share/Steam/config/config.vdf`, GUID
`03000000202000000130000001000000`, with `x:b2,y:b3`. SDL numbers buttons in code
order, so b2 is 0x133 (top, Y) and b3 is 0x134 (left, X).

SDL 3.4.18 and sdl2-compat 2.32.74 on the Portal carry no built-in mapping for
this pad.

## Local fix

On 2026-11-07 only that entry was changed to `x:b3,y:b2`. An in-game check is
pending.

## Upstream

- The [C031](031-kernel-ayn-odin2-gamepad.md) driver reports `BUS_HOST` with no
  vendor or product ID, so the SDL GUID changes and needs its own mapping.
  Settle the C031 IDs first, then propose a mapping (Y on top, Xbox layout, grips
  as paddle buttons) to SDL's gamepad database.
- Check SDL's Linux default mapping logic for `BTN_NORTH`/`BTN_WEST` before
  proposing, in case SDL already handles positional codes without an entry.

## Credits

SDL contributors, Valve Steam input, ROCKNIX device IDs.
