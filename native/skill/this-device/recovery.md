# Recovery and rollback

Read this before a risky change, so the way back is known first, and when
something already went wrong. The root filesystem is Btrfs (`/@`, `/@home`,
`/@pkg`, `/@log`) with `snapper -c root` enabled on `/@` (`NUMBER_LIMIT=5`,
`TIMELINE_CREATE=no`), and Omaboot in `/boot/KERNEL` provides an on-device
boot menu (`3 s` countdown) to pick any read-only snapshot (mounted writable in
RAM via `overlayfs`), an alternate ESP kernel image, or USB RAM recovery
(`192.168.77.2`). For routine edits, rollback still means restoring the
specific files that were changed; snapshots provide a system-level backstop.

## Order of preference

1. Undo the change from the backup taken before it
   (`~/.local/state/<task>/<UTC stamp>/`).
2. Restart the one affected service.
3. Stop and tell the person. Do not escalate to a wider reset
   (`omarchy refresh`, `omarchy reinstall`, a package reinstall) to fix a
   narrow fault.

## Where backups are

| What | Where |
| --- | --- |
| Files changed by a task | `~/.local/state/<task>/<UTC stamp>/` |
| Earlier shell plugin versions | `~/.local/state/odin-ui/deployments/`, `~/.local/state/odin2-portal-hardware/deployments/`, `~/.local/state/bugs-deploy/` |
| Files moved aside by the Bugs installer | `~/.local/state/bugs-install/backup/` |
| Voxtype configuration before the last package update | `~/.local/state/voxtype-update/` |
| System and user archives of the last reviewed update | `/var/lib/odin-portal-update/<UTC stamp>/` (root) |
| Private recovery copies | `/recovery/base`, `/recovery/native` (root). Do not modify |
| Boot images | `/boot/KERNEL.pre-omaboot`, `/boot/KERNEL.v3`, `/boot/KERNEL.bak`, `/boot/RECOVERY.img` (root) |

Never restore `HOME`, documents, game data, `/boot` or `/recovery` as part of
a system rollback. Never copy a whole old backup over current settings.

## The desktop or shell is broken, the system still runs

- Shell: `omarchy restart shell`. If a plugin change caused it, remove that
  plugin's id from `plugins` in `~/.config/omarchy/shell.json`, or point the
  plugin back at its previous directory, then reload.
- Hyprland: `hyprctl reload`, then `hyprctl configerrors`. Restore the edited
  file from its backup.
- Controls stuck in the wrong mode:
  `~/.config/omarchy/plugins/co.klair.controller-control/bin/controller-control mode os`
  or `mode game`, then `systemctl --user restart odin-controls.service`.
- Dictation: `systemctl --user restart voxtype.service` and read
  `journalctl --user -u voxtype.service -n 50`.

SSH is the fallback when the screen is unusable. It works only where the
person has set it up.

## The device does not boot

An agent on the device cannot act here. This is what to tell the person, and
what an agent on a connected PC does.

1. Enter the bootloader. From a running system:
   `systemctl reboot --reboot-argument=bootloader`.
2. From the PC, RAM-boot a known image without writing anything:
   `fastboot boot <copy of a working KERNEL image>`. The previous kernel's
   module tree is still under `/usr/lib/modules`, so the previous image boots
   to a working system.
3. Once that system runs: write the image as `/boot/KERNEL.new`, drop caches,
   verify its SHA256, rename it over `/boot/KERNEL`, reboot.
4. If no kernel boots the installed root, RAM-boot the recovery image
   (`RECOVERY.img`, SHA256 `12912504…a259`, also kept on the PC). It starts
   USB networking and SSH without mounting the installed system. Read the
   installed journal from there before choosing a repair.

Known causes from this project's record, to check before guessing:

- The ESP must be FAT32 with 4096-byte sectors. A 512-byte image mounts on a
  PC and fails on the device with `logical sector size too small for device`,
  which stops the boot at `/boot`.
- The bootloader rejects images (`Failed to load/authenticate boot image`)
  when `vbmeta_a` still holds stock Android metadata. The reference unit has
  an empty native vbmeta with flags 3 in slot A. Slot B is stock and
  untested.
- Do not write an assumed Android `misc` boot-control structure to fix slot
  flags.

The full record is `docs/boot-recovery.md` in the project repository.
Restoring a whole system tree offline is `native/restore-system-offline.sh`
with the procedure in `native/portal-update/README.md`.

## Not tested

Slot B boot, restoring the base image, and a cross-built kernel are not
tested in this project. Do not present any of them as a fallback.
