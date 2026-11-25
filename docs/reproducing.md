# Reproducing the installation with an AI agent

This page is for a person who owns an AYN Odin 2 Portal and wants their own
coding agent to repeat this installation from the repository. There is no
installer. The repository holds the scripts that were run, the order they
were run in and the results. Some steps were done by hand and not recorded,
and the agent has to derive them. This page says which.

The installation was done once, on one 1 TB Portal. Nobody has repeated it on
a second device.

## Before the agent starts

Have the agent read these, in this order:

1. [README.md](../README.md), section "Read this first". Installation removes
   Android, and restoring the captured image has never been tested.
2. [AGENTS.md](../AGENTS.md). Its device safety rules apply to your agent too:
   every reboot, flash or boot change needs your go-ahead for that action.
3. [prerequisites.md](prerequisites.md) for the tools and downloads the
   scripts expect.
4. [bring-up.md](bring-up.md), the phase-by-phase guide.
5. [boot-recovery.md](boot-recovery.md), for the boot failures already met and
   how each was repaired.
6. [hardware.md](hardware.md), for what to expect to work afterwards.

## Order

The guide's phase numbers are not the execution order, because the RAM
installer needs tools from the built root filesystem.

| Step | Phase in the guide | Writes to the device |
| --- | --- | --- |
| 1 | 1, inspect | no |
| 2 | 2, capture and verify the base image | no |
| 3 | 6, build the root filesystem | no |
| 4 | 4, build the RAM installer and stage the tools | no |
| 5 | 7, build the boot, vbmeta and ESP images | no |
| 6 | 3, write the bootloader | yes |
| 7 | 4, boot the RAM installer with `fastboot boot` | no, RAM only |
| 8 | 5, partition, then format and copy the root filesystem | yes, destroys `userdata` |
| 9 | 7, write the ESP and vbmeta, boot, mark the slot successful | yes |
| 10 | 8, retire Android | yes |
| 11 | Portal integration installers from the README | yes |
| 12 | Mainline kernel, [native/kernel/README.md](../native/kernel/README.md) | yes |
| 13 | Agent skill, [native/skill/README.md](../native/skill/README.md) | yes, one directory under `/usr/local/share` and links in the user's skill directories |

Steps 1 to 5 are safe to run and repeat. Stop for a human decision before
each of steps 6, 8, 9, 10 and 12.

## Values tied to the reference device

These scripts check constants from the 1 TB reference Portal and stop when
your device differs. That is intended. Do not delete a check to get past it.
Read the value from your device, confirm it is the same kind of thing, and
change the constant with the reason written beside it.

| File | Constant | Meaning |
| --- | --- | --- |
| `native/one-time/partition-internal.sh` | `1973878784` | Size of `sda` in 4096-byte sectors on the 1 TB model |
| `native/one-time/partition-internal.sh` | `15662328`, `1958216416` | Start and size of `sda17`, the `userdata` partition |
| `native/one-time/retire-android.py` | `1973878784`, `5679575040`, `1386615` | `sda` size and the Android `super` partition geometry |
| `native/one-time/retire-android.py` | `BOOT_SHA`, `ABL_SHA`, `ORIGINAL_ABL_B` | Digests of the native boot image, ROCKNIX ABL 1.1.8 and this device's original `abl_b` |
| `scripts/build-esp-recovery.py` | Two digests | The native boot image and the RAM installer image built on the reference host |
| `scripts/build-bootstrap.py` | Two digests | The ROCKNIX 20261001 kernel `Image` and Portal device tree |
| `scripts/backup-base.py` | One digest | The EDL programmer |
| `native/skill/this-device/reference.json` | Kernel release and five digests | The kernel, UCM profile and ESP images of the reference Portal. `portal-state` reports a difference as a note and does not fail on it. Replace the values with your own after step 12 |

Likely on other storage sizes: only the `sda` size and the `userdata` size
differ, and the 16 partitions before `userdata` are laid out the same. This
is not confirmed on any other device. The boot image and RAM installer
digests will differ on any rebuild, because your SSH keys are inside them.
`ORIGINAL_ABL_B` may differ with the Android firmware version your device
shipped with.

## Steps that were done by hand and not recorded

The agent has to work these out, propose the exact commands and let you
approve them. The guide states the result each one must produce.

| Step | What is missing | Required result |
| --- | --- | --- |
| Capture | How `private/base-backup/storage-map.json` was produced | The sector size and, for each of the six LUNs, its size and every partition's name, offset and size. `backup-base.py` computes its read plan from it |
| Bootloader | The fastboot command lines | ROCKNIX ABL 1.1.8 in `abl_a`, the originals of `abl_a`, `init_boot_a` and `dtbo_a` saved off the device first, `init_boot_a` and `dtbo_a` cleared, slot A active |
| Root filesystem | The format and copy commands | A FAT32 ESP with 4096-byte sectors on `sda17`, ext4 `OMARCHY_ROOT` on `sda18`, the root tree copied with numeric owners, ACLs and extended attributes |
| Root filesystem | Where the kernel modules, firmware and audio routes were copied from | See "Files placed by hand" in [bring-up.md](bring-up.md#files-placed-by-hand) |
| Archived builder | The container command line | Not needed if `native/rootfs/build.sh` is used |
| Mainline kernel | The image packing commands | [native/kernel/README.md](../native/kernel/README.md) gives the method and a self-check |

## Where the agent must stop

- Before any command that writes to the device. Show the command, the target
  partition and the rollback.
- When a script's device check fails.
- When a digest does not match.
- Before running a third-party download. Review it first.
- When the device does not come back after a reboot. Go to
  [boot-recovery.md](boot-recovery.md) instead of retrying.

## Known weak points

- The root filesystem builder in the repository, `native/rootfs/build.sh`,
  has produced an image but that image has never been installed on hardware.
  [rootfs-builder.md](rootfs-builder.md) lists seven open questions, and one
  of them (Q4) says an image from it must not go on hardware until an
  upstream Omarchy change lands.
- `native/rootfs/build.sh` needs an aarch64 Linux host and does not run under
  qemu user emulation. The reference Portal itself was the build host. A
  person starting from Android needs another aarch64 Linux machine or a full
  aarch64 virtual machine for it, and neither has been tried here.
- The builder that made the reference Portal is archived. It installed a
  mobile shell that was later retired, so it does not reproduce the current
  system either.
- The Portal integration installers were each run on the live device and
  never in sequence on a fresh install.
- Restoring the base image is untested. Treat the installation as one-way.
- The `this-device` skill was installed on the reference Portal only. Its
  sheets describe that unit after step 12. On a device that still runs the
  ROCKNIX kernel, `portal-state` fails its mainline userspace check, and the
  kernel release in `boot-kernel.md` is not the running one.
