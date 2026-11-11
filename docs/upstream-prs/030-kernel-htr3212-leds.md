# C030: HTR3212 joystick ring LEDs in the mainline IS31FL32xx driver

Target: Linux LED subsystem (`drivers/leds/leds-is31fl32xx.c`).
Status: Draft. Not yet submitted upstream. Fork `TechLuddite/linux` branch
`upstream/htr3212-v2`, head `4ed8c8bd07222fc85210b8d4631c098343304fbe`, base
Linux v7.4-rc1 `6628e7d4c6b2`, drafted 2026-11-07. Patch 7 is on
`upstream/htr3212-v3`. Author Perry Dale.

## Problem

The Portal's two HTR3212 joystick ring LED controllers need the out-of-tree
`leds-htr3212.c` driver by Teguh Sobirin, carried by ROCKNIX. Its registers are
the IS31FL3236A layout with 12 channels at PWM base 0x0d and LED control base
0x32, so mainline `leds-is31fl32xx` covers it with one chip definition.

## Series

1. leds: is31fl32xx: apply 22 kHz PWM setting after register reset. This is an
   existing mainline bug found by reading: the frequency write happens before
   the reset register write that clears it.
2. dt-bindings: leds: is31fl32xx: convert to DT schema. This overlaps earlier
   unmerged conversions by Pawel Zalewski (2025) and Jun Yan (2026-04).
3. dt-bindings: vendor-prefixes: Add Heroic Electronic Technology.
4. dt-bindings: leds: is31fl32xx: add Heroic HTR3212 (plus optional
   `shutdown-gpios` and `vdd-supply`).
5. leds: is31fl32xx: support optional supply and shutdown GPIO.
6. leds: is31fl32xx: add support for Heroic HTR3212.
7. leds: is31fl32xx: turn LEDs off across system suspend (`b720225ea`). It sets
   `LED_CORE_SUSPENDRESUME`, as the carried HTR3212 driver did.

## Checks

`checkpatch --strict` is clean apart from the missing Signed-off-by.
`dt_binding_check` (dtschema 2026.9) passes. `dtbs_check` of the Portal DT has
no findings on the HTR3212 nodes. A W=1 arm64 build on the Portal is clean.

## Hardware tests, 2026-11-07

Confirmed on the device with a RAM-booted test kernel (candidate B): all 24
channels and the RGB groups register, per-side colour is correct, and brightness
15 looks like the carried driver's 30, consistent with the doubled current.

Without patch 7 the rings stayed lit during s2idle. With patch 7 (image
`4dd70a33…f22c`) the rings were dark while asleep for 49 s and came back at wake
with their previous colour and brightness, confirmed on the device. See the
[mainline kernel record](../mainline-kernel.md).

## Open

- LED current: the carried driver writes 0x03 (enable plus Imax/2), the draft
  writes 0x01 (full Imax).
- Rebase on the LED tree: next-20261105 changes the probe to
  `i2c_get_match_data` and fills `driver_data` in the I2C id table.
- Datasheet: only the V1.4 summary is public. It confirms the features but has
  no register map.

## Credits

Teguh Sobirin wrote the out-of-tree HTR3212 driver that established the register
layout. ROCKNIX carries it. Pawel Zalewski and Jun Yan wrote the earlier DT
schema conversions.
