# Root filesystem builder rework (backlog R1)

The former Docker builder (a `Dockerfile`, `build-rootfs.sh` and
`configure-rootfs.sh`) installed Omarchy v4.0.3 from a source tarball
with omarchy-mobile's patches and overlay, so a fresh image came up in the
mobile shell the Portal retired on 2026-10-19. On 2026-11-06 the project chose
to rebuild it around the current Omarchy edge runtime and Omarchy's own
image flow. The package set is composed and resolves, and the builder is
`native/rootfs/build.sh`. This document is the plan and the record of what is
verified so far.

## Decision

Install the current `[omarchy]` edge runtime (`omarchy-dev`,
`omarchy-settings-dev`) with Omarchy's own aarch64 package set and its
image-build flow, plus Portal additions. Each build records exactly what it
installed. A fresh install on hardware validates it, as the release requires
anyway (decided 2026-11-06).

The alternatives were freezing the Portal's tested r7083 archives, or only
stripping the mobile shell from the old builder. Both would ship an Omarchy
older than current edge.

## Upstream contract

Omarchy builds aarch64 images this way. The sources are omacom/omarchy-mac-installer
`docs/image-producer.md` (read at `c07e54c213`, 2026-11-06) and omacom/omarchy-iso
`builder/build-root-image.sh` and `builder/aarch64-package-filter.sh` (read at
`45ca723c48`, 2026-11-06), plus the runtime's `install/helpers/image-target.sh`.

1. Install a base system with `omarchy-settings` alone first, so its pacman
   platform guard is in place before any platform package.
2. Write the root-owned manifest `/var/lib/omarchy/image/target` with
   `format=1` and `platform=aarch64`, plus build-identity keys the runtime
   ignores. While it exists, hardware steps are queued for the device's first
   boot.
3. Install the runtime with `omarchy-pkg-defaults aarch64` (the base list, the
   aarch64 list, minus x86-only names).
4. Run `omarchy-apply-system --defer-provisioning --first-install` in the image
   root. The owner account is created on first boot by
   `omarchy-provision-owner.service`, a text form on tty1.
5. Ship **no pacman keyring** (`pacstrap -G`) and an empty `/etc/machine-id`.
   Each device makes its own keyring and machine id at first boot.
6. Record provenance: the hash of every repository database used, and each
   installed package's version and archive hash.

## Verified so far, 2026-11-06

- `omarchy-dev-4.0.0.r7608.g14abc07-1` downloaded from edge has a good
  signature from Omarchy's trusted key `40DFB630FF42BCFFB047046CF0134EE680CAC571`.
  Archive SHA256 `31a72172a70af01730ca10efaa31cbba7c122684b7743b826eea219fddeb8eac`.
- `native/rootfs/compose-packages.sh` composes 178 names: `base`, the runtime,
  Omarchy's aarch64 defaults with upstream's `nvim` and `vi` renames, and
  [`native/rootfs/portal.packages`](../native/rootfs/portal.packages).
- `pacman -Sp` with `--arch aarch64` against copies of the six repository
  databases resolves the full closure: 871 packages, 2.20 GiB, no errors. It
  printed only, installed nothing and did not touch the host's pacman state.
  Database SHA256: omarchy `15aa11d2…`, core `dc25e41a…`, extra `d2255fa7…`,
  alarm `c6a89b81…`, aur `263b04ba…`, moarchy `696e755b…`.
- Compared with the Portal's 973 installed packages, the image leaves out 187.
  Most are apps added later by `native/install-primary-apps.sh` or tools
  outside release scope. The keyrings and `pipewire-alsa` that the Portal
  needs are added in `portal.packages`.

## The builder

```bash
native/rootfs/build.sh [--sync-dbs DIR] [--cache DIR] [--portal-files DIR] OUT
native/rootfs/build.sh --remove OUT
```

It runs as an ordinary user on an aarch64 Linux host, with no Docker,
container, root or emulation (decided 2026-11-06). pacman and
the image's own scripts run in a user namespace that maps root to the caller
and the image's system users to the caller's subordinate ID range. Each chroot
command gets an empty network namespace, so Omarchy's firewall step adds its
ufw test rules there and never to the build host. Host needs: `/etc/subuid`
and `/etc/subgid` entries, `newuidmap` with its `cap_setuid` capability,
`newgidmap` with `cap_setgid`, `pacman`, `bsdtar`, `zstd`, `gpg`, `python3`
and `git`.

Why native aarch64: the first builds ran on an x86 desktop under qemu user
emulation. Omarchy's `config/firewall.sh` runs ufw, ufw runs iptables-nft,
and qemu user mode does not pass the netfilter netlink protocol through
("Failed to initialize nft: Protocol not supported"). Omarchy builds its own
aarch64 images on native arm64 hosts. A Portal is the build host for now.

Steps, in the upstream contract's order:

1. Repository databases: current downloads, or pinned copies with `--sync-dbs`.
   `OUT/sync` keeps the copies, so a later build can reproduce the package set.
2. Trust: the keyring packages' `-trusted` files must list exactly the
   fingerprints in [`native/rootfs/trusted-keys`](../native/rootfs/trusted-keys),
   or the build stops. A build-only keyring is made from them. Every package
   archive and the omarchy database signature are checked against it.
3. `base`, then `omarchy-settings-dev` alone, then the image-target manifest,
   then the composed package set.
4. `omarchy-apply-system --defer-provisioning --first-install` in the image
   root. The build stops if it fails.
5. The first-boot owner form is armed the way `omarchy-system-factory-reset`
   arms it (`/var/lib/omarchy/provisioning/pending` plus the enabled unit).
6. Portal additions: [`native/rootfs/portal-root/`](../native/rootfs/portal-root)
   (fstab, USB maintenance link), the gadget script, masked sleep, the
   `[moarchy]` repository, and any `--portal-files` tree.
7. Finalize as omarchy-iso does: no keyring, empty machine id, no package
   cache, logs reduced to `pacman.log` and `omarchy-install.log`.
8. `PROVENANCE.json`: database hashes, and each package's repository, archive
   and sha256, which must equal its repository database entry. The manifest
   gains `package_set_sha256` and `built`.
9. `rootfs.tar.zst` with numeric owners, ACLs, extended attributes and file
   capabilities, plus `SHA256SUMS`.

Build output is kept outside the repository, never in Git.

## Root filesystem

btrfs, like every Omarchy install (decided 2026-11-06; migrated in place on
the reference Portal on 2026-12-11, see [boot-recovery.md](boot-recovery.md)).
The first build stopped at Omarchy's `config/snapper.sh`, which assumes a btrfs
root with snapper. The Portal kernel has btrfs built in (`CONFIG_BTRFS_FS=y`,
read 2026-11-06).

The layout copies a stock Omarchy desktop install (read 2026-11-06):
`@`, `@home`, `@log` and `@pkg` at the top level, `.snapshots` nested in `@`,
mounted with `compress=zstd:3,ssd,space_cache=v2`.
[`portal-root/etc/fstab`](../native/rootfs/portal-root/etc/fstab) carries it.
`snapper` and `btrfs-progs` come from `portal.packages`. Omarchy lists them for
its installer to add, outside the aarch64 defaults.

`snapper create-config /` needs the mounted btrfs root, which a rootless
build does not have. The builder seeds `/etc/snapper/configs/root` with
Omarchy's own template, the file `config/snapper.sh` installs anyway, so that
step skips the command. The install step then has to:

1. Make the btrfs filesystem on `OMARCHY_ROOT` and create `@`, `@home`, `@log`
   and `@pkg`.
2. Extract `rootfs.tar.zst` into `@`, then move `home/`, `var/log/` and
   `var/cache/pacman/pkg/` contents into their subvolumes.
3. Create `@/.snapshots` as a nested subvolume (mode 0750), as
   `snapper create-config` would.
4. Make the boot image mount `@` (Q5).

Omarchy's factory reset also expects an `@factory` baseline. Whether the
Portal keeps one is open.

## Provision the way we publish

The reference Portal was installed by hand with the retired Docker builder
and has been changed in place since. A published method that was never used
for an install is untested. The plan (2026-11-06) is to reinstall the
reference Portal from this builder's output, so the published method is the
one in use. This does not block publishing the repository
before every part is tested, but release notes must say what has and has not
been installed from the published method.

## First native build, 2026-11-06

Built on the reference Portal from builder `7f7c0fd` with a clean tree:
874 packages, package set `9cfc852e17b15cc197bbc130186d2aa8222e7631cc779a9327d09a0bcc70e74d`
(the same in two consecutive builds), `rootfs.tar.zst` 2.75 GB. Output stays
on the Portal under `~/Builds/`, outside Git. Inspected without hardware:

- All 17 `omarchy-apply-system` steps completed, Snapper and the firewall
  included. 58 hardware steps are queued for first boot (Q4).
- No pacman keyring, an empty machine id, no hostname, no `resolv.conf`.
  `pacman-keyring` and `provisioning/pending` request first-boot setup.
  `omarchy-provision-owner` and `omarchy-provision-hardware` are enabled.
- Owners and modes survive in the archive (`/etc/shadow` `0:0 600`, `sudo`
  setuid root), and so do file capabilities (`newuidmap` `cap_setuid`).
- SDDM is enabled as `display-manager.service` (Q3). ufw is enabled with the
  ufw-docker rules, `docker.socket` is enabled. `sshd` and `bluetooth` are
  not (maintenance SSH is opt-in, Bluetooth is a deferred hardware step).
- Omarchy's own `omarchy-theme-browser` sudoers file is present, so
  `install-theme-passwordless.py` is not needed in the image.
- Found and fixed in the builder: the image's `pacman.conf` followed the
  stable channel although the image was built from edge. The builder now sets
  `OMARCHY_MIRROR=edge` for `omarchy-apply-system`.
- Maintenance SSH, 2026-11-06: `native/install-maintenance-ssh.sh` now adds
  the ufw rules (port 22 on `wlp1s0` and `usb0` only) and a global key-only
  sshd drop-in, since the image ships neither. Tested in a copy of the image's
  `/etc` on the Portal: the rules are saved, and sshd allows no password logins
  for any account.
- **Omarchy's firewall cannot run on the Portal kernel.** ufw needs xtables
  extensions through `CONFIG_NFT_COMPAT`, which the V3 kernel lacks, along
  with `NFT_CT`, `XT_MATCH_COMMENT` and `XT_MATCH_LIMIT` (read 2026-11-06).
  `ufw allow` saves its rule and exits 1, and the firewall would stay inactive
  on hardware. Same kernel gap as Docker's bridge (backlog G3, C010).

## What the new builder drops

- The omarchy-mobile package list, source tarball, patches and `default/`
  overlay, which together install the retired mobile shell.
- `native/fix-qt-color.py`. The packaged runtime on the Portal has passed
  without it since 2026-10-19 (zero altered package files, bar checked).
- Everything personal: the desktop account, its password input, the SSH
  public key, hostname, timezone, getty autologin and the default theme. The
  owner is created at first boot. Maintenance SSH stays a separate opt-in
  installer.
- The local `moarchy-keyring`, `moarchy-keyboard` and `xdg-terminal-exec`
  archives. They now come from the configured repositories.
- `native/install-theme-passwordless.py`. Omarchy's own
  `config/browser-policy.sh` step is expected to cover it. The first build's
  inspection confirms this.

## What stays Portal-specific

- Kernel, modules and firmware, the boot images, ESP and vbmeta. Since
  2026-11-07 the installed kernel is mainline 7.4-rc1, not ROCKNIX. The
  builder has not caught up yet (backlog R7). The
  `scripts/build-native-*.py` builders and `native/repair-esp.py` own these.
- `/etc/fstab` for `OMARCHY_ROOT` (btrfs subvolumes), `OMARCHY_BOOT` and the
  recovery filesystem.
- The USB Ethernet maintenance gadget, NetworkManager leaving `usb0` alone,
  and masked suspend until sleep is accepted. Sleep was accepted on mainline
  on 2026-11-07, so R7 unmasks it together with the `native/sleep/` helpers.
- AYN's ALSA UCM routes and the V3 microphone setup ([dictation.md](dictation.md)).

## Open questions that need hardware

| ID | Question |
| --- | --- |
| Q1 | The first-boot owner form runs on tty1 before any graphical session, so the on-screen keyboard is unavailable. Is a USB or Bluetooth keyboard an acceptable install requirement, or does the Portal need its own first-boot path? |
| Q2 | Display rotation (`transform = 1`, scale 1.5) and the touch transform live in the user's Hyprland config, and the user does not exist until first boot. SDDM's greeter needs the same rotation. Where should a Portal image set these so the first session and the greeter come up upright? |
| Q3 | Omarchy hands off to SDDM. The Portal disabled SDDM on 2026-10-19 and logs in through getty and uwsm. SDDM's touch and rotation behavior on the Portal is untested. |
| Q4 | Answered by the 2026-11-06 build: the image queues 58 hardware steps for first boot. Each gates on live detection once the manifest is retired, and `omarchy-hw-platform` reports `aarch64-qualcomm` on the Portal (its device tree lists `qcom,sm8550`). The Snapdragon laptop steps would then run: `qualcomm/dtb-uki.sh`, `kernel-params.sh`, `initramfs.sh`, `firmware.sh` and others, none of which fit the ABL boot chain. Must be solved before a hardware install. Upstream fix submitted 2026-11-06 as [C029](upstream-prs/029-qualcomm-platform-needs-uefi.md), omacom/omarchy PR 17977: Snapdragon detection requires UEFI, so the Portal reads as plain `aarch64`. Until it lands, an image from this builder must not go on hardware. |
| Q5 | Decided 2026-11-06 and verified on reference Portal hardware 2026-12-11: btrfs root (`/@`, `/@home`, `/@pkg`, `/@log`, `@/.snapshots`, `compress=zstd:1`) booted via dual-mode `/boot/KERNEL` (`4d45131b…`, mounting `subvol=/@` and honoring `rootflags=` snapshot overrides) with Snapper `0.13.2-2` configured (`NUMBER_LIMIT=5`, baseline snapshot `#1`). Live snapshot boot rollback via `fastboot boot` with `rootflags=` still needs a dedicated hardware rehearsal. |
| Q6 | The update guard in `native/portal-update/` is tied to the 2026-10-19 transaction. The release image needs a general guard that keeps `omarchy-update` away from the kernel and boot chain. |
| Q7 | ROCKNIX modules and firmware and the AYN UCM files were placed by hand. The build has to stage them reproducibly. |

## Next steps

1. Follow omacom/omarchy PR 17977 (Q4, C029). Rebuild once it lands and
   check that no `qualcomm/` step runs. Decide the kernel netfilter options for ufw (G3).
2. Stage the ROCKNIX modules, firmware and UCM files reproducibly for
   `--portal-files` (Q7).
3. Answer Q1 to Q4 and Q6 with a fresh install on a factory-reset Portal,
   after its recovery image is captured and verified (README).
