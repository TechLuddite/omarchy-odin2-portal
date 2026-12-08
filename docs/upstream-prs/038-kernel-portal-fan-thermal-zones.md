# C038: Portal device tree `pwm-fan` detachment from kernel thermal zones (`H8`)

Target: Linux Qualcomm device trees (`arch/arm64/boot/dts/qcom/qcs8550-ayntec-odin2portal.dts`).
Status: `patch_on_fork_not_submitted`, commit `901f3ffb03ec` on
`TechLuddite/linux` branch `portal/v7.4-rc4-clean-q6apm-v8-fan` (reviewed in
[fork PR #1](https://github.com/TechLuddite/linux/pull/1), closed without
merging into `portal/v7.4-rc4-clean-q6apm-v8` so `44d4158f1758` stays preserved
as the archived pre-H8 rollback pin).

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

## Next steps

Decide whether detaching `pwm-fan` from thermal zones stays a Portal carry
patch. Before any upstream submission of the `gpuss-0-thermal` `map0` fix,
move that hunk into `qcs8550-ayntec-common.dtsi` (it affects Odin 2 Mini and
Thor as well), strip the internal `H8` label from the comment, and run
`make dtbs_check`.
