# Building and installing the Portal kernel

This directory holds what is needed to rebuild the kernel the reference Portal
runs: mainline Linux 7.4-rc4 with the carried Portal patches. The dated record
of each build is in [docs/mainline-kernel.md](../../docs/mainline-kernel.md),
and the installed images and rollback are in
[docs/boot-recovery.md](../../docs/boot-recovery.md).

| File | Purpose |
| --- | --- |
| `portal-7.4-rc4.config` | The running kernel's configuration, SHA256 `4b74145f82e01878d05c5565d3b1fbe61c8c25778336d5962f81506913c3feeb`. It equals `/proc/config.gz` on the reference Portal (read 2026-12-07). Enables `CONFIG_DMABUF_HEAPS=y`, `CONFIG_DMABUF_HEAPS_SYSTEM=y`, `CONFIG_DMABUF_HEAPS_CMA=y`, and `CONFIG_CMA_SIZE_MBYTES=128` for Hexagon v73 CDSP offload. |
| `61-odin2-gamepad-mainline.rules` | udev rule that tags the mainline gamepad as a joystick. Install to `/etc/udev/rules.d/`. |
| `70-qualcomm-hexagon-npu.rules` | udev rule granting active desktop user `uaccess` to `/dev/fastrpc-cdsp` and `/dev/dma_heap/system` (matches upstream `omacom/omarchy#21464`). Install to `/etc/udev/rules.d/`. |
| `10-skip-mainline-clean.conf` | Drop-in that stops the userspace paddle bridge on this kernel. Install to `/etc/systemd/system/odin-rear-paddles.service.d/`. |

## What is tested and what is not

Every recorded build ran natively on a Portal that already ran Linux. A
cross-build from another machine has not been done in this project. The
install guide therefore brings the Portal up on the ROCKNIX 7.2 kernel first
([docs/bring-up.md](../../docs/bring-up.md)), and the mainline kernel is built
and installed from that running system. Building mainline on a host and using
it for the first boot is possible in principle and untested here.

## Source

Repository `TechLuddite/linux`, branch `portal/v7.4-rc4-clean-q6apm-v8-fan`,
commit `901f3ffb03ec`. It is `v7.4-rc4` plus the carried commits described in
the mainline kernel record (including the H8 Portal DTB fan detachment).

## Build (rebuilt 2026-12-07 on the same flow as 2026-11-23)

On the Portal, as the desktop user. `gcc (GCC) 16.1.1 20260430` was the
compiler. The build needs `bc`, which is not a package on the Portal, so a
`bc` binary must be on `PATH`.

```sh
git clone --branch portal/v7.4-rc4-clean-q6apm-v8-fan --depth 1 \
  https://github.com/TechLuddite/linux.git ~/Projects/linux-rc4
cd ~/Projects/linux-rc4
git rev-parse --verify 901f3ffb03ec
mkdir -p ~/.cache/k74/rc4-build
cp /path/to/omarchy-odin2-portal/native/kernel/portal-7.4-rc4.config ~/.cache/k74/rc4-build/.config
make O=~/.cache/k74/rc4-build olddefconfig
make O=~/.cache/k74/rc4-build -j8 Image modules dtbs
make O=~/.cache/k74/rc4-build INSTALL_MOD_PATH=~/.cache/k74/modroot-rc4 modules_install
```

The `make` lines for `olddefconfig` and `Image modules dtbs` are the recorded
ones. The clone and `modules_install` lines are written for this page: the
recorded build used a Git worktree of an existing clone, and the module
install command was not kept. Results to compare:

- Release name `7.4.0-rc4-npu-ll-portal-clean+` (matches `*-portal-clean+` in `10-skip-mainline-clean.conf`).
- `arch/arm64/boot/Image` had SHA256 `5d9d7ac6…` and the device tree
  `arch/arm64/boot/dts/qcom/qcs8550-ayntec-odin2portal.dtb` had `8d61c6c5…`
  (unchanged H8 fan-control DTB).
  A different compiler version changes the `Image` hash.
- 327 modules.

## Pack the boot image

The bootloader loads an Android boot image, header version 0, from the file
`KERNEL` on the ESP. The parts are:

1. `gzip -n -9` of `Image`, with the device tree appended to the compressed
   file (`cat Image.gz qcs8550-ayntec-odin2portal.dtb > Image.gz-dtb`).
2. The ramdisk of the installed image, unchanged (SHA256 `b37bddca…`). Unpack
   it from the current `/boot/KERNEL` with `unpack_bootimg` from android-tools.
3. The command line of the installed image. On the reference Portal
   `/proc/cmdline` reads:
   `rdinit=/init console=tty0 loglevel=4 panic=30 clk_ignore_unused pd_ignore_unused allow_mismatched_32bit_el0 fw_devlink.strict=1 pcie_ports=compat irqaffinity=0-2 mem_sleep_default=s2idle`

```sh
mkbootimg.py --kernel Image.gz-dtb --ramdisk ramdisk --cmdline "$CMDLINE" \
  --base 0x0 --kernel_offset 0x8000 --ramdisk_offset 0x1000000 \
  --tags_offset 0x100 --pagesize 4096 --header_version 0 \
  --os_version 13.0.0 --os_patch_level 2026-10 -o KERNEL.new.img
```

These are the arguments `scripts/build-native-boot.py` uses. The packing
commands for the mainline images were run by hand and were not kept as a
script. Check the method before trusting it: unpack the installed image,
repack its own parts, and require the same SHA256 as the original. That check
passed for the two previous images.

## Install

Read [docs/boot-recovery.md](../../docs/boot-recovery.md) first and keep USB
connected.

1. Copy the module tree to `/usr/lib/modules/<release>` and run
   `depmod <release>`. Keep the older trees for rollback.
2. Make sure the mainline rootfs additions are present: the firmware link
   `/usr/lib/firmware/qcom/sm8550/ayntec -> ayn`, the udev rules and drop-in in
   this directory (`61-odin2-gamepad-mainline.rules`,
   `70-qualcomm-hexagon-npu.rules`, `10-skip-mainline-clean.conf`), and
   `native/odin-native-mapper` for the paddle relay.
3. Test from RAM before writing anything:
   `systemctl reboot --reboot-argument=bootloader`, then on the PC
   `fastboot boot KERNEL.new.img`. Nothing is flashed. A normal reboot
   returns to the installed kernel.
4. Install: copy the image to `/boot/KERNEL.new`, drop caches, verify its
   SHA256, then `mv /boot/KERNEL.new /boot/KERNEL` and reboot.
5. Keep a copy of the previous image off the device. The ESP has no room for
   a second mainline image. Rollback is `fastboot boot` of that copy, then the
   same write and rename.

Each of these steps changes the boot chain and needs the device owner's
go-ahead.
