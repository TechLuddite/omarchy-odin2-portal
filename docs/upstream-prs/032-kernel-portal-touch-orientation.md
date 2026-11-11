# C032: Mainline Portal DT pre-rotates touch against the panel's native orientation

Target: Linux Qualcomm device trees (`qcs8550-ayntec-odin2portal.dts`).
Status: Draft. Not yet submitted upstream. Found 2026-11-07 on the first mainline
boot (Linux v7.4-rc1, candidate A). Test change `a5df4e76a` on fork branch
`portal/v7.4-rc1-clean`.

## Problem

`qcs8550-ayntec-odin2portal.dts` describes the panel in its native 1080x1920
portrait mode with `rotation = <270>`, but adds `touchscreen-swapped-x-y` and
`touchscreen-inverted-y` to the FT5426 node. Touch therefore arrives already
rotated while the display does not, so userspace that rotates display and touch
together places touches wrongly.

## Evidence

- Observed on the device on 2026-11-07: with the standard Hyprland setting
  (`touchdevice` output DSI-1, transform 1), touches landed mirrored on 7.4 and
  correctly on 7.2.
- Kernel order (`drivers/input/touchscreen.c`): invert, then swap. Native (u, v)
  becomes (1 - v, u) normalized, which equals Hyprland's transform 1 matrix
  (`InputManager.hpp`, v0.56.2). As predicted and observed, transform 5 sends a
  top-right tap to the bottom-left and transform 0 is correct.
- 7.2 (ROCKNIX DT, no touch transform) works with transform 1.
- Other mainline Qualcomm boards with rotated panels leave touch native:
  Fairphone 5, Trogdor quackingstick and wormdingler, Ayaneo Pocket DS, Ayaneo
  Pocket S2, Pixel 3a (sdm670) and Xiaomi elish. The AYN Thor DT has the same
  pattern (`touchscreen-swapped-x-y`, `touchscreen-inverted-x`).

## Proposed change

Remove the two properties from the Portal touchscreen node. Thor probably needs
the same review, which is unverified without hardware.

## Hardware test, 2026-11-07

Confirmed on the device on candidate B: with the two properties removed, touches
land correctly with the unchanged Hyprland config (transform 1).

## Open

- Confirm transform 0 on unpatched 7.4 on the device.
- Which userspace the pre-rotation was written for. Teguh Sobirin, the author of
  the AYN device trees, would know.

## Credits

Teguh Sobirin (mainline AYN device trees), Linux input touchscreen helpers,
Hyprland touch calibration.
