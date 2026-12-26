# C030: HTR3212 joystick ring LEDs in the mainline IS31FL32xx driver

Target: Linux LED subsystem (`drivers/leds/leds-is31fl32xx.c`).
Status: Draft. Not yet submitted upstream and not ready to send. The
candidate is fork `TechLuddite/linux` branch `upstream/htr3212-v4`, head
`4066a097f`, seven patches on the LED tree `for-leds-next` `4e88404a72e5`,
rebased 2026-11-15 and not compiled or run since. `upstream/htr3212-v3`
(`b720225ea`) is the tested series on Linux v7.4-rc1 `6628e7d4c6b2`, drafted
2026-11-07. `upstream/htr3212-v2` (`4ed8c8bd0`) is the same series without
patch 7, and `upstream/htr3212` is an older draft. An outside series overlaps
three of the seven patches. See the readiness audit below. Author Perry Dale.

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
   unmerged conversions by Pawel Zalewski (2025) and Jun Yan (2026-04 resend,
   then v2 to v8 through 2026-06).
3. dt-bindings: vendor-prefixes: Add Heroic Electronic Technology.
4. dt-bindings: leds: is31fl32xx: add Heroic HTR3212 (plus optional
   `shutdown-gpios` and `vdd-supply`).
5. leds: is31fl32xx: support optional supply and shutdown GPIO.
6. leds: is31fl32xx: add support for Heroic HTR3212.
7. leds: is31fl32xx: turn LEDs off across system suspend (`b720225ea`). It sets
   `LED_CORE_SUSPENDRESUME`, as the carried HTR3212 driver did.

## Checks

`checkpatch --strict` reports the missing Signed-off-by on every patch and, on
patch 2, the expected MAINTAINERS reminder for a moved file. Its SPDX check did
not run on 2026-11-12 because `python-ply` is not installed. `dt_binding_check` (dtschema 2026.9) passes. `dtbs_check` of the Portal DT has
no findings on the HTR3212 nodes. A W=1 arm64 build on the Portal is clean.

## Hardware tests, 2026-11-07

Confirmed on the device with a RAM-booted test kernel (candidate B): all 24
channels and the RGB groups register, per-side colour is correct, and brightness
15 looks like the carried driver's 30, consistent with the doubled current.

Without patch 7 the rings stayed lit during s2idle. With patch 7 (image
`4dd70a33…f22c`) the rings were dark while asleep for 49 s and came back at wake
with their previous colour and brightness, confirmed on the device. See the
[mainline kernel record](../mainline-kernel.md).

## Readiness audit, 2026-11-12

The Linux clone is shallow, so upstream history was
compared by tree against next-20261105. The lore, patchwork and kernel.org Git
web pages refused automated access.

- Confirmed from list archives: Jun Yan posted "[PATCH v8 0/6] leds: Add
  powerdown gpio for is31fl32xx" on 2026-06-07. It converts the binding to
  `issi,is31fl32xx.yaml` with a Reviewed-by from Krzysztof Kozlowski, adds
  `powerdown-gpios`, and moves the PWM frequency write into `init_regs()`.
  That covers patches 1, 2 and the GPIO half of patches 4 and 5 here. The
  conversion credits Pawel Zalewski and Lucca Fachinetti.
- Confirmed locally: v8 is not in next-20261105. The text binding is still
  present there. Whether anything was applied after Lee Jones's review of
  2026-06-17 is unknown and needs a hand check of lore and the LED tree.
- Confirmed by reading patch 5: it has the two problems Lee Jones raised on
  v8. A probe failure after the shutdown GPIO is released leaves the chip out
  of shutdown. Remove asserts shutdown before devres unregisters the LEDs,
  which then write over I2C to a chip in hardware shutdown.
- Confirmed: `git merge-tree` of `upstream/htr3212-v3` against next-20261105
  conflicts in `drivers/leds/leds-is31fl32xx.c`. The rebased HTR3212 patch
  needs a `.driver_data` entry in the I2C id table.
- Likely: `shutdown-gpios` should become `powerdown-gpios`, the name v8 moved
  to and `gpio-consumer-common.yaml` defines.
- Confirmed: patch 7 sets `LED_CORE_SUSPENDRESUME` for every chip in the
  family. The changelog justifies it only for the Portal.
- Confirmed: patch 1 has no Fixes tag. No cover letter exists, and no
  changelog states how its patch was tested. Patch 5 calls the out-of-tree
  driver the vendor driver, and it is Teguh Sobirin's.
- Confirmed: author and committer are Perry Dale on all seven, with no
  Signed-off-by and no Co-Authored-By. `get_maintainer.pl` output matches the
  planned recipients.

Plan, accepted by the maintainer on 2026-11-12: after the hand check of lore,
rebase onto Jun Yan's v8 or whatever the LED tree applied, and reduce the
series to four patches: the vendor prefix, the HTR3212 compatible, the HTR3212
chip definition and suspend handling. Cc Jun Yan and Pawel Zalewski on any
posting that touches their work.

## Lore check, 2026-11-12

Read by hand through the maintainer's browser on lore.kernel.org.

- Confirmed: no v9 of Jun Yan's series and no applied notice after Lee Jones's
  review of v8 on 2026-06-17. v8 is still pending.
- Confirmed: the driver is under active change. Rosen Penev's I2C ID table fix
  (v3, 2026-10-18) and fwnode conversion (2026-09-07) each drew an applied
  "(subset)" reply from Lee Jones, and Lee Jones posted "leds: is31fl32xx: Clamp
  channel current limit in is31fl3293_reset()" on 2026-10-21 as patch 19 of 21.
  Rebase onto the LED tree's next branch, not v7.4-rc1.
- Confirmed: Flavio Amieiro's IS31FL3206 series (v4, 2026-10-28) adds a
  compatible to the existing text binding with an Acked-by from Krzysztof
  Kozlowski. A new compatible is therefore accepted without the YAML conversion.
  The IS31FL3206 has a different register layout from the HTR3212 (PWM base
  0x04, LED control base 0x17), so that series does not cover the HTR3212.
- Confirmed: no posting mentions HTR3212 since 2026-08-01.
- Plan: send K4 to Jun Yan. If there is no v9, post the HTR3212 compatible,
  vendor prefix and chip definition against the text binding, as the IS31FL3206
  series does.

## Open

- LED current: the carried driver writes 0x03 (enable plus Imax/2), the draft
  writes 0x01 (full Imax).
- Rebase on the LED tree: next-20261105 changes the probe to
  `i2c_get_match_data` and fills `driver_data` in the I2C id table.
- Datasheet: only the V1.4 summary is public. It confirms the features but has
  no register map.

## Credits

Teguh Sobirin wrote the out-of-tree HTR3212 driver that established the register
layout. ROCKNIX carries it. Pawel Zalewski, Lucca Fachinetti and Jun Yan wrote
the earlier DT schema conversions. Jun Yan's v8 series is the one this work
will build on.

## Refresh, 2026-11-15

Sources: shallow fetches of v7.4-rc3
`aebb72744764`, `next-20261113` `1b7a128c0c0f` and the LED tree
`for-leds-next` `4e88404a72e5`, and lore read through a browser.

- Confirmed: a new candidate, `upstream/htr3212-v4`, head `4066a097f`, is on
  the fork. It is the same seven patches rebased onto `for-leds-next`
  `4e88404a72e5`. The only conflict was the `is31fl32xx_id[]` table, where the
  HTR3212 entry now carries `.driver_data` like the other entries. The
  diffstat is unchanged (5 files, +201/-67). checkpatch `--strict` reports
  only the missing Signed-off-by and the MAINTAINERS note for the new YAML
  file. v4 has not been compiled or run on hardware. v3 stays on the fork.
- Confirmed: `for-leds-next` holds "leds: is31fl32xx: Fix NULL pointer
  dereference when binding via I2C ID table" (`fb5119647`) and "leds:
  is31fl32xx: Clamp channel current limit in is31fl3293_reset()"
  (`251bbc060`). The fwnode conversion by Rosen Penev is in mainline v7.4.
- Confirmed: no tree checked has a new chip, a YAML binding, a `heroic`
  vendor prefix or Jun Yan's v8. The 22 kHz ordering bug fixed by patch 1 is
  still present in `for-leds-next`.
- Confirmed: no v9 from Jun Yan. Flavio Amieiro posted v5 of the IS31FL3206
  series on 2026-11-15, rebased on `for-leds-next`, still against the text
  binding. Lee Jones reviewed v4 2/2 on 2026-11-13 and a v6 is expected. It
  adds a chipdef field and id table entries, so this series needs another
  small rebase if it lands first.
- Confirmed: nothing on lore mentions HTR3212.

## Lore check, 2026-12-25

Checked on `lore.kernel.org/all/` via browser:

- Confirmed: Jun Yan resumed work with two active `v2` series: init ordering and chip definitions (`2026-12-19`) and DT schema conversion (`2026-12-22`, reviewed by Krzysztof Kozlowski on `2026-12-23`).
- Confirmed: Flavio Amieiro posted `v6` of the `IS31FL3206` series.
- Confirmed: still no posting mentioning `HTR3212`.
- Plan: hold C030 until Jun Yan's `is31fl32xx` series settle, then rebase a minimal HTR3212 addition on top.
