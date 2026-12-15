# Boot chain and kernel

Read this before anything that touches `/boot`, the kernel, modules, the
device tree or the bootloader. Every step that changes the boot chain needs
the person's go-ahead for that step.

## How this device boots

1. The ROCKNIX ABL bootloader (1.1.8 on the reference unit, slot A active)
   reads the ESP, partition `sda17`, FAT32 with 4096-byte sectors, mounted at
   `/boot` and readable by root only.
2. It loads the file `KERNEL`: an Android boot image, header version 0, that
   holds the gzip-compressed kernel with the device tree appended, a ramdisk
   and the command line.
3. The ramdisk runs Omaboot (`quiet loglevel=0 logo.nologo vt.global_cursor_default=0 rd.udev.log_level=3 systemd.show_status=false splash omaboot.timeout=3 omaboot.rotate=90`),
   which reads the active Omarchy `colors.toml` directly from Btrfs `/@home`
   and renders a theme-matched framebuffer menu navigable via gamepad D-pad/A
   or hardware volume/power keys. By default it paints a matching handoff
   splash, mounts the Btrfs root (`sda18`) at `subvol=/@` (`compress=zstd:1`),
   and calls `switch_root` into the matching `omaboot` Plymouth theme (kept
   synced via `~/.config/omarchy/hooks/theme-set.d/80-omaboot-theme.sh` into
   `/var/lib/omaboot-plymouth/`). It can also boot any read-only Snapper
   snapshot via writable RAM `overlayfs` (`overlay.ko` bundled in the
   initramfs), `kexec` an alternate ESP kernel image, or enter USB RAM recovery
   (`192.168.77.2`). Boot logs persist across `switch_root` at
   `/run/omaboot/boot.log`.

There is no Limine, no UKI, no `mkinitcpio` and no kernel package. The
commands `omarchy kernel`, `limine-update`, `limine-snapper-sync` and
`mkinitcpio -P` have nothing to act on. Do not install the packages that
provide them.

## Files on the ESP (reference unit, read 2026-12-15)

| File | Contents | SHA256 |
| --- | --- | --- |
| `KERNEL` | Mainline `7.4.0-rc4-npu-ll-portal-clean+` with quiet auto-themed Omaboot (`omaboot.timeout=3 omaboot.rotate=90`, `overlay.ko`) | `532b88cb3b3cceac6ca540ee548f7b860cd10a5a811f67b12f8d44d199e54082` |
| `KERNEL.v3` | ROCKNIX 7.2.0 with the microphone route | `3c6b2569a964ec8c04b5bc96950df3921d58b016b77d40fd72fa597c10986763` |
| `KERNEL.bak` | Earlier ROCKNIX 7.2.0 baseline | `e8b2e3cb289c7db5ef6a430bcb598c78a0b3ea685566138e6fbc7af641409f07` |
| `RECOVERY.img` | RAM installer and recovery image | `129125049bba685380ced3c186c2f75eb8942954c7f09c9b18646f1875d1a259` |

Another unit, or this one after a kernel change, has other hashes for
`KERNEL`. `portal-state`, run with root, prints the live ones and marks each
as matching or differing from the reference values in `reference.json`.

The ESP is 511 MiB with `151 MiB` free. That space is needed to stage a new
image as `KERNEL.new`. Do not leave extra images on it.

## Kernel

- Release `7.4.0-rc4-npu-ll-portal-clean+`, built from `TechLuddite/linux`, branch
  `portal/v7.4-rc4-clean-q6apm-v8-fan`, commit `901f3ffb03ec`.
- Modules in `/usr/lib/modules/<release>`. The older trees
  (`7.4.0-rc4-ll-portal-clean+`, `7.4.0-rc1-ll-portal-clean+`,
  `7.4.0-rc1-portal-clean+`, `7.4.0-rc1-portal+`, `7.2.0`) are kept for
  rollback. Do not delete them to save space.
- Command line on the reference unit:
  `rdinit=/init console=tty0 panic=30 clk_ignore_unused pd_ignore_unused allow_mismatched_32bit_el0 fw_devlink.strict=1 pcie_ports=compat irqaffinity=0-2 mem_sleep_default=s2idle quiet loglevel=0 logo.nologo vt.global_cursor_default=0 rd.udev.log_level=3 systemd.show_status=false splash omaboot.timeout=3 omaboot.rotate=90`
- Sleep is s2idle. Deep sleep is not available.
- Mainline-only userspace: the firmware link
  `/usr/lib/firmware/qcom/sm8550/ayntec -> ayn`,
  `/etc/udev/rules.d/61-odin2-gamepad-mainline.rules`,
  `/etc/udev/rules.d/62-odin2-tsens-no-wake.rules`,
  `/etc/udev/rules.d/70-qualcomm-hexagon-npu.rules`,
  `odin-zram-swap.service`, and the drop-in
  `/etc/systemd/system/odin-rear-paddles.service.d/10-skip-mainline-clean.conf`.
  They are inert on the 7.2.0 kernel. Leave them in place.

## Installing a kernel

The build and packing procedure is `native/kernel/README.md` in the project
repository. The install sequence, as recorded on 2026-11-23:

1. Copy the module tree to `/usr/lib/modules/<release>` and run
   `depmod <release>`.
2. Keep a copy of the current `/boot/KERNEL` on another machine.
3. Test from RAM first: `systemctl reboot --reboot-argument=bootloader`, then
   from a PC over USB `fastboot boot <image>`. Nothing is written. A normal
   reboot returns to the installed kernel.
4. Only after the RAM boot works: copy the image to `/boot/KERNEL.new`, drop
   caches, verify its SHA256, then `mv /boot/KERNEL.new /boot/KERNEL`.
5. Reboot and check for failed units, kernel warnings and the hardware list
   in `portal-state`.

Steps 3 to 5 need a PC with `fastboot` connected by USB. `fastboot` is not
installed on the device. An agent running on the device cannot do step 3 by
itself, and must not skip it.

## Audio route

The onboard microphone works through the kernel's device tree route (codec
DMIC3 into SWR_MIC7) together with the installed UCM profile
`/usr/share/alsa/ucm2/AYN/Odin2/HiFi.conf` (SHA256 `501d382a…25f8` on the
reference unit). An `alsa-ucm-conf` update can replace that file. After any
audio package change, compare the hash, and restart the user's audio services
after restoring it.
