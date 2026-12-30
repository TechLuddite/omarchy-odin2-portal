# Boot recovery investigation, 2026-10-12

## Current state (2026-12-30)

This page is a dated record, oldest first. The state it ends in:

| Item | Value |
| --- | --- |
| Bootloader | ROCKNIX ABL 1.1.8 in both slots, slot A active, bootable and successful |
| `vbmeta_a` | Empty native image, flags 3. Slot B's AVB metadata is still stock |
| ESP | `sda17`, FAT32 with 4096-byte sectors, mounted at `/boot` (`151 MiB` free) |
| Root | `sda18` (`OMARCHY_ROOT`), Btrfs (`/@`, `/@home`, `/@pkg`, `/@log`, `@/.snapshots`, `compress=zstd:1`, Snapper `NUMBER_LIMIT=5`) |
| `/boot/KERNEL` | Mainline `7.4.0-rc4-npu-ll-portal-clean+` (`#2 SMP PREEMPT Wed Dec 30 12:26:11 PST 2026`) with C047 async `linux-input` RCU detach patches (`kvfree_rcu()`/`kfree_rcu()` + `dev->event_lock`) and quiet auto-themed Omaboot initramfs (`quiet loglevel=0 logo.nologo systemd.show_status=false splash omaboot.timeout=3 omaboot.rotate=90`, bundled `overlay.ko`), SHA256 `65c2e3e1…38cbd` |
| `/boot/KERNEL.v3` | ROCKNIX 7.2.0 with the microphone route, `3c6b2569…6763` |
| `/boot/KERNEL.bak` | Earlier proven ROCKNIX 7.2.0 baseline, `e8b2e3cb…9f07` |
| `/boot/RECOVERY.img` | RAM installer, `12912504…a259` |
| Rollback | Select any Snapper snapshot (mounted writable in RAM via `overlayfs`), an alternate ESP kernel image, or USB RAM Recovery directly from Omaboot on-device; or `fastboot boot` a saved image over USB |
| Not tested | Slot B boot, restoring the base image |

How to build and install the kernel is in
[native/kernel/README.md](../native/kernel/README.md).

Current result: normal internal boot is restored and slot A is marked successful.
The [repaired checkpoint](#repaired-installed-boot-checkpoint) records the
verified outcome. Earlier sections below are the chronological investigation.
Their pending checks were resolved where described later on this page.

After the first native internal boot, both ABL slots and raw boot slots were
changed to native files. That later redundant boot-chain state had not received
a fresh reboot acceptance test. The microphone test reboot exposed an error.

The microphone candidate used exactly the proven kernel, ramdisk and command
line. A decompiled DTB comparison shows only WCD DMIC2/3 board route additions.
Candidate SHA256:
`b48f0d1beb49cb9c2ee8970c43de98d603c9e48f0fe27ce46a9c62ff5562bc57`.
It was installed in the ESP's `KERNEL`. `KERNEL.bak`, both raw boot slots and the
read-only recovery copy retained the proven image. The UCM probe was backed up
as `/root/odin-hifi-before-wcd-test.conf`. The reboot reported “error booting.”

This does not establish that the DTB route change caused the error. Fastboot
also rejected the unchanged previously booted native image and RAM bootstrap
with `Failed to load/authenticate boot image: Load Error`. Both slots initially
reported unbootable, and A reported unsuccessful. Resetting A, then both slots,
and restarting the loader removed the unbootable flags but did not resolve
image rejection. Reflashing the same proven `boot_a` also did not resolve it.

[Linaro's SM8550 guidance](https://devboardsforandroid.linaro.org/en/latest/devices/sm8x50.html)
describes loader recovery and stale Android boot metadata. The original slot-A
vendor-boot v4 image was extracted from verified `lun4.img` before erasing
`vendor_boot_a`. Its 96 MiB SHA256 is
`222dd72553b325b28fc9229cd42a1f5d4043e807d5fbc2ce965793b5943b9828`.
That diagnostic alone did not resolve rejection. B's vendor boot was unchanged.

`scripts/build-esp-recovery.py` creates a 512 MiB FAT32 recovery image with the
proven `KERNEL`, identical `KERNEL.bak`, and saved RAM `RECOVERY.img`. It verifies
source digests and reads all three files back through mtools. Fastboot recognizes
`OMARCHY_BOOT` with the expected 512 MiB size. The ESP image flashed successfully,
removing the microphone candidate without replacing the installed root or GPT.
Its SHA256 is `71774e7c4cc365cf68431252b9722356969611cce2a54c2d1013744cf41f1bb5`.
Fastboot `continue` still reported a partition load error afterward.

Stock AVB metadata still describes the removed Android system. An empty
unsigned 64 KiB native vbmeta image with flags 3 and no descriptors was made
with upstream AOSP avbtool 1.3.0 and installed in `vbmeta_a` for the unlocked
Linux boot. Original `vbmeta_a` was extracted before the write, SHA256
`bd0540e9becf4108f15de490999b353fbb521e44144a7cd9af59aaeedfc727ca`.
After the vbmeta change and loader restart, fastboot accepted the unchanged
proven native image (`Booting OKAY`). USB ECM/SSH has not yet reappeared, so this
is loader acceptance, not a successful running-system acceptance. Bootloader
mode/source/model and the physical screen still need confirmation. Slot B's
verification metadata is unchanged. `scripts/build-native-vbmeta.py` records
the exact AOSP source and verifies it before reproducing this host artifact.

Qualcomm boot-success handling needs a permanent fix before repeated reboot
tests. [linux-msm/qbootctl](https://github.com/linux-msm/qbootctl), pin
`39a6e6daaf029fb0a083777679a15ea2c18f72de`, implements GPT-based slot attributes.
It is a research checkout, not yet installed or tested on this Portal. This
layout differs from generic Android `misc` metadata. Do not write an assumed
`misc` boot-control structure as a fix.

`scripts/build-qbootctl.sh` successfully compiled the unchanged pinned source
against the staged ARM userspace. The output is an AArch64 ELF, SHA256
`c8781410e4514d3f86c385944e28e3ee72396f85f4e688a46677ef41a3437b27`.
The exact original sources and notices are packaged beside it. Compilation is
not a hardware test. Neither this binary nor a boot-success service has been
deployed. Inspect read-only slot information first after Linux access returns.

When access returns, restore the pre-WCD UCM probe from
`/root/odin-hifi-before-wcd-test.conf` before ordinary capture tests. The ESP
rollback restored the kernel files, not the root's experimental UCM file.
Do not claim that all microphone configuration was reverted. Test normal
internal reboot after the boot metadata fix before trying another candidate.

Evidence and images were kept outside the repository. The verified base backup and GPT recovery evidence were retained throughout. Boot stability
and cold-start acceptance remain open until recovery is complete.

## Fresh physical check

A photograph of the screen confirmed Linux mode, Auto source and
AYN Odin 2 Portal selected in ROCKNIX 1.1.8. Fastboot reported active slot A
and unbootable=no. A normal `fastboot reboot` was issued with the restored ESP
and slot-A native vbmeta in place. Later camera frames show the Linux penguins
and a text console, establishing progress beyond the loader. USB ECM has not
yet appeared. Do not infer a desktop boot pass from the console alone.

Later captures included the whole console, but the failure text was too soft
to transcribe reliably. There are visible Linux console messages and no USB
ECM device. The next step is the verified RAM bootstrap (header v0, digest
`129125049bba685380ced3c186c2f75eb8942954c7f09c9b18646f1875d1a259`),
which starts USB diagnostics without depending on the installed system's
mounts or desktop services. Read the installed boot logs there before choosing
a repair. Do not report an inferred mount error as a confirmed diagnosis.

## Confirmed mount failure and 4 KiB ESP repair

The verified header-v0 RAM bootstrap booted successfully and exposed USB ECM
and SSH. The installed root was first mounted read-only with `noload`. Its saved
system journal was copied to the host for reading. The latest normal
boot confirms `FAT-fs (sda17): logical sector size too small for device (logical
sector size = 512)`, followed by `Failed to mount /boot` and a failed Local File
Systems dependency. This is the confirmed console stop, separate from the
earlier stock AVB loader rejection.

The host-file recovery image builder had used mkfs.fat's 512-byte sector default.
The Portal's UFS logical sector size is 4096. This recovery-builder error was
introduced during the ESP rollback. The original device-formatted boot volume
used the device geometry. `scripts/build-esp-recovery.py` now specifies
`-S 4096` and checks the FAT BPB sector-size field before copying files.

The corrected 512 MiB image passed host fsck.fat and mtools file readbacks.
Observed SHA256: `0da2325bab3c0677030de1f1b0417d659cb4d21f5dccf5b778c99c254720ece4`.
`native/repair-esp.py` checked the Portal model, expected partition label,
unmounted target, physical size/sector geometry and image digest before writing
only sda17 from RAM recovery. It flushed and invalidated the block cache, then
verified the full physical-device readback against that digest. The corrected
volume mounts successfully on the Odin. KERNEL, KERNEL.bak and RECOVERY.img
match their previously verified digests, and the fstab verification passes.

The experimental WCD UCM was preserved as `/root/odin-hifi-wcd-experiment.conf`.
The pre-WCD probe was restored from `/root/odin-hifi-before-wcd-test.conf`, with
digest `7f1e20c3ef62b3351c301138da87cbe441ccc19a9b4cb1433057944816f84777`.
This restores the previous microphone configuration. Actual speech capture
remained unverified at that point. All recovery mounts were cleanly unmounted before restarting
into the installed system. The resulting acceptance is below.

## Repaired installed boot checkpoint

The minimal RAM image lacks a reboot applet. After confirming that the ESP and
all installed-root/bind mounts were unmounted and syncing, its supported SysRq
restart was used. The following normal internal boot reached the installed
system: `/boot` mounts sda17 as vfat, `/` is the native root, USB SSH is available,
Hyprland and Quickshell run, and systemd reports zero failed services. A
photograph and a direct Wayland screenshot confirm the landscape desktop.
Firefox `157.0.1-1` remains installed. This is a normal reboot pass, not a cold
power-off/on or alternate-slot pass.

The previously prepared, unchanged upstream qbootctl binary was installed and
its digest verified. Read-only inspection confirmed A active/bootable but not
successful. Both GPT headers/tables on all six UFS LUNs were CRC-checked and
backed up on the device before
`qbootctl -m a` marked the now-validated installed boot successful. Readback
reports slot A successful and bootable. The exact source archive and notices
are installed alongside the tool under `/usr/local/share/odin2-omarchy/`.
After marking success, both GPT header/table CRCs and matching primary/secondary
tables passed on all six LUNs. Comparison with the pre-write snapshots confirms
only slot-A boot-success bits and their GPT checksums changed. Partition geometry,
names, GUIDs and other attributes are unchanged.
There is no automatic boot-success service yet. B's AVB metadata remains stock
and still needs a separate tested native recovery plan.

## Microphone V3 warm-boot checkpoint, 2026-10-13

After a further unchanged-baseline warm reboot passed, the microphone
investigation found actual speech on codec DMIC3/SWR_MIC7. V2 booted but failed
speech acceptance. A revised **V3** image adds only two audio route pairs to the
proven DTB. The decompressed kernel, ramdisk, boot fields and command line
match the proven image. [Dictation notes](dictation.md) record the failed probes,
working channel, credit and measured controlled-speech acceptance.

V3 `/boot/KERNEL` SHA256:
`3c6b2569a964ec8c04b5bc96950df3921d58b016b77d40fd72fa597c10986763`.
The guarded ESP installer checked Portal identity, mounted sda17 vfat,
4096-byte sectors, slot-A success and exact image/config digests before the
write. Normal internal reboot returned Wi-Fi SSH, desktop/audio services and
zero failed units. Slot A remains active, bootable and successful. The normal
PipeWire touch app then captured and transcribed the controlled external video
source. This is a warm reboot and acoustic speech pass, not cold-boot or
slot-B acceptance.

KERNEL.bak remains the proven image
`e8b2e3cb289c7db5ef6a430bcb598c78a0b3ea685566138e6fbc7af641409f07`.
RECOVERY.img and raw boot slots were not changed. The ESP still uses its repaired
4096-byte FAT geometry. No AVB/GPT/slot writes were needed for these audio tests.
Earlier candidate build directories are kept outside the repository.

The pre-V3 UCM is `/root/odin-hifi-before-wcd-v3-test.conf`. It is the temporary
slot7 diagnostic probe, **not** the pre-WCD baseline. For a complete baseline
rollback, verify and restore KERNEL.bak plus
`/root/odin-hifi-before-wcd-v2-test.conf` (SHA256
`7f1e20c3ef62b3351c301138da87cbe441ccc19a9b4cb1433057944816f84777`),
then sync and reboot. Do not use the old recovery-builder image with 512-byte
FAT sectors. The installed V3 full HiFi digest is
`501d382a7d91853ff421dc6111792e63d2ed7b78dbb31c3e5238ee424b5125f8`.

## Mainline 7.4-rc1 installed (2026-11-07)

Candidate B from the [mainline kernel record](mainline-kernel.md) is the
installed kernel:
`/boot/KERNEL` = `7.4.0-rc1-portal-clean+`, SHA256
`48514723b2fe2b1e487bc96cdfe218c6ed315f14ceca2982581734d429abc394`
(fork branch `portal/v7.4-rc1-clean`, header v0, same ramdisk and command
line as V3). It was written as `KERNEL.new`, verified after dropping caches,
then renamed over `KERNEL`. A normal reboot reached Wi-Fi SSH in about 30 s
with no failed units.

| ESP file | Contents | SHA256 |
|---|---|---|
| `KERNEL` | Mainline 7.4-rc1, candidate B | `48514723…c394` |
| `KERNEL.v3` | Previous V3 (ROCKNIX 7.2.0, microphone route) | `3c6b2569…6763` |
| `KERNEL.bak` | Earlier proven baseline | `e8b2e3cb…9f07` |
| `RECOVERY.img` | Verified RAM bootstrap | `12912504…a259` |

Desktop copies of the V3 and B images are kept outside the repository. Rootfs
additions for the mainline kernel (modules, `ayntec` firmware link, udev rule,
paddle bridge drop-in, paddle relay) are listed in the
[mainline kernel record](mainline-kernel.md) and are inert on 7.2.

Rollback to V3:

- From a running system: `cp /boot/KERNEL.v3 /boot/KERNEL.new && sync`,
  verify `3c6b2569…`, then `mv /boot/KERNEL.new /boot/KERNEL` and reboot.
- If the system does not come up: connect USB, enter the bootloader and
  `fastboot boot` the desktop copy `KERNEL.v3-3c6b2569.img` (nothing is
  flashed), then restore the file as above.

Under 7.2 the Controller Control X/Y binds on this device are reversed (they
were swapped for the fixed mainline driver).

### LED suspend fix installed (2026-11-07)

`/boot/KERNEL` is now build #4 of `portal/v7.4-rc1-clean` with C030 patch 7
(ring LEDs off during sleep), SHA256
`4dd70a33878b1196a540242d182c9a6607cf3788c9bebf06d99026a05a96f22c`. Written
as `KERNEL.new`, verified after dropping caches, renamed over `KERNEL`. A
normal reboot reached Wi-Fi SSH in about 30 s with no failed units. The ESP
has no room for a second mainline copy, so the previous mainline kernel
(`48514723…`) is kept only as a desktop copy outside the repository.
`KERNEL.v3`, `KERNEL.bak` and `RECOVERY.img` are unchanged.

### Landlock kernel installed (2026-11-08)

pacman 7.1 runs its downloads as `alpm` inside a Landlock sandbox. The
mainline config had `# CONFIG_SECURITY_LANDLOCK is not set`, so every
database sync failed with "Landlock is not supported by the kernel".
`/boot/KERNEL` is now the same source
(`portal/v7.4-rc1-clean`, tree `a1af997`) rebuilt with
`CONFIG_SECURITY_LANDLOCK=y`, SHA256
`d0878fee6f5e40aa6a238aceefdd0a746182913364c4ee8f2a8a65d1f8d35bce`, release
`7.4.0-rc1-ll-portal-clean+`. Its modules are in their own tree
`/usr/lib/modules/7.4.0-rc1-ll-portal-clean+` (327, `depmod` run), because
the kernel has no `MODVERSIONS` and the config change selects
`SECURITY_PATH` and `SECURITY_NETWORK`. The previous tree
`7.4.0-rc1-portal-clean+` is kept for rollback. Written as `KERNEL.new`,
verified after dropping caches, renamed over `KERNEL`. A normal reboot
reached SSH in about 36 s with no failed units, and
`/sys/kernel/security/lsm` reads `capability,landlock`.

The image was packed with the same method as build #4, which was first
proven by rebuilding `4dd70a33…` byte for byte from its saved parts:
`gzip -n -9` of `Image`, the unchanged DTB appended, the unchanged ramdisk
(`b37bddca…`, 7.2.0 modules only) and command line, header v0, os_version
13.0.0, patch level 2026-10. The desktop copies
`KERNEL.7.4-rc1-ll-clean-d0878fee.img` and `portal-7.4-rc1-ll-clean.config`
are kept outside the repository.

| ESP file | Contents | SHA256 |
|---|---|---|
| `KERNEL` | Mainline 7.4-rc1 with Landlock | `d0878fee…5bce` |
| `KERNEL.v3` | Previous V3 (ROCKNIX 7.2.0, microphone route) | `3c6b2569…6763` |
| `KERNEL.bak` | Earlier proven baseline | `e8b2e3cb…9f07` |
| `RECOVERY.img` | Verified RAM bootstrap | `12912504…a259` |

Rollback to the previous mainline build: `fastboot boot` the desktop copy
`KERNEL.7.4-rc1-clean-led-4dd70a33.img` over USB (its module tree is still
installed), then write it as `KERNEL.new`, verify `4dd70a33…` and rename it
over `KERNEL`. Rollback to V3 is unchanged from the steps above.

### Mainline 7.4-rc4 installed (2026-11-23)

Done with the device owner's go-ahead
and USB connected.

`/boot/KERNEL` is now `7.4.0-rc4-ll-portal-clean+`, SHA256
`818aa6e2ed8bcdc6231db10311ff924ff6d60341b959ad38651d9c0a625bdb0b`, built
from fork branch `portal/v7.4-rc4-clean-q6apm-v8` (`44d4158f1758`). See the
[mainline kernel record](mainline-kernel.md) for the source and build.

- Packing: the same method as the previous image. Before use it was checked by
  unpacking the desktop copy of `d0878fee…` and repacking its parts, which
  reproduced that hash. The new image has `gzip -n -9` of the new `Image`
  (`64ea21c7…`), the device tree appended (`8b42c556…`, byte-identical to the
  previous build's), the unchanged ramdisk (`b37bddca…`) and command line,
  header v0, os_version 13.0.0, patch level 2026-10.
- Modules: `/usr/lib/modules/7.4.0-rc4-ll-portal-clean+` (327, `depmod` run),
  the same module list as the rc1 tree. The trees for
  `7.4.0-rc1-ll-portal-clean+`, `7.4.0-rc1-portal-clean+`, `7.4.0-rc1-portal+`
  and `7.2.0` are kept.
- RAM boot first: `systemctl reboot --reboot-argument=bootloader` entered
  fastboot in about 12 s, and `fastboot boot` of the image reached SSH in
  about 24 s with no failed units. Steam was running when the reboot was
  issued and was closed by it.
- Install: written as `KERNEL.new`, verified after dropping caches, renamed
  over `KERNEL`. A normal reboot reached SSH in about 27 s with no failed
  system or user units, no kernel warning or call trace, and slot A current.

| ESP file | Contents | SHA256 |
|---|---|---|
| `KERNEL` | Mainline 7.4-rc4 with Landlock and the two-patch q6apm series | `818aa6e2…db0b` |
| `KERNEL.v3` | Previous V3 (ROCKNIX 7.2.0, microphone route) | `3c6b2569…6763` |
| `KERNEL.bak` | Earlier proven baseline | `e8b2e3cb…9f07` |
| `RECOVERY.img` | Verified RAM bootstrap | `12912504…a259` |

Read from logs on the new kernel: display controller and GPU bound,
Hyprland and the shell running, Wi-Fi connected, the sound card with speaker
sink and microphone source in PipeWire, gamepad, touch, haptics and rear
paddle devices present, Landlock active, the Steam guest mount active. The
boot log has the same single `qcom-apm ... CMD timeout` at about 8 s and the
same aw88166 PLL messages as the three previous boots on rc1.

Reported from the device on 2026-11-23, after a game session on this kernel:
game audio and video, touch, speakers, gamepad and ring LEDs work. Rumble was
then tested separately: two test runs each started a 400 ms constant-force
effect on `qcom-hv-haptics`, and two rumbles were felt. Both runs ended with
`EINVAL` from the effect upload call although the motor fired, and the driver
logged `poll HPWR_DISABLED failed after stopped play` each time, as on rc1.
The cause of the `EINVAL` is not established.

Sleep, resume and a cold boot were then reported working from the device the
same day. The log shows one s2idle cycle (`PM: suspend entry` 13:34:46,
`PM: suspend exit` 13:34:59 PST), a clean journal stop at 13:35:47 and a new
boot at 13:35:58 with no failed units, no GPU fault or call trace, and the
same single `qcom-apm ... CMD timeout`. This was one short sleep cycle. A long
sleep and Wi-Fi return time were not measured.

A second, longer sleep was measured the same day: s2idle from 14:10:18 to
14:45:14 PST (34 min 56 s), off the charger, no game running. The battery
gauge went from 24% to 14% and `charge_counter` from 1950566 to 1150579 µAh,
which is about 800 mAh or 1.37 A averaged. That is far above the 2.5% per
hour recorded on 7.4-rc1 on 2026-11-09. During the sleep the kernel logged 9
`rcu_preempt kthread starved` reports with stacks in `cpuidle_enter_s2idle`,
journald reported a `/dev/kmsg` buffer overrun, and after wake
`CLOCK_BOOTTIME` equalled `CLOCK_MONOTONIC`, so timekeeping was never
suspended. The same RCU reports are in two 7.4-rc1 boots on 2026-11-22 (5 and
1), so they did not start with rc4. The device was in its full performance mode, reported from the device: read
36 minutes after wake, all three cpufreq policies used the `performance`
governor while `powerprofilesctl get` returned `power-saver`. The mode during
the 2026-11-09 measurement was not recorded. Cause open. It is not established whether
the counter drop is real consumption or a gauge correction. Wi-Fi reached
`activated` 17.0 s after `PM: suspend exit`, inside the 16 to 26 s range
recorded on rc1.

A repeat in save mode was measured the same evening: s2idle from 16:37:47 to
17:45:45 PST (67 min 58 s), off the charger, `schedutil` governor on all
three policies, `power-saver` profile. The gauge went from 86% to 85% and
`charge_counter` from 6914630 to 6826982 µAh, about 88 mAh. The counter did
not move during the 7 awake minutes before the sleep at about 1 A, so it is
too coarse here for a current figure. The result is about one point in 68
minutes, against ten points in 35 minutes in the first run. This sleep also
logged 4 `rcu_preempt kthread starved` reports and `CLOCK_BOOTTIME` again
equalled `CLOCK_MONOTONIC`, so neither separates the two runs. Two things
differed, the performance mode and the charge level (24% and 86% at the
start).

A third run separated them: s2idle from 17:48:11 to 18:14:14 PST (26 min
2 s) in performance mode (`performance` governor at the last reading before
sleep), off the charger, starting at 85%. The gauge went from 85% to 84% and
`charge_counter` from 6817420 to 6761644 µAh, about 56 mAh, with one RCU
report. Performance mode at high charge therefore did not reproduce the first
run's drop. The first run's ten points are likely a fuel gauge correction at
low charge. A sleep starting near 25% in save mode would confirm that.

The onboard microphone was confirmed the same day by a dictation with the
rear right paddle: the Voxtype journal shows 2.7 s of audio transcribed to 38
characters at 13:36:36 PST.

Rollback to the previous mainline build: enter the bootloader, `fastboot
boot` the desktop copy `KERNEL.7.4-rc1-ll-clean-d0878fee.img` over USB (its
module tree is still installed), then write it as `KERNEL.new`, verify
`d0878fee…` and rename it over `KERNEL`. The desktop copy of the new image is
`KERNEL.7.4-rc4-ll-clean-v8-818aa6e2.img`, with `portal-7.4-rc4-ll-clean.config`.

### Userspace fan control DTB update (2026-12-06)

Done with the device owner's go-ahead and USB connected (backlog H8).

`/boot/KERNEL` is now `7.4.0-rc4-ll-portal-clean+` with the updated Portal DTB
from `TechLuddite/linux` branch `portal/v7.4-rc4-clean-q6apm-v8-fan`
(`901f3ffb03ec`), SHA256
`0ecb2fa27558cc27dbcd551545d223e20723ee9bbb1af4ed4921d0470f295912`.

- Packing: unchanged `Image.gz` (`e21b5997…`), unchanged 327 modules in
  `/usr/lib/modules/7.4.0-rc4-ll-portal-clean+`, unchanged ramdisk and command
  line, with the new `qcs8550-ayntec-odin2portal.dtb` (`8d61c6c5…`) appended.
  Repacking the previous `Image.gz` + `8b42c556…` DTB + ramdisk reproduced
  `818aa6e2…` byte for byte before packing the candidate.
- RAM boot first: `fastboot boot` reached Wi-Fi SSH cleanly with 0 failed of 27
  `portal-state` checks, 0 `pwm-fan` thermal-zone bindings, `gpuss-0-thermal`
  bound to `devfreq-3d00000.gpu`, CPU 90/95/110 C trips preserved, and
  `odin2-portal-hardware` reporting `fan_owner: "helper"`. Auto, Manual and Max
  fan modes were confirmed physically on the device.
- Install: written as `/boot/KERNEL.new`, verified after dropping caches,
  renamed over `/boot/KERNEL` (`KERNEL.v3`, `KERNEL.bak` and `RECOVERY.img`
  unchanged). Normal internal UFS reboot passed 27 of 27 `portal-state` checks
  with `fan_owner: "helper"`, `fan_mode: "max"`, PWM 255 and 6367 RPM.
- Rollback: `fastboot boot` the saved `818aa6e2…` image, then write as
  `KERNEL.new`, verify and rename over `/boot/KERNEL`.

### Hexagon NPU DMA-BUF heap and CMA kernel update (2026-12-07)

Done with the device owner's go-ahead and USB connected.

`/boot/KERNEL` is now `7.4.0-rc4-npu-ll-portal-clean+`, built from the same
`TechLuddite/linux` branch `portal/v7.4-rc4-clean-q6apm-v8-fan` (`901f3ffb03ec`)
with five explicit config changes in `native/kernel/portal-7.4-rc4.config`
(`4b74145f…`): `CONFIG_LOCALVERSION="-npu-ll-portal-clean"`,
`CONFIG_DMABUF_HEAPS=y`, `CONFIG_DMABUF_HEAPS_SYSTEM=y`,
`CONFIG_DMABUF_HEAPS_CMA=y`, and `CONFIG_CMA_SIZE_MBYTES=128` (plus derived
`CONFIG_TEE_DMABUF_HEAPS=y` and `CONFIG_OPTEE_STATIC_PROTMEM_POOL=y`). Boot
image SHA256 is
`5b444e0ac0c852f37871226eb7200dff1bbf8df91e00934c37fb68934ad51214`.

- Packing: `Image` (`5d9d7ac6…`), `Image.gz` (`b9e8ee0f…`), unchanged H8 Portal
  DTB `qcs8550-ayntec-odin2portal.dtb` (`8d61c6c5…`), unchanged ramdisk
  (`b37bddca…`), and unchanged command line.
- Modules: 327 modules installed in
  `/usr/lib/modules/7.4.0-rc4-npu-ll-portal-clean+` (`depmod` run), keeping
  `/usr/lib/modules/7.4.0-rc4-ll-portal-clean+` and older trees intact for
  rollback.
- Rootfs additions: `/etc/udev/rules.d/70-qualcomm-hexagon-npu.rules`
  (desktop user `uaccess` on `/dev/fastrpc-cdsp` and `/dev/dma_heap/system`,
  matching `omacom/omarchy#21464`) and `odin-zram-swap.service` (8 GiB `zstd`
  zram swap via `/usr/local/bin/odin-zram-swap`, `vm.swappiness=100`,
  `vm.page-cluster=0`).
- RAM boot first: `fastboot boot` booted cleanly with `/dev/dma_heap/system`
  and `/dev/fastrpc-cdsp` accessible to the desktop user, `CmaTotal: 131072 kB`,
  and full-model `Qwen3.5-4B-Q4_0` running on Hexagon v73 `HTP0`.
- Install: written as `/boot/KERNEL.new`, verified after dropping caches,
  renamed over `/boot/KERNEL`, and updated `reference.json`. Normal internal
  UFS reboot passed 27 of 27 user and 26 of 26 root `portal-state` checks, with
  8 GiB `zstd` zram active and back-to-back zero-crash `HTP0` runs verified.
- Rollback: `fastboot boot` the saved `0ecb2fa2…` (`7.4.0-rc4-ll-portal-clean+`)
  image, then write as `KERNEL.new`, verify and rename over `/boot/KERNEL`.

### Root filesystem Btrfs migration and Snapper setup (2026-12-11)

Done with the device owner's go-ahead and USB connected.

`/dev/sda18` (`PARTLABEL=OMARCHY_ROOT`, `LABEL=OMARCHY_ROOT`, new Btrfs UUID
`ed17983d-7f31-4160-9f44-49191b2089a1`) was converted in place from `ext4` to
Btrfs with Omarchy's standard subvolume layout (`/@`, `/@home`, `/@pkg`,
`/@log`, plus `@/.snapshots` for Snapper) mounted with
`rw,noatime,compress=zstd:1,ssd,space_cache=v2`. `/boot/KERNEL` is now
`KERNEL.7.4-rc4-npu-ll-btrfs.img` (SHA256
`4d45131b72157a644284859547f947d2947799ff4850dd3e70bd6ab12173cb75`), packing
the unchanged `7.4.0-rc4-npu-ll-portal-clean+` `Image.gz-dtb` (`cc6bfc11…`,
which already has `CONFIG_BTRFS_FS=y` and `CONFIG_BTRFS_FS_POSIX_ACL=y`) and
command line with an updated ramdisk `/init` and `7.4-rc4` remoteproc modules
for `/bootstrap-init`.

- Ramdisk `/init`: mounts `OMARCHY_ROOT` trying `rootflags=` from
  `/proc/cmdline` if present, then Btrfs `subvol=/@` with
  `rw,noatime,compress=zstd:1,ssd,space_cache=v2`, then flat Btrfs, then
  `ext4` fallback, before falling back to `/bootstrap-init` USB recovery.
- Pre-conversion safety: verified off-device copies of `/boot/KERNEL`
  (`5b444e0a…`) and `/boot/RECOVERY.img` (`12912504…`), archived older update
  banks off-device with SHA256 readback, and verified an encrypted off-device
  `zstd` archive of the OS, `/home`, ROMs, Steam `compatdata`, projects, and
  AI models before modifying `/dev/sda18`.
- RAM-boot tests first: `fastboot boot` of `KERNEL.7.4-rc4-npu-ll-btrfs.img`
  (`4d45131b…`) booted cleanly against the untouched `ext4` root with zero
  failed units; `fastboot boot` of the companion RAM-only
  `RECOVERY.7.4-rc4-btrfs.img` (`a79aeab6…`, bundling `btrfs-progs 7.3` and
  `e2fsprogs 1.47.4` under `/opt/btrfs-tools`) reached pinned USB SSH at
  `192.168.77.2` with `/dev/sda18` unmounted.
- Conversion and layout: ran `e2fsck -f -y /dev/sda18` (`1,585,269` files,
  exit `0`) and `btrfs-convert -L /dev/sda18` (`free-space-tree`,
  `block-group-tree`, CRC32C data checksums, `xattr` preserved), created
  `/@`, `/@home`, `/@pkg`, and `/@log` via top-level snapshots and pruning,
  and updated `/etc/fstab` (backing up the prior `ext4` table to
  `/etc/fstab.pre-btrfs-ext4`).
- Boot and post-conversion checks: wrote `4d45131b…` as `/boot/KERNEL.new`,
  verified SHA256 after `drop_caches`, renamed over `/boot/KERNEL`
  (`KERNEL.v3`, `KERNEL.bak`, and `RECOVERY.img` unchanged), and booted
  normally from internal UFS into Btrfs in 28 s with zero failed system or
  user units, `voxtype.service`, `odin-controls.service`,
  `odin-llama-router.service`, `odin2-portal-hardware.service`, ROMs, and
  Steam payloads intact. Deleted `ext2_saved` after boot verification and ran
  `btrfs balance start -dusage=25 -musage=50 /` (885 chunks compacted,
  `461.5 GiB` free / `402.6 GiB` unallocated).
- Snapper: installed `snapper 0.13.2-2` through the reviewed Portal update
  launcher (`apply-update.py` under `systemd-run`), configured `/etc/snapper/configs/root`
  from `/usr/share/omarchy/default/snapper/root` (`NUMBER_LIMIT="5"`,
  `TIMELINE_CREATE="no"`, `snapper-cleanup.timer` enabled), and created
  baseline snapshot `#1` (`@/.snapshots/1/snapshot`).
- Rollback: to boot a specific Snapper snapshot from a PC over USB without
  writing `/boot`, pack or pass `rootflags=subvol=/@/.snapshots/<N>/snapshot`
  on the command line with `fastboot boot`; for offline filesystem repair,
  `fastboot boot` the saved `RECOVERY.7.4-rc4-btrfs.img` (`a79aeab6…`).

## Omaboot boot manager install, 2026-12-15

Done with the device owner's go-ahead after full RAM-boot verification over USB.

Omaboot (`TechLuddite/omaboot`, commit `2880b36`, static `aarch64-unknown-linux-musl`
Rust PID 1 boot manager) was overlaid onto `KERNEL.7.4-rc4-npu-ll-btrfs.img`
(`4d45131b…`) preserving the unchanged `7.4.0-rc4-npu-ll-portal-clean+` kernel,
DTB, BusyBox, and `/bootstrap-init` USB recovery, and bundling `overlay.ko` from
`/usr/lib/modules/7.4.0-rc4-npu-ll-portal-clean+/kernel/fs/overlayfs/` so
read-only Snapper snapshots boot with a writable RAM `overlayfs` upper layer.

- RAM-boot verification before writing `/boot`:
  - Normal `/@` boot: verified live on the 1080x1920 OLED (`stride=4352`,
    `Deg90` landscape rotation to logical 1920x1080, 20 ms frame present),
    D-pad up/down menu navigation and `A`-button selection on `AYN Odin2 Gamepad`
    physically confirmed by the device owner, and `switch_root` into `/@`.
  - Read-only Snapper snapshot `#1` boot: verified `finit_module` load of
    `/lib/modules/overlay.ko` (170 ms), `overlayfs` mount over read-only
    `/@/.snapshots/1/snapshot` with RAM `tmpfs` upperdir, RAM `/etc/fstab` root
    entry comment-out, `systemctl is-system-running` reporting `running` (zero
    failed units), and writable `/` probe without modifying the on-disk snapshot.
  - USB RAM recovery boot (`omaboot.recovery=1`): verified handoff to
    `/bootstrap-init` and SSH access on `192.168.77.2`.
- Internal UFS install: staged `OMABOOT.7.4-rc4-npu-ll-btrfs.img` (`93,347,840`
  bytes, SHA256 `14942984c50b239bf8d5da0cdcd9438e6a7b85d87e829274b10cc6efe369f8ee`,
  `omaboot.timeout=3 omaboot.rotate=90`) to `/boot/KERNEL.new`, verified readback
  SHA256, renamed the previous `/boot/KERNEL` (`4d45131b…`) to
  `/boot/KERNEL.pre-omaboot`, renamed `/boot/KERNEL.new` to `/boot/KERNEL`, and
  recorded the manifest under `~/.local/state/omaboot-install/20261215T2023Z/`.
  `/boot` has `62 MiB` free while `KERNEL.pre-omaboot` is kept (remove
  `KERNEL.pre-omaboot` before staging a future `KERNEL.new`).
- Post-install internal reboot: booted from internal UFS through Omaboot's 3 s
  countdown (`/run/omaboot/boot.log` preserved across `switch_root`) into `/@`
  with `systemctl is-system-running` = `running`.
- Quiet auto-themed update (later on 2026-12-15, `TechLuddite/omaboot` commit
  `47230bd`): added direct Btrfs `/@home` `colors.toml` theme loading, centered
  handoff splash held across `switch_root` in `KD_GRAPHICS` with full
  `/dev/console` suppression on quiet boots, `--quiet-boot` (`quiet loglevel=0
  logo.nologo vt.global_cursor_default=0 rd.udev.log_level=3
  systemd.show_status=false splash`), a matching `omaboot` Plymouth theme
  (`/usr/share/plymouth/themes/omaboot/`, `ImageDir=/var/lib/omaboot-plymouth`,
  updated passwordless by `~/.config/omarchy/hooks/theme-set.d/80-omaboot-theme.sh`),
  `/usr/local/libexec/omaboot-plymouth-handoff` (non-master `/dev/dri/card0`
  hold across `plymouth quit --retain-splash` -> `Hyprland` to prevent
  `drm_lastclose`), and silent `getty@tty1` autologin (`--skip-login --noissue
  --nonewline`, `~/.hushlogin`). Verified live `tokyo-night` theme discovery and
  `running` systemd state; installed `674fff20…689d` as `/boot/KERNEL` (`151 MiB`
  free on `/boot`, prior image preserved off-device at `4d45131b…`).
- Public `v0.1.0` release (2026-12-15, `TechLuddite/omaboot` commit `e757e16`,
  tag `v0.1.0`): published with CI, public-tree audit, rendered screenshots,
  and static `x86_64` and `aarch64` musl release binaries. Confirmed on-camera
  over two consecutive internal reboots (`matte-black` to `ethereal`) that
  shutdown splash, Omaboot menu, Plymouth boot splash, and desktop transition
  all match the active theme with zero console lines.

## Linux input async RCU detach kernel update, 2026-12-30 (C047)

Done with the device owner's go-ahead.

`/boot/KERNEL` is now `7.4.0-rc4-npu-ll-portal-clean+` (`#2 SMP PREEMPT Wed Dec 30 12:26:11 PST 2026`), SHA256
`65c2e3e17216a84f30a376003819afae0f01bcb81261b4b33f1bc2ddaf338cbd`, carrying the
exact 4-patch [C047](upstream-prs/047-kernel-input-async-rcu-detach.md)
`linux-input` async RCU detach series (`input.c` `dev->event_lock`, `evdev.c`
`kvfree_rcu()`, `joydev.c` `kfree_rcu()`, `mousedev.c` `kfree_rcu()`) on top of
`portal/v7.4-rc4-clean-q6apm-v8-fan` (`901f3ffb03ec`).

- Packing: incremental native `aarch64` build on the Portal (`W=1` zero
  warnings on `input.o`, `evdev.o`, `joydev.o`; `Image` SHA256 `42b6e007…468b`),
  `gzip -n -9` with the exact unchanged 138,862-byte H8 Portal DTB, unchanged
  quiet auto-themed Omaboot ramdisk (`b83e9f25…e6be`), and unchanged header v0
  command line. Byte-for-byte repack identity of the stock `674fff20…689d`
  image was verified before packing. Off-device copies of the stock
  (`674fff20…689d`), earlier v1 `call_rcu()` draft (`b0e6a32b…8a0a9`, RAM-boot
  tested over USB earlier the same day), and final `kvfree_rcu()`
  (`65c2e3e1…38cbd`) images are archived outside the repository.
- Install and boot: staged as `/boot/KERNEL.new`, `sync` and `drop_caches`
  readback SHA256 verified before atomic rename over `/boot/KERNEL` (manifest
  recorded under `~/.local/state/kernel-input-rcu/20261230T203116Z/`). Normal
  internal UFS reboot reached Wi-Fi SSH cleanly with `systemctl
  is-system-running = running`, `0` failed system or user units, all Portal
  services (`odin-controls`, `odin2-portal-hardware`, `voxtype`, `pipewire`,
  `odin-zram-swap`) active, and zero kernel warnings or errors.
- Live SM8550 hardware verification: `strace` 36x `close(/dev/input/*)` dropped
  from `874.73 ms` (max `67.77 ms`) to `0.57 ms` (max `0.03 ms`),
  `SDL_Init(GAMECONTROLLER | HAPTIC)` median dropped from `973.72 ms` to
  `62.39 ms`, cold `Proton Experimental (ARM64)` launch improved by `-1.0 to
  -1.1 s`, and cold bare ARM64 Wine launch improved by `-0.9 to -1.36 s`.
- Rollback: write the off-device stock `OMABOOT.7.4-rc4-npu-ll-btrfs-themed.img`
  (`674fff20…689d`) to `/boot/KERNEL.new`, verify after `drop_caches`, rename
  over `/boot/KERNEL` and reboot (or `fastboot boot` over USB).
