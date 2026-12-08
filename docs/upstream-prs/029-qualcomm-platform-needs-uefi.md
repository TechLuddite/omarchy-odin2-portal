# C029: Omarchy treats every Snapdragon device as a Snapdragon laptop

Target: [omacom/omarchy](https://github.com/omacom/omarchy).
Status: `submitted` on 2026-11-06 as
[omacom/omarchy PR 17977](https://github.com/omacom/omarchy/pull/17977), head
`210fe19ca0208b3835a88f85b155423950ed5250` on `TechLuddite/omarchy` branch
`fix/qualcomm-platform-needs-uefi`, base `quattro` at `14abc0762`.

## Problem

`omarchy-hw-platform` prints `aarch64-qualcomm` for any device tree with a
`qcom,` token (upstream PR 14516). The Portal's root compatible is
`ayn,odin2portal qcom,qcs8550 qcom,sm8550`, so a booted Portal reads as a
Snapdragon laptop. The first native image build found this (see
[rootfs-builder.md](../rootfs-builder.md)):

- The image queues 58 hardware steps for first boot. After the manifest is
  retired, the Snapdragon laptop steps would run: `qualcomm/dtb-uki.sh` (UKI
  device trees for Limine), `qualcomm/firmware.sh` (`linux-firmware-qcom`,
  firmware from a Windows partition, and a possible `qcom_q6v5_pas` blacklist
  that would stop the DSP the Portal's audio uses), `qualcomm/initramfs.sh`,
  `kernel-params.sh`, `camera.sh` and `oem-firmware.sh`.
- `qualcomm/initramfs.sh` changes the initramfs inputs, so
  `omarchy-provision-hardware` runs `mkinitcpio -P`. The image has no
  mkinitcpio, so first-boot hardware setup would fail and retry every boot.
- Qualcomm-gated migrations reach an installed Portal on updates. Migration
  `1793650506` installs OEM firmware packages, re-runs `qualcomm/firmware.sh`
  and rebuilds the boot image. The Portal's update guard currently holds the
  ordinary updater.

## Change

A `qcom,` tree is `aarch64-qualcomm` only when `/sys/firmware/efi` exists, and
`aarch64` otherwise. The Portal boots through ABL and has no `/sys/firmware/efi`.
A fixture with no sysfs root keeps the old answer. Three files: the detector,
`test/shell.d/hw-platform-test.sh` (laptop fixtures gain `sys/firmware/efi`,
plus new handheld and phone cases) and `docs/file-layout.md`.

## Verification, 2026-11-06

- `hw-platform-test.sh` passes. The handheld case fails on `quattro`
  (`expected: aarch64`, `actual: aarch64-qualcomm`).
- `image-target-platform-test.sh` (46) and `hw-match-device-tree-test.sh` (5)
  pass.
- The patched detector on a running Portal (fixture variables pointing at the
  real `/proc` and `/sys`, read-only) prints `aarch64`.
- Not tested on a Snapdragon laptop.
- Luddite Scout on `omacom/omarchy` found only right-to-left marks and joiners in
  Arabic, Persian and Hebrew translations, and no build-path findings.

## Upstream check, 2026-11-12

Confirmed: PR 17977 remains open at `210fe19ca`, with no submitted reviews.
Upstream `quattro` is `ac6cb9c71`. The detector and its focused test are
unchanged from the PR base, while `docs/file-layout.md` has changed.
`git merge-tree --write-tree` reports a clean merge with tree
`347aafbfc9fd9efa9d36098780fdf57aab509a16`.

GitHub reports successful `test`, `i18n-check` and `Greptile Review` checks on
the contribution head. No local tests or device checks were rerun. Await
upstream review and preserve the Portal update guard until the fix lands.

## If the PR does not land

The Portal image still needs the laptop steps kept off. A builder-only fallback
would drop the `qualcomm/` entries from the deferred queue, but the migrations
would still reach an updated Portal, so the upstream fix is the complete one.

## Upstream merge check, 2026-12-07

Confirmed: [omacom/omarchy PR 17977](https://github.com/omacom/omarchy/pull/17977)
is **merged**. On the reference Portal running `omarchy-dev 4.6.0.r8961.ga31cf3f-1`,
`/usr/share/omarchy/bin/omarchy-hw-platform` prints `aarch64` and
`omarchy-hw-aarch64-qualcomm` exits 1. Downstream Qualcomm GPU and NPU work
(`omacom/omarchy#21464` and `omacom/omarchy-local-ai#203`) must account for
non-UEFI Snapdragon devices reporting `aarch64` (see [C037](037-omarchy-local-ai-qualcomm-sm8550.md)).
