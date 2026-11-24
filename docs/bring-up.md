# Installation guide

This page turns the original bring-up into an install sequence for native
Omarchy on the internal UFS of the AYN Odin 2 Portal. It follows the phase table
in the [README](../README.md#how-the-installation-was-done). [reproducing.md](reproducing.md) gives the execution order, the device-specific
constants and the unrecorded steps, and [prerequisites.md](prerequisites.md)
lists the tools and downloads. The sequence was
run by hand on one device, a 1 TB Portal, on 2026-10-12 and 2026-10-13. A fresh end-to-end run has not been done. Several scripts check
values specific to that device (disk size, partition offsets, image digests)
and refuse to run elsewhere. The root filesystem in phase 6 was built with a
Docker builder that installed the retired mobile shell. It is archived, and
`native/rootfs/build.sh` replaces it ([plan](rootfs-builder.md)).
A release installer is still to be written from it.

Related records:

- [boot-recovery.md](boot-recovery.md): the boot failures found after
  installation, how each was repaired, and the current rollback files.
- [backup.md](backup.md): the base image capture, its layout and its limits.
- [access.md](access.md): maintenance SSH after installation.
- [hardware.md](hardware.md): per-subsystem acceptance.

## Device facts the scripts assume

| Fact | Value observed on 2026-10-12 |
| --- | --- |
| Model | `AYN Odin 2 Portal` (device tree), vendor property `ro.product.vendor.model=Odin2 Portal` |
| Fastboot | USB `18d1:d00d`, product `kalama`, two slots, `unlocked: yes`, `secure: no` |
| EDL | USB `05c6:9008`, reached from the bootloader menu item **Reboot to emergency mode**. `fastboot oem edl` was rejected. |
| Storage | Samsung UFS, six LUNs, 4096-byte logical sectors. LUN 0 (`sda`) is 1973878784 sectors, with `userdata` at `sda17`. |
| Fastboot partition fetch | Unsupported |

## Phase 1: Inspect

```bash
python3 scripts/inspect-device.py
```

Preconditions: Android booted with USB debugging authorized, or the device in
the bootloader for fastboot queries. Stock Android recovery and sideload mode
do not answer fastboot queries. The script is read-only, redacts transport
serials and refuses to choose between several connected devices.

Verify: the model is the Portal (not the original Odin 2 or Mini), the
bootloader is unlocked, and both slots are reported. A non-root ADB shell may
deny some queries. A denied query is not evidence that a partition is absent.

## Phase 2: Capture and verify

```bash
python3 scripts/backup-base.py
python3 scripts/backup-base.py --read
python3 scripts/verify-base.py
```

Preconditions: the Portal in EDL mode (bootloader menu, **Reboot to emergency
mode**). The first command prints the read plan. `--read` reads through the
Odin EDL programmer, which is loaded into RAM only and never flashed. It never
writes to the device and refuses to overwrite existing images.

Verify: `verify-base.py` passes every image hash and both GPT copies on all six
LUNs. An interrupted read leaves an `.img.partial` file and does not count.
Do not start installation until verification passes. The capture omits
`userdata`, and restoring it has never been tested. See [backup.md](backup.md).

## Phase 3: Bootloader

Write ROCKNIX ABL 1.1.8, from its checksum-verified 2026-09-01 release, to
`abl_a` with fastboot. On the reference device the original `abl_a`,
`init_boot_a` and `dtbo_a` were saved off the device first, then `init_boot_a` and
`dtbo_a` were cleared and slot A was selected. `abl_b` is written later by
`native/one-time/retire-android.py` (phase 8), which expects ABL SHA256
`5f1018211feaa109563d5890ab52dccfb31db90f4bbe9e6b7fb39e94f860f8d4`.
The exact fastboot command lines were not recorded.

In the ROCKNIX bootloader menu:

1. Set the device model to **AYN Odin 2 Portal**. On SM8550 this is required
   even when the hardware inventory already shows the Portal. Without it, boot
   stops at "device model not set".
2. Set the boot source to **Auto**. ABL 1.1.8 offers Auto, SD and USB. It has
   no explicit Internal option, which newer ROCKNIX documentation describes.

Pitfall: stock ABL fastboot RAM boots of the same image did not reach a running
Linux system. The RAM image booted only after ROCKNIX ABL was installed.

## Phase 4: RAM installer

```bash
python3 scripts/build-bootstrap.py
python3 scripts/stage-install-tools.py
```

`build-bootstrap.py` builds Portal RAM boot images from the verified ROCKNIX
release, using `bootstrap/init` and `bootstrap/status.cgi`. It checks the
release archive against `downloads/rocknix-selected-asset.json` and the kernel
`Image` digest before building, and writes `build/bootstrap/portal-bootstrap-v0.img`
(header version 0) among its outputs. `stage-install-tools.py` copies
`mkfs.ext4`, `mkfs.fat`, `parted`, `sfdisk`, `tar` and their libraries from the
built root filesystem into `build/install-tools`. It therefore needs phase 6's
`build/native-rootfs/rootfs` to exist first.

Boot the header v0 image from RAM with fastboot. The verified image digest is
`129125049bba685380ced3c186c2f75eb8942954c7f09c9b18646f1875d1a259`.

Verify: Linux 7.2.0 reports the Portal model, CPUs 0 to 7 and about 15 GiB of
RAM. USB ECM networking, HTTP diagnostics and SSH come up. DSI-1 and
`renderD128` exist.

## Phase 5: Partitioning

```bash
native/one-time/partition-internal.sh --yes-destroy-userdata
```

Both one-time scripts are described in
[native/one-time/README.md](../native/one-time/README.md).
Run as root inside the RAM installer, with the staged tools at
`/run/install-tools`. Before any write the script requires: model
`AYN Odin 2 Portal`, `sda` size 1973878784 sectors, 4096-byte logical blocks,
`sda17` named `userdata` at start 15662328 with size 1958216416, and no `/dev/sd*`
mounted. It saves `sfdisk --dump` to `/run/lun0-before.sfdisk`, then replaces
only entry 17 with a 512 MiB FAT32 ESP `OMARCHY_BOOT` (ESP flag set) and an ext4
`OMARCHY_ROOT` over the remaining space. It does not format either filesystem.

Verify: `sda17` is `OMARCHY_BOOT` at 536870912 bytes, `sda18` is
`OMARCHY_ROOT`, and the 16 preceding GPT entries match the original exactly.
The 32-entry GPT table is kept, because growing it would overlap the first stock
partition. About 917 GiB was free in the formatted root before files were copied.

The formatting and copy commands were not recorded in a script. On the
reference device the root filesystem was copied with numeric ownership, ACLs
and extended attributes.

## Phase 6: Root filesystem

There are two builders and neither is a proven path to the current system.
`native/rootfs/build.sh` is the one to use ([plan](rootfs-builder.md)). It
has built an image, and that image has not been installed on hardware. The
rest of this section records the archived Docker builder that made the
reference Portal on 2026-10-12, which installed a mobile shell that was
retired a week later.

Inputs: Dockerfile, an Arch Linux ARM container
pinned by digest, runs build-rootfs.sh as its
entrypoint. The script reads the project from `/input` and writes
`/out/rootfs`. The exact container command line was not recorded.

What the build does:

- Verifies and trusts the moarchy keyring, then installs the session package
  list from the pinned omarchy-mobile reference plus Freedreno Vulkan, Bluetooth
  and other listed packages.
- Applies pinned Omarchy (`omarchy_ref=0534987009061cbe2dacdde4ad564092ab698d12`)
  with the omarchy-mobile patches and overlay.
- Runs `native/fix-qt-color.py` on the shell and plugin QML.
- Runs configure-rootfs.sh in the chroot, then `install-gamepad.sh ASSETS PLUGIN USER`
  (USER defaults to `$SUDO_USER`).
- Needs a client SSH public key and an initial user password, both supplied
  from outside the repository. Both are removed from the image afterward.

`configure-rootfs.sh` sets the host name `odin2portal`, the time zone, locale,
the label-based `/etc/fstab` (`OMARCHY_ROOT`, `OMARCHY_BOOT`, read-only
`OMARCHY_RECOV` at `/recovery`) and the Portal monitor and touch transform. It
also selects `mobile.shell` and loads `hypr.mobile`. That mobile shell was
retired from the reference device on 2026-10-19.

Pitfalls the build already handles:

- **Panel orientation:** the panel is 1080x1920 at 120 Hz on `DSI-1`. The first
  setting, transform 3, was upside down. Transform 1, with scale 1.5, gives the
  correct landscape output, and the touch device uses the same transform 1.
- **Qt 6.12 `Color` shadowing:** Qt 6.12 added a `QtQuick.Color` singleton
  that shadows the shell's `qs.Commons.Color`. The result was undefined color
  roles and an invisible bar. `native/fix-qt-color.py` rewrites unversioned
  `import QtQuick` to `import QtQuick 6.11` in QML files that use `Color.`.

Verify on the device: the package database consistency check and Hyprland's
configuration parser pass, `/` is `sda18` and `/boot` is `sda17`, and systemd
reports no failed services.

The archived builder is no longer in the tree. Read it from history with
`git show 785b9fd:docs/history/native/build-rootfs.sh`, and the same path for
`Dockerfile` and `configure-rootfs.sh`.

### Files placed by hand

The build ended with "device kernel/firmware and boot files are staged
separately". These files were then copied into the root filesystem by hand.
On the reference Portal no package owns them (read 2026-11-23), so neither
builder installs them and a new installation has to place them.

| Files on the Portal | Origin | Notes |
| --- | --- | --- |
| `/usr/lib/firmware/` (132 files, 161 MiB), including `qcom/sm8550/ayn/odin2portal/`, the Adreno 740 files, `ath12k/WCN7850/`, `qca/` and `aw88166.bin` | The ROCKNIX SM8550 release image ([prerequisites.md](prerequisites.md)). `scripts/build-bootstrap.py` copies the same `firmware` tree into the RAM installer | There is no `linux-firmware` package on the Portal. The exact copy command was not recorded |
| `/usr/lib/modules/7.2.0/` | The same ROCKNIX release image | Needed until the mainline kernel is installed, and kept afterwards for rollback |
| `/usr/share/alsa/ucm2/AYN/` and `/usr/share/alsa/ucm2/conf.d/sm8550/AYN-Odin2.conf` | AYN's `alsa-ucm-conf`, pinned in [sources.json](../sources.json), with the microphone change described in [dictation.md](dictation.md) | The installed HiFi file's SHA256 is in dictation.md |
| `/usr/lib/firmware/qcom/sm8550/ayntec -> ayn` | A link added for the mainline kernel | See [native/kernel/README.md](../native/kernel/README.md) |

## Phase 7: Boot images

```bash
python3 scripts/build-native-boot.py
python3 scripts/build-native-vbmeta.py
python3 scripts/build-esp-recovery.py
```

| Script | Output | Notes |
| --- | --- | --- |
| `build-native-boot.py` | `build/bootstrap/portal-omarchy-native.img` | Header v0 image with the proven kernel and a native initramfs that boots `OMARCHY_ROOT`, with RAM recovery as fallback. |
| `build-native-vbmeta.py` | `build/bootstrap/vbmeta-native-unlocked.img` | Empty 64 KiB AVB image, flags 3, no descriptors. Needs the reviewed AOSP `tools/avbtool.py` (digest checked). |
| `build-esp-recovery.py` | `build/bootstrap/portal-esp-recovery.img` | 512 MiB FAT32 ESP with `KERNEL`, `KERNEL.bak` and `RECOVERY.img`, formatted with `-S 4096`. |

The ESP holds `KERNEL`, `KERNEL.bak` and `RECOVERY.img`. To write a reviewed ESP
image from RAM recovery, run as root on the Portal with `sda17` unmounted:

```bash
native/repair-esp.py IMAGE SHA256
```

It checks the model, the `OMARCHY_BOOT` partition name, the device size and
sector geometry, the FAT sector size and the image digest before writing, then
verifies the full device readback.

Pitfalls recorded in [boot-recovery.md](boot-recovery.md):

- **ESP sector size:** the ESP must use 4096-byte sectors. A host-built FAT
  image with mkfs's default 512-byte sectors fails to mount on this UFS
  (`logical sector size too small for device`), and boot stops at
  `Failed to mount /boot`.
- **Slot A AVB metadata:** stock `vbmeta_a` still describes the removed Android
  system, and the loader rejects the boot image with `Load Error`. Slot A needs
  the empty native vbmeta image. Slot B's AVB metadata is still stock and has no
  tested native plan.
- **Boot success flag:** after a validated boot, mark slot A successful with
  the pinned upstream qbootctl (`scripts/build-qbootctl.sh` builds it), using
  `qbootctl -m a`. Back up and CRC-check the GPTs on all six LUNs first.
  There is no automatic boot-success service yet.

Verify: normal internal boot reaches the desktop without a kernel uploaded from
the PC, `/boot` mounts `sda17` as vfat, and slot A reads back active, bootable
and successful.

## Phase 8: Retire Android

```bash
native/one-time/retire-android.py --yes-retire-android ABL_IMAGE
```

One-time and destructive. Already applied on the reference device. Do not
rerun it as routine setup. It runs as root from the installed system and
requires `/` on `/dev/sda18`, the expected disk size, the expected `/boot/KERNEL`
and ABL digests, the original `abl_b`, 18 GPT entries and the expected unmounted
Android `super` geometry. It then:

- saves the GPT and the original `abl_b` under `/var/backups/odin2-portal/`,
- writes the native boot image to `boot_a` and `boot_b` and the ABL to `abl_b`,
- zeroes `init_boot_b` and `dtbo_b`,
- formats `super` as ext4 `OMARCHY_RECOV` and relabels entry 14 `OMARCHY_RECOVERY`,
- checks that no other GPT entry changed, then mounts it at `/recovery`.

The per-device firmware and calibration partitions stay intact. On the
reference device `/recovery/base/` holds a second copy of the base backup and
`/recovery/native/` holds `KERNEL` and `RECOVERY.img`.

## After installation

- Maintenance SSH over Wi-Fi: [access.md](access.md).
- Portal integration installers: the README's
  [Portal integration](../README.md#portal-integration) table.
- Updates: do not run the ordinary Omarchy updater. See
  [native/portal-update/README.md](../native/portal-update/README.md).

## Still open

Cold power-off and power-on was accepted on mainline 7.4-rc1 on 2026-11-07.
Alternate slot B boot, restoring the base images and a fresh end-to-end install
on a second device have not been tested.
