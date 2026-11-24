# Prerequisites for the install scripts

The host scripts read tools and downloads from directories that are
git-ignored: `tools/`, `downloads/`, `references/`, `private/` and `build/`.
This page lists what each one must hold, where it came from and its SHA256, as
found on the maintainer's desktop on 2026-11-23. Create the directories in the
repository root. `scripts/audit-public-tree.py` rejects any attempt to commit
them.

The reference host was an x86_64 Arch Linux desktop. Third-party downloads are
other people's files under their own licenses. Check each hash before use, and
run a pre-flight review before executing a repository you did not write.

## Host packages

`python3`, `git`, `cpio`, `dosfstools` (`mkfs.vfat`), `mtools` (`mcopy`),
`binutils` (`readelf`), `openssh` (`ssh-keygen`), `qemu-user-static`
(`qemu-aarch64-static`, used by `build-bootstrap.py`) and `squashfs-tools`
(to unpack the ROCKNIX image). `scripts/build-qbootctl.sh` also needs
passwordless `sudo` for a chroot into the built root filesystem.

## `tools/`

| Path | Contents | Source | SHA256 |
| --- | --- | --- | --- |
| `tools/android-tools/` | The extracted Arch Linux package `android-tools-37.0.0-5-x86_64.pkg.tar.zst`: `adb`, `fastboot` under `usr/bin`, and `usr/share/android-tools/mkbootimg/mkbootimg.py` | Arch Linux `extra` repository. The download URL was not recorded | Package archive `e457a9e6e4acf159f582ab9d349d14e94422cdbae5bb85649c0d5d21685a4e22` |
| `tools/avbtool.py` | AOSP avbtool 1.3.0 | AOSP `platform/external/avb` at commit `761178607206f4cb2af79ed9eec52d8cbd814adb`. The exact URL is the `SOURCE` constant in `scripts/build-native-vbmeta.py`, which also checks the hash | `e5a664a38db623da00f080219bc0ee60a640a9dc4a872803616fae4938ac749b` |
| `tools/edl-venv/` | A Python virtual environment in which the `edl` reader from `references/edl` runs. `scripts/backup-base.py` calls `tools/edl-venv/bin/python` | Created locally. The creation commands were not recorded | none |

## `downloads/`

| Path | Contents | Source | SHA256 |
| --- | --- | --- | --- |
| `downloads/xbl_s_devprg_ns.melf` | The Qualcomm EDL programmer for the Odin 2 family, 1743764 bytes. It is loaded into RAM for reading and never flashed | Recorded source: the `odin2-release` release of `strongtz/linux-next` on GitHub, asset `xbl_s_devprg_ns.melf`. That release published no digest, so the hash below is only what was downloaded and used | `c522842dcb2a02a2230d4d12301e36e6ddeae7e44aeaa79851234ab65e4f8d9e` (checked by `scripts/backup-base.py`) |
| `downloads/ROCKNIX-SM8550.aarch64-20261001.tar` | ROCKNIX release image: the 7.2.0 kernel, Portal device tree, modules and firmware for the RAM installer | `ROCKNIX/distribution` release `20261001` | `188f0b04965466a3dddd72a23835f85b47408f98ddf50d706d030e850e757894` (the digest GitHub publishes for the asset) |
| `downloads/rocknix-selected-asset.json` | The GitHub API record of that release asset. `scripts/build-bootstrap.py` reads the file name, URL and digest from it | `gh api repos/ROCKNIX/distribution/releases/tags/20261001`, then the entry for the SM8550 tar | none |
| `downloads/ROCKNIX-SM8550.aarch64-20260901.tar` | The earlier ROCKNIX release that the bootloader (ABL 1.1.8) was taken from | `ROCKNIX/distribution` release `20260901` | `efcf640980d58e385ced751a9af3cd4b74bae4fc3e49bdb0ccdb062de1f5120b` |

`scripts/build-bootstrap.py` also requires the unpacked kernel `Image` to hash
to `286c9d21…` and `odin2portal.dtb` to `57aedc73…`. The ABL image that
`native/one-time/retire-android.py` accepts has SHA256
`5f1018211feaa109563d5890ab52dccfb31db90f4bbe9e6b7fb39e94f860f8d4`.

## `references/`

| Path | Contents | Revision |
| --- | --- | --- |
| `references/edl` | Clone of `bkerler/edl`, the EDL reader. `backup-base.py` records its `HEAD` in the capture manifest | `1cda1a616748d608667b2d13b73a28d3197ceb45` |
| `references/qbootctl` | Clone of `linux-msm/qbootctl`, built by `scripts/build-qbootctl.sh`, which requires this exact commit and a clean tree | `39a6e6daaf029fb0a083777679a15ea2c18f72de` |

[sources.json](../sources.json) pins the other inspected projects. They are
references and are not needed to run the install scripts.

## `private/`

| Path | Contents |
| --- | --- |
| `private/bootstrap/client.pub` | Your SSH public key. It becomes root's `authorized_keys` in the RAM installer. `build-bootstrap.py` generates the `client` and `host` key pairs here when they are missing |
| `private/base-backup/` | Where `backup-base.py` writes your device images and `verify-base.py` reads them. Needs about 12 GiB free. `storage-map.json` in it is the storage layout the read plan is computed from. The command that produced that file was not recorded |
| `private/native-user-password`, `private/bootstrap/user-password` | Passwords used by the archived builder. The audit compares every commit against them when they exist |

## `build/`

Outputs only: the unpacked ROCKNIX runtime, the RAM installer images, the
native boot image, the vbmeta image and the ESP image. Nothing here needs to
be supplied.
