# C031: AYN Odin 2 gamepad driver with rear grips

Target: Linux input subsystem (`drivers/input/joystick/`).
Status: Draft. Not yet submitted upstream and not ready to send. The latest
candidate is fork `TechLuddite/linux` branch `upstream/ayn-odin2-gamepad-v5`,
head `c1fc0ad9c`, two patches on Linux v7.4-rc1, drafted 2026-11-07.
`upstream/ayn-odin2-gamepad-v3` (`2fad681a989abb4e1d0d988fd3d2359e36f6ed04`)
is the last revision with positional face-button codes. Branches
`upstream/ayn-odin2-gamepad` and `-v2` are superseded. The face-button code
question is open with the maintainer. See the readiness audit below. Author
Perry Dale.

## Problem

The Portal's buttons, sticks and triggers come from an MCU on uart15, read by
the out-of-tree RSInput driver by Teguh Sobirin, carried by ROCKNIX. The rear
paddles are SoC GPIO57/58, active low, outside the MCU. ROCKNIX (#3050, original
Odin 2) and the SteamOS ARM port expose them as a separate gpio-keys device, and
this port uses a userspace bridge ([C022](022-portal-rear-paddles.md)).

## Draft

New `drivers/input/joystick/ayn-odin2-gamepad.c`, binding
`ayntec,odin2-gamepad`, and a MAINTAINERS entry for Perry Dale. One input device
reports the MCU controls and the grips as `BTN_GRIPL`/`BTN_GRIPR`
(`Documentation/input/gamepad.rst`). The commit message lists the changes from
RSInput: frame buffering and resync, a payload length check, no module
parameters or fake USB IDs, and no force feedback (rumble is deferred).

v4 reports the face buttons by Xbox label, which fixes the X/Y swap in SDL and
Steam. v5 moves the grip debounce to `system_dfl_wq`.

## Checks

`checkpatch --strict` on v5 reports the missing Signed-off-by and one changelog
line over 75 characters in patch 2. v3 has only the Signed-off-by error.
`dt_binding_check` passes. `dtbs_check` of the Portal test DT
(`portal/v7.4-rc1-clean`) has no findings on the `mcu` node. A W=1 arm64 build on
the Portal is clean.

## Hardware test, 2026-11-07

Confirmed on the device with a RAM-booted test kernel (candidate B): all 16
buttons, 6 axes and both grips work. The commit message still says the driver
has not been run on hardware and needs that sentence updated. See the
[mainline kernel record](../mainline-kernel.md).

## Readiness audit, 2026-11-12

The lore and patchwork pages refused automated
access, so the overlap search used web search and mirrors.

- Confirmed: v3 to v5 changes are the label-based face buttons with their
  comment block and two changelog paragraphs (v4), and `system_wq` to
  `system_dfl_wq` (v5). The binding commit is the same in v3, v4 and v5.
- Confirmed by reading v5: no memory-safety or locking defect was found.
  Frame length is bounded, reports from the UART and the grips are serialised,
  and devm teardown order is correct.
- Likely review requests: `open` and `close` callbacks so the MCU does not
  stream without a reader, PM ops, asynchronous probe for the roughly 300 ms of
  sleeps, `serdev_device_write` with a timeout, and `reset-gpios` in place of
  `enable-gpios` in the binding.
- Confirmed: the copyright line and the "Based on the RSInput driver" text are
  correct credit for a derived GPL-2.0 work. Posting does not need the original
  author's consent. His choice of credit form is a courtesy question for the
  outreach email.
- Confirmed: the two patches merge cleanly onto next-20261105.
  `get_maintainer.pl` output matches the planned recipients.
- Likely: no overlapping gamepad driver has been posted. The mainline AYN
  device tree series says the UART gamepad was left for later. A hand check of
  lore is outstanding.
- Grip placement: the audit suggested moving the grips into a separate third
  patch so input review can drop it without a respin. This is not decided.

## Port integration notes

- The userspace paddle bridge (`odin-rear-paddles` root service) also claims
  GPIO57/58. Stop it when booting a kernel with this driver.
- `native/60-odin2-gamepad-joystick.rules` matches the old fake IDs 2020:3001.
  Without a rule for the new device, udev classifies the pad as a mouse because
  of `BTN_BACK`.
- The desktop broker expects the separate "Odin Rear Paddles" device for mode
  gestures. It would need to read `BTN_GRIPL`/`BTN_GRIPR` from the pad.

## Lore check, 2026-11-12

Read by hand through the maintainer's browser on lore.kernel.org.

- Confirmed: no posting since 2026-08-01 mentions rsinput or an Odin 2 gamepad
  driver.
- Aaron Kling is the active submitter for the AYN device trees and posted an
  aw88166 codec series on 2026-09-25. Consider adding Aaron Kling to the gamepad
  outreach.

## Open

- Face-button codes, open with the maintainer since 2026-11-12. v5 reports
  the top button as `BTN_Y` (0x134, `BTN_WEST`) and the left as `BTN_X` (0x133,
  `BTN_NORTH`), by label. `Documentation/input/gamepad.rst` says codes follow
  the physical position regardless of labels, which v3 did. The audit
  recommended returning to positional codes and fixing X/Y through
  [C033](033-sdl-ayn-odin2-mapping.md). The maintainer did not accept that
  recommendation on 2026-11-12, and no driver change was made.
- The patch 2 changelog still says the driver has not been run on hardware.
  The v4 code ran on the device on 2026-11-07. v5 differs from it by the two
  workqueue lines and has not been booted.
- `MODULE_AUTHOR` names Teguh Sobirin, which the original `rsinput.c` does
  not. Keep it only if he agrees. `Co-developed-by` would need his own
  Signed-off-by.
- The overlong changelog line in patch 2.
- Back button code: `BTN_BACK` sits in the mouse range.
- Grips in this driver versus gpio-keys. The draft keeps them in this driver,
  and input review may ask for gpio-keys instead.
- Input IDs: `BUS_HOST`, no vendor or product.

## Credits

Teguh Sobirin wrote the RSInput driver this one is derived from. ROCKNIX carries
it and contributed the original Odin 2 paddle support in #3050.

## Refresh, 2026-11-15

- Confirmed: both commits of `upstream/ayn-odin2-gamepad-v5` cherry-pick
  cleanly onto v7.4-rc3, `next-20261113`, the input tree `next`
  `ab13b5fc808e` and the qcom tree `for-next` `6a876df46867`.
- Confirmed: the branch holds the binding and the driver only. It has no
  device tree nodes.
- Confirmed: no tree checked and no lore posting since 2026-08-01 has an AYN,
  Odin 2 or rsinput gamepad driver or binding.
- Confirmed: Aaron Kling's aw88166 series of 2026-09-25 has no v2 and no
  applied notice.

## Lore check, 2026-12-25

Checked on `lore.kernel.org/all/` via browser:

- Confirmed: Aaron Kling posted `[PATCH] arm64: dts: qcom: qcs8550-ayntec-common: Enable macro keys` on `2026-12-24 08:07 UTC` (Message-ID `20261224-qcs8550-ayn-macro-keys-v1-1-675775c75940@gmail.com`). It adds `key-m1` (`gpio57`, `KEY_F22`) and `key-m2` (`gpio58`, `KEY_F23`) under `gpio-keys` in `qcs8550-ayntec-common.dtsi` (kept on Odin 2 and Portal, deleted on Mini and Thor).
- Confirmed: this settles the grip-placement open question in favor of upstream `gpio-keys` rather than folding rear grips into the UART gamepad driver.
- Confirmed: still no posting for an AYN Odin 2 UART gamepad driver or `rsinput` replacement.
