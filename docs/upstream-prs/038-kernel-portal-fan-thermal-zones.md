# C038: Portal device tree `pwm-fan` detachment from kernel thermal zones (`H8`)

Target: Linux Qualcomm device trees (`arch/arm64/boot/dts/qcom/qcs8550-ayntec-common.dtsi` upstream; `qcs8550-ayntec-odin2portal.dts` local carry).
Status: Mainline GPU cooling-map fix **submitted** `2026-12-25` (`2026-12-26 07:17 UTC`) via `git send-email` to `linux-arm-msm`, `devicetree`, and `linux-kernel` from `TechLuddite/linux` branch `upstream/ayntec-gpuss-cooling-map-v1-signed` (`70bb5b44c60a`, signed copy of `c5d3d3592101` on `v7.4`, `Fixes: 60df2a3676cd`, `Cc: stable@vger.kernel.org`). Live thread: <https://lore.kernel.org/linux-arm-msm/LV5PR84MB4026C30959A93567A65D3C80A724A@LV5PR84MB4026.NAMPRD84.PROD.OUTLOOK.COM/T/>. Portal `pwm-fan` detachment (`901f3ffb03ec` on `portal/v7.4-rc4-clean-q6apm-v8-fan`, reviewed in closed [fork PR #1](https://github.com/TechLuddite/linux/pull/1) so `44d4158f1758` stays pinned for rollback) remains a local Portal carry patch; ROCKNIX half resolved by [PR #3708](https://github.com/ROCKNIX/distribution/pull/3708).

## Problem

Under sustained CPU or inference load on mainline Linux 7.4-rc4, four kernel
thermal zones inherited from `qcs8550-ayntec-common.dtsi` (lines 273 to 656)
bound `pwm-fan` as a cooling device, overriding userspace fan control
(`odin2-portal-hardware`) and clamping `pwm1` at `175` instead of permitting
full PWM `255` in `max` mode.

## Change (`901f3ffb03ec`)

- Detach the inherited `pwm-fan` cooling maps across the four thermal zones in
  `arch/arm64/boot/dts/qcom/qcs8550-ayntec-odin2portal.dts`.
- Restore the `gpuss-0-thermal` GPU devfreq `map0` cooling map.

## Verification, 2026-12-06 and 2026-12-07

- Verified via `fastboot boot` on the reference Portal before installing to
  `/boot/KERNEL` (`7.4.0-rc4-npu-ll-portal-clean+`, built from `901f3ffb03ec`
  with `native/kernel/portal-7.4-rc4.config`).
- Under sustained `gemma-4-E4B` inference load, `odin2-portal-hardware`
  `fan_mode: max` held `pwm1 = 255` (`6370` to `6397` RPM) without
  thermal-zone clamping, cutting LM Studio 2019-token wall time from `164.88 s`
  to `155.40 s`.
- Accepted Portal risk: with the fan cooling maps detached, no kernel thermal
  map raises fan speed if `odin2-portal-hardware` stops after setting a low
  PWM; the SoC critical trips (90, 95, and 110 C) remain active for hardware
  shutdown protection.

## Mainline upstream patch, 2026-12-25 (`c5d3d3592101`)

Split the genuine upstream bug out of the Portal carry patch onto `TechLuddite/linux` branch `upstream/ayntec-gpuss-cooling-map-v1` (`c5d3d3592101` on `v7.4`, `Fixes: 60df2a3676cd`, `Cc: stable@vger.kernel.org`):

- `sm8550.dtsi` defines `gpuss-0-thermal/cooling-maps/map0` binding `gpu0_alert0` (85 C passive) to `<&gpu THERMAL_NO_LIMIT THERMAL_NO_LIMIT>`.
- `qcs8550-ayntec-common.dtsi` also named its first `pwm_fan` cooling map `map0`, causing DTC to overwrite both `trip` and `cooling-device` and silently drop GPU passive frequency throttling on `gpuss-0` across all five mainline boards including `qcs8550-ayntec-common.dtsi` (`qcs8550-ayntec-odin2mini`, `qcs8550-ayntec-odin2portal`, `qcs8550-ayntec-thor`, `qcs8550-retroidpocket-nova`, and `qcs8550-retroidpocket-rp6`).
- Renamed `gpuss-0-thermal`'s fan maps to `map-active0` through `map-active7` (matching `thermal-zones.yaml`'s `^map[-a-zA-Z0-9]*$` schema and `monaco-arduino-monza.dts`), preserving `sm8550.dtsi`'s `map0` alongside all eight fan steps.
- Verification:
  - Compiled and decompiled all five affected DTBs before and after with `gcc -E` + `dtc`: every board moved from `8` maps (`0` `<&gpu>` bindings) to `9` maps (`1` `<&gpu>` binding in `map0` plus `map-active0..7`), with zero `dtc` warnings in `qcs8550-ayntec-common.dtsi` or the board `.dts` files.
  - `scripts/checkpatch.pl --strict`: `0 warnings, 0 checks`, only expected `Missing Signed-off-by`.
  - Overlap check on `lore.kernel.org/all/` (`2026-12-25`), `master`, `qcom/arm64-for-7.5`, and `qcom/for-next`: zero competing patches, applies cleanly (`gpuss-0-thermal` untouched between `v7.4` and `qcom/for-next`).
  - `git send-email --dry-run --suppress-cc=bodycc`: `Result: OK`.

## Submission, 2026-12-25 (`70bb5b44c60a`)

- Maintainer added `Signed-off-by: Perry Dale <techluddite@outlook.com>` on `TechLuddite/linux` branch `upstream/ayntec-gpuss-cooling-map-v1-signed` (`70bb5b44c60a`) and sent via `git send-email --suppress-cc=bodycc` at `2026-12-26 07:17 UTC`.
- Verified live on `linux-arm-msm` with literal tabs intact, `stable@vger.kernel.org` kept in the patch tag only, and all `To:`/`Cc:` recipients intact: <https://lore.kernel.org/linux-arm-msm/LV5PR84MB4026C30959A93567A65D3C80A724A@LV5PR84MB4026.NAMPRD84.PROD.OUTLOOK.COM/T/>.

## Next steps

Await maintainer review on the `linux-arm-msm` thread. Keep `pwm-fan` detachment (`901f3ffb03ec`) as a Portal carry patch.
