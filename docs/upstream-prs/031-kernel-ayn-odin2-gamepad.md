# C031: AYN Odin 2 gamepad driver with rear grips

Target: Linux input subsystem (`drivers/input/joystick/`).
Status: Draft. Not yet submitted upstream. Fork `TechLuddite/linux` branch
`upstream/ayn-odin2-gamepad-v3`, head `2fad681a989abb4e1d0d988fd3d2359e36f6ed04`,
base Linux v7.4-rc1, drafted 2026-11-07. Later revisions are on
`upstream/ayn-odin2-gamepad-v5` (`c1fc0ad9c`). Branches
`upstream/ayn-odin2-gamepad` and `-v2` are superseded. Author Perry Dale.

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

`checkpatch --strict` is clean apart from the missing Signed-off-by.
`dt_binding_check` passes. `dtbs_check` of the Portal test DT
(`portal/v7.4-rc1-clean`) has no findings on the `mcu` node. A W=1 arm64 build on
the Portal is clean.

## Hardware test, 2026-11-07

Confirmed on the device with a RAM-booted test kernel (candidate B): all 16
buttons, 6 axes and both grips work. The commit message still says the driver
has not been run on hardware and needs that sentence updated. See the
[mainline kernel record](../mainline-kernel.md).

## Port integration notes

- The userspace paddle bridge (`odin-rear-paddles` root service) also claims
  GPIO57/58. Stop it when booting a kernel with this driver.
- `native/60-odin2-gamepad-joystick.rules` matches the old fake IDs 2020:3001.
  Without a rule for the new device, udev classifies the pad as a mouse because
  of `BTN_BACK`.
- The desktop broker expects the separate "Odin Rear Paddles" device for mode
  gestures. It would need to read `BTN_GRIPL`/`BTN_GRIPR` from the pad.

## Open

- Back button code: `BTN_BACK` sits in the mouse range.
- Grips in this driver versus gpio-keys. The draft keeps them in this driver,
  and input review may ask for gpio-keys instead.
- Input IDs: `BUS_HOST`, no vendor or product.

## Credits

Teguh Sobirin wrote the RSInput driver this one is derived from. ROCKNIX carries
it and contributed the original Odin 2 paddle support in #3050.
