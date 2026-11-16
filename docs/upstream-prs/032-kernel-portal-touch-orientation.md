# C032: Mainline Portal DT pre-rotates touch against the panel's native orientation

Target: Linux Qualcomm device trees (`qcs8550-ayntec-odin2portal.dts`).
Status: Draft. Not yet submitted upstream. Found 2026-11-07 on the first mainline
boot (Linux v7.4-rc1, candidate A). Test change `a5df4e76a` on fork branch
`portal/v7.4-rc1-clean`. Postable patch on fork `TechLuddite/linux` branch
`upstream/portal-touch-orientation-v2`, head
`0bb1ac263643977f59afbf264cf5984362cd7524`, one commit on Linux v7.4-rc1
`6628e7d4c6b2`, prepared 2026-11-12. Author Perry Dale.

## Problem

`qcs8550-ayntec-odin2portal.dts` describes the panel in its native 1080x1920
portrait mode with `rotation = <270>`, but adds `touchscreen-swapped-x-y` and
`touchscreen-inverted-y` to the FT5426 node. Touch therefore arrives already
rotated while the display does not, so userspace that rotates display and touch
together places touches wrongly.

## Evidence

- Observed on the device on 2026-11-07: with the standard Hyprland setting
  (`touchdevice` output DSI-1, transform 1), touches landed rotated on 7.4 (the maintainer's description on 2026-11-12, earlier recorded as mirrored) and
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

## Readiness audit, 2026-11-12

This audit is agent-written and has not received human review.

- Confirmed: `a5df4e76a` is a test commit with a "test:" subject and a
  Co-Authored-By trailer. Its two-line deletion is correct and applies to
  next-20261105.
- Confirmed through the GitHub mirror of mainline: both properties came in
  with `0398b1a6d1fa` "arm64: dts: qcom: Add AYN Odin 2 Portal", authored by
  Teguh Sobirin with Aaron Kling as co-developer. The file first appears in
  v7.4-rc1, so no released kernel carries the pre-rotation.
- Confirmed: the new branch carries the same deletion under the subject
  "arm64: dts: qcom: qcs8550-ayntec-odin2portal: Drop touchscreen
  pre-rotation", with `Fixes: 0398b1a6d1fa`, the tool disclosure paragraph and
  Cc lines for Teguh Sobirin and Aaron Kling. `checkpatch --strict` reports
  only the missing Signed-off-by, which the maintainer adds, and an unknown
  commit id warning caused by the shallow clone.
- Closed: "Confirm transform 0 on unpatched 7.4". The
  [mainline kernel record](../mainline-kernel.md) already has transform 0
  correct on the device for candidate A.

Plan, accepted by the maintainer on 2026-11-12: send this patch on its own as
a v7.4-rc fix, separately from the later Portal device tree series. Thor has
the same pattern and is left out because it is untested.

## Lore check, 2026-11-12

Read by hand through the maintainer's browser on lore.kernel.org. Agent-read, not human reviewed.

- Confirmed: no posting since 2026-08-01 changes the Portal touchscreen node.
  The Portal device tree arrived through the v9 AYN QCS8550 series and the
  Qualcomm arm64 pull for 7.4 (2026-10-12).

## Open

- The maintainer noted on 2026-11-12 that the first boot on the original
  kernel rendered the display upside down, and that the local setup may contain
  an orientation fix made outside this touch issue. Read back that day on the
  patched 7.4 kernel: monitor DSI-1 transform 1, panel `rotation` 270 and no
  touch orientation properties in the live device tree. Which local setting
  corrected the upside-down display is not identified.

- Which userspace the pre-rotation was written for. Teguh Sobirin, the author of
  the AYN device trees, would know.

## Credits

Teguh Sobirin and Aaron Kling (mainline AYN device trees), Linux input
touchscreen helpers,
Hyprland touch calibration.

## Refresh, 2026-11-15

Agent-written, not human reviewed.

- Confirmed: `0bb1ac263` cherry-picks cleanly onto v7.4-rc3, `next-20261113`
  and the qcom tree `for-next` `6a876df46867`. The `qcs8550-ayntec-*` files
  are byte-identical to v7.4-rc1 in all three, and the two touchscreen
  properties are still present there.
- Confirmed: Krzysztof Kozlowski posted "arm64: dts: qcom: qcs8550-ayntec:
  Use hyphens for nodenames" on 2026-11-13. It renames two nodes in
  `qcs8550-ayntec-common.dtsi`, has a Reviewed-by from Abel Vesa and is not
  applied. It does not touch the Portal file, so it does not conflict.
- Confirmed: checkpatch `--strict` reports only the missing Signed-off-by
  and an unknown commit id for the Fixes tag, which the shallow clone causes.
- Confirmed: the Portal still runs `7.4.0-rc1-ll-portal-clean+` and its live
  device tree has no touchscreen swap or invert property.
