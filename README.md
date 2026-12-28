<h1 align="center">Omarchy on the AYN Odin 2 Portal</h1>

<p align="center">
  Native Omarchy on the handheld's internal storage, on a mainline Linux kernel.
</p>

<p align="center">
  <img alt="Status: pre-release" src="https://img.shields.io/badge/status-pre--release-orange">
  <img alt="Device: AYN Odin 2 Portal" src="https://img.shields.io/badge/device-AYN%20Odin%202%20Portal-8a2be2">
  <img alt="Kernel: mainline 7.4-rc4" src="https://img.shields.io/badge/kernel-mainline%207.4--rc4-f5c211?logo=linux&logoColor=black">
  <img alt="Arch Linux ARM" src="https://img.shields.io/badge/Arch%20Linux%20ARM-aarch64-1793d1?logo=archlinux&logoColor=white">
  <img alt="Omarchy on Hyprland" src="https://img.shields.io/badge/Omarchy-Hyprland-7aa2f7">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3776ab?logo=python&logoColor=white">
  <img alt="Shell" src="https://img.shields.io/badge/Shell-4eaa25?logo=gnubash&logoColor=white">
  <img alt="QML" src="https://img.shields.io/badge/QML-41cd52?logo=qt&logoColor=white">
  <img alt="Lua" src="https://img.shields.io/badge/Lua-000080?logo=lua&logoColor=white">
  <img alt="C" src="https://img.shields.io/badge/C-555555?logo=c&logoColor=white">
</p>

<p align="center">
  <a href="#read-this-first">Read this first</a> ·
  <a href="#what-works">What works</a> ·
  <a href="#how-the-installation-was-done">Installation</a> ·
  <a href="#portal-integration">Integration</a> ·
  <a href="#release-status">Release status</a> ·
  <a href="docs/hardware.md">Hardware</a> ·
  <a href="CREDITS.md">Credits</a>
</p>

Native [Omarchy](https://github.com/omacom/omarchy) (Arch Linux ARM and
Hyprland) on the AYN Odin 2 Portal's internal UFS storage, replacing Android.
No VM, no Android dual boot and no microSD card. It runs daily on the
maintainer's Portal.

| The Omarchy desktop on the Portal | A local language model in LM Studio |
| --- | --- |
| ![The Omarchy desktop on the Portal's screen, with the bar and the Bugs bubble](docs/media/desktop.webp) | ![LM Studio answering a prompt from a local model on the Portal](docs/media/local-model.webp) |

| Cliamp streaming music | The system summary |
| --- | --- |
| ![Cliamp playing a track from its radio, with the spectrum display and playlist](docs/media/cliamp.webp) | ![The Omarchy about screen showing the Omarchy version, the 7.4-rc4 kernel and Hyprland](docs/media/about.webp) |

| OpenCode | Grok Build |
| --- | --- |
| ![The OpenCode terminal agent's start screen](docs/media/opencode.webp) | ![The Grok Build terminal agent's start screen](docs/media/grok.webp) |

All are screen captures from the device, taken on 2026-11-23 on the 7.4-rc4
kernel.

**Status: pre-release.** There is no tested installer for another device yet.
The scripts below are specific to the Portal's captured storage layout and were
run step by step on one device. Release validation is open work (see
[Release status](#release-status)).

This project supports the **AYN Odin 2 Portal** only, not the original Odin 2
or Odin 2 Mini.

## What works

Results on the maintainer's Portal. [docs/hardware.md](docs/hardware.md) has
the criteria, dates and limits for every row, and is the record to trust where
this summary is shorter.

| Area | State |
| --- | --- |
| Boot from internal UFS, cold boot | Works. The alternate boot slot is not accepted |
| GPU | Hardware rendering with Freedreno and Turnip |
| Display and touch | Works, upright landscape |
| Wi-Fi | Works. Return time after sleep is not accepted |
| Bluetooth | Mouse and keyboard work. A pairing agent is still needed |
| Speakers | Works |
| Onboard microphone and dictation | Works |
| 3.5 mm headset microphone | No passing test |
| Gamepad and rear paddles | Works |
| Ring LEDs and rumble | Works |
| Sleep and resume (s2idle) | Works on mainline |
| Steam | The native ARM64 client runs. x86 games go through FEX and results vary by game, see [docs/steam.md](docs/steam.md) |
| USB-C display output, motion sensors, microSD | Untested |

## Built on

This port is mostly other people's work, adapted to one device:

- **David Heinemeier Hansson and Omarchy contributors**: the desktop, shell,
  themes, bindings and dictation integration.
- **Linux kernel contributors and Teguh Sobirin**: the mainline kernel the
  Portal runs since 2026-11-07, including the mainline AYN device trees.
  Our fork [TechLuddite/linux](https://github.com/TechLuddite/linux) adds
  draft drivers reworked from the out-of-tree ones below.
- **ROCKNIX contributors**: the earlier kernel, Portal device tree, firmware,
  the out-of-tree gamepad, LED and haptics drivers (Teguh Sobirin, Philippe
  Simons) and the [ROCKNIX ABL](https://github.com/ROCKNIX/abl) Linux bootloader.
- **AYN contributors**: the [ALSA UCM](https://github.com/AYNTechnologies/alsa-ucm-conf)
  codec, speaker, headphone and headset routes.
- **Shuuri Labs / Pocknix and Luke Johnson**: handheld integration recipes, the
  onboard microphone route lead (DMIC3/SWR_MIC7), and the native ARM64 Steam
  client layout.
- **Simon Schubert and contributors**: [moarchy-keyboard](https://github.com/SimonSchubert/moarchy-keyboard)
  (the on-screen keyboard), [Omalauncher](https://github.com/SimonSchubert/omalauncher)
  and [omarchy-mobile](https://github.com/SimonSchubert/omarchy-mobile), whose
  touch gestures our desktop touch plugin is adapted from.
- **Parminder Klair**: [Controller Control](https://github.com/perminder-klair/omarchy-controller-control),
  the controller mapper engine and editor.
- **Peter Jackson and Voxtype contributors**: [Voxtype](https://github.com/peteonrails/voxtype),
  local dictation.
- **Arch Linux ARM, Mesa/Freedreno/Turnip, FEX-Emu, Valve, BlueZ, PipeWire,
  Hyprland, Quickshell and Qt contributors**: the distribution, graphics, x86
  translation, Steam, Bluetooth, audio and desktop foundations.
- **bkerler / edl, Caleb Connolly / qbootctl, AOSP / AVB, Renegade, Armbian
  and Armada contributors**: device access, boot-slot, verification and prior
  Odin installation work.

[CREDITS.md](CREDITS.md) is the full ledger, including work credited in
earlier phases. [sources.json](sources.json) pins every inspected revision.
Upstream copyright and license notices stay with reused code.

## Read this first

- **Installation removes Android.** The Android `userdata` partition is
  replaced by Omarchy's boot and root partitions, and Android userspace is
  retired. The only way back is a full image of your own device.
- **AYN does not publish a Portal recovery image.** AYN's public firmware page
  did not list an Odin 2 Portal package when checked in early November 2026.
  Your own image is your recovery route.
- **Your image will contain data that identifies your device and possibly
  you.** A factory reset clears only `userdata`. The `persist`, calibration and
  radio/MAC regions and the device serial stay in other partitions. Never share
  your image or attach it to a bug report. We cannot promise that any capture,
  even after a factory reset, is free of private or identifying information.
- **Restoring an image has never been tested.** The capture and its
  verification are tested. Writing it back is not.

## Before installing: make your own recovery image

This is the decided release flow. The scripts do not enforce all of it yet.

1. In Android, save anything you want to keep, then perform a factory reset
   from Android settings.
2. Capture every partition with the backup script and verify it. Keep the
   result private and offline. It is your only route back to Android.
3. Start installation only after the capture verifies.

What the scripts do today:

- `scripts/backup-base.py` prints the read plan from the device's storage map.
  With `--read` it reads through Qualcomm EDL, which needs the Portal in
  emergency download mode (bootloader menu, **Reboot to emergency mode**). It
  never writes to the device and refuses to overwrite existing images.
- `scripts/verify-base.py` checks every image hash and both GPT copies on all
  six LUNs against their CRCs.
- The capture currently **omits `userdata`** (about 934 GiB on the 1 TB model).
  Whether a post-reset `userdata` should be included is still open: its
  encryption may be bound to the hardware, in which case Android would
  reformat it on first boot anyway. This is unverified.
- The planned typed confirmation, where you state that you reset the device and
  accept what the image contains, is not implemented yet. The script cannot
  detect a factory reset from EDL.
- Security state such as RPMB is not captured by ordinary LUN reads.

[docs/backup.md](docs/backup.md) describes the image files, their layout and
the limits of the capture.

## How the installation was done

These phases were run by hand on the maintainer's Portal between October 12
and 13, 2026. They are the basis for a release installer, not one.

| Phase | Tools | Notes |
| --- | --- | --- |
| Inspect | `scripts/inspect-device.py` | Read-only ADB and fastboot queries. Refuses to choose between several devices. |
| Capture and verify | `scripts/backup-base.py`, `scripts/verify-base.py` | See the previous section. |
| Bootloader | ROCKNIX ABL 1.1.8 written to `abl_a`/`abl_b` with fastboot | In the bootloader menu, select model **AYN Odin 2 Portal** and boot source **Auto**. |
| RAM installer | `scripts/build-bootstrap.py`, `scripts/stage-install-tools.py`, `bootstrap/` | Boots a Portal Linux image from RAM with USB networking and SSH. |
| Partitioning | `native/one-time/partition-internal.sh` | Replaces only the `userdata` GPT entry with a 512 MiB FAT32 ESP and an ext4 root. The 16 preceding entries stay byte-identical. |
| Root filesystem | `native/rootfs/build.sh` | Rootless rebuild on current Omarchy edge with Omarchy's image flow, started 2026-11-06. Not yet installed on hardware. The maintainer's Portal was built with the archived Docker builder. See [docs/rootfs-builder.md](docs/rootfs-builder.md). |
| Boot images | `scripts/build-native-boot.py`, `scripts/build-native-vbmeta.py`, `scripts/build-esp-recovery.py`, `native/repair-esp.py` | The ESP must use 4096-byte sectors, and slot A needs empty AVB metadata. |
| Retire Android | `native/one-time/retire-android.py` | One-time and destructive. Turns Android `super` into a recovery filesystem. |

[docs/bring-up.md](docs/bring-up.md) records the original sequence, and
[docs/boot-recovery.md](docs/boot-recovery.md) records the boot failures found
along the way and how they were repaired.

To repeat the installation with your own coding agent, start at
[docs/reproducing.md](docs/reproducing.md). It gives the execution order, the
values tied to the reference device and the steps the agent has to derive.
[docs/prerequisites.md](docs/prerequisites.md) lists the tools and downloads,
and [native/kernel/README.md](native/kernel/README.md) covers the mainline
kernel.

## Portal integration

After first boot, these installers add the Portal-specific pieces. Each was run
on the live device. They have not been run in order on a fresh install.

| Installer | What it installs | Runs as |
| --- | --- | --- |
| `native/install-odin-controls.py` | Controls broker, overlay UI and the stock keyboard with key-text logging suppressed. It binds Super+I to the keyboard. A later user binding can override it. | desktop user |
| `native/install-controller-test.py` | The current Controller Control build that owns the gamepad, with rollback | desktop user |
| `native/install-gamepad.sh` | Controller Control plugin, mapper launcher, uinput and gamepad udev rules | root |
| `native/install-rear-paddles.sh` | Userspace bridge for the rear paddles (GPIO57/58) | root |
| `native/install-portal-helpers.py` | OSK state helper and the Steam sign-in window rule | desktop user |
| `native/install-dictation.sh`, `native/configure-dictation.sh`, `native/install-direct-dictation.py` | Verified Voxtype 1.1.0 ARM64 and its controls | root, then desktop user |
| `native/install-theme-passwordless.py` | A narrow, digest-pinned sudo grant so theme changes need no password | root |
| `native/install-steam-arm64.py`, `native/install-steam-guest.sh` | Native ARM64 Steam and the FEX x86 guest runtime | desktop user, then root |
| `native/install-primary-apps.sh` | The 20 primary desktop apps from signed ARM packages | desktop user |
| `native/install-maintenance-ssh.sh` | Key-only SSH over Wi-Fi with mDNS | root |
| `native/inference/install-llama-router.py` | Native `llama-server` OpenAI router (`odin-llama-router.service`, Turnip Vulkan + KleidiAI, pinned to `cpu3-7`), see [docs/inference.md](docs/inference.md) | desktop user |
| `native/voice/install-voice-stt-proxy.py`, `native/voice/odin-kokoro-hexagon.service`, `native/voice/odin-voice-router.service` | 3-processor Omavoice stack: Hexagon v73 NPU Parakeet STT (`voxtype` API) + Kokoro-82M TTS (0 splits), Adreno 740 Vulkan Tier-1 action router (`Luddite-Voice-Router-Granite-350M`), and `voice-lite` VAD/Turn; see [native/voice/README.md](native/voice/README.md) | desktop user |

`native/touch/` is the desktop touch-gesture plugin (edge swipes and keyboard
dismissal), adapted from Simon Schubert's moarchy gestures. It is installed as
an ordinary user plugin. A release still needs a pairing agent for Bluetooth,
because the stock `bt-agent` is missing on this ARM install (see
[docs/bluetooth.md](docs/bluetooth.md)).

## Updates

Do not run the ordinary Omarchy updater on the Portal. `native/portal-update/`
holds a pacman hook and wrappers that block the normal updater and bulk
migrations, because the Portal's kernel, boot chain and audio UCM are custom.
Each update needs a reviewed plan. [native/portal-update/README.md](native/portal-update/README.md)
describes the adoption tooling and the guard.

## For agents on the device

`native/skill/` holds `this-device`, an agent skill installed beside the stock
Omarchy skills. It tells a coding agent running on the Portal which rules of
the stock `omarchy` skill do not apply here (updates, kernel, snapshots,
plugin reloads), what needs the owner's go-ahead, and how to read the device
state with a read-only report. See [native/skill/README.md](native/skill/README.md).

## Release status

What works on the maintainer's Portal, with the physical checks still open, is
in [docs/hardware.md](docs/hardware.md). In short, internal boot, hardware
graphics, display, touch, Wi-Fi, Bluetooth input, the onboard microphone,
controller and rear paddles work. Since 2026-11-07 the Portal runs mainline
Linux from our fork, with sleep (s2idle) and cold boot accepted on 7.4-rc1.
It moved to 7.4-rc4 on 2026-11-23, where a game session, touch, speakers,
gamepad, ring LEDs, rumble, sleep, resume and cold boot were confirmed on the
device, and the onboard microphone by a paddle dictation. The
alternate boot slot, the 3.5 mm headset microphone, Wi-Fi return time after
sleep and sustained use are not yet accepted.

Before a public release:

- Rework the root filesystem builder for the stock desktop, and ship the
  mainline kernel with its rootfs additions (backlog R7).
- Add the typed confirmation and settle the `userdata` question in the backup
  script.
- Test a restore from a captured image.
- Run the full install, in order, on a factory-reset Portal.
- Provide a Bluetooth pairing agent.

## Repository layout

| Path | Contents |
| --- | --- |
| `scripts/` | Device inspection, capture, verification and boot-image builders, plus repository audits |
| `bootstrap/` | RAM installer init and status page |
| `native/` | Portal installers, services, udev rules and integration code |
| `native/kernel/` | The mainline kernel configuration, its two rootfs files and the build procedure |
| `native/controls/` | Controls broker, voice and mode handling, with mocked tests |
| `native/ui/` | Controls UI built on Omarchy's shell components |
| `native/touch/` | Desktop touch-gesture plugin |
| `native/skill/` | The `this-device` agent skill for agents running on the Portal, with its installer |
| `native/inference/` | Native `llama-server` OpenAI router unit, preset generator and build notes |
| `native/voice/` | 3-processor Omavoice integration: Hexagon STT/TTS proxy, Kokoro-82M `HTP0` service, Adreno Vulkan Tier-1 Granite-350M router service and boot warmup |
| `plugins/controller-control/` | Pinned Controller Control fork (submodule) |
| `docs/` | Current documentation |
| `docs/upstream-prs/` | Upstream contribution catalog and patch exports |
| `native/one-time/` | Destructive scripts applied once during the original install, kept for reference |

Clone with the pinned controller source:

```sh
gh repo clone TechLuddite/omarchy-odin2-portal
cd omarchy-odin2-portal
git submodule update --init --single-branch
```

Keep device images, firmware extracted from the device, logs and captures out
of Git. `python3 scripts/audit-public-tree.py` runs as a pre-commit check and
rejects private artifacts and credential formats. The only binary files it
accepts are reviewed WebP screenshots in `docs/media/`.

[docs/repositories.md](docs/repositories.md) maps the related repositories.
[AGENTS.md](AGENTS.md) holds the working rules for AI coding agents.

## Boot manager

On-device Btrfs Snapper snapshot selection (`overlayfs`), alternate ESP kernel
`kexec`, USB RAM recovery, live `colors.toml` auto-theming, and the matching
Plymouth boot and shutdown splash live in the independent Rust project
[Omaboot](https://github.com/TechLuddite/omaboot) (`v0.1.0`, installed on the
Portal in `/boot/KERNEL`). See [docs/boot-recovery.md](docs/boot-recovery.md)
for the Portal install and rollback record.

## Status overlay

The agent status and message overlay that ran on the Portal during this work
is now the separate project [Bugs](https://github.com/TechLuddite/Bugs).

## Voice action router

The custom Apache-2.0 LoRA fine-tuned Tier-1 Omavoice action router running on
the Portal's Adreno 740 GPU (`odin-voice-router.service`, derived from
`ibm-granite/granite-4.0-350m`) lives in its own public repository
[TechLuddite/Luddite-Voice-Router](https://github.com/TechLuddite/Luddite-Voice-Router)
with weights and GGUF releases on Hugging Face at
[TechLuddite/Luddite-Voice-Router-Granite-350M](https://huggingface.co/TechLuddite/Luddite-Voice-Router-Granite-350M).

## Reporting problems and contributing

Open an issue with the Portal model, the kernel version (`uname -r`), the
Omarchy version and the smallest reproduction you have. Do not attach device
images, partition dumps, logs with account data or screenshots with personal
content. [CONTRIBUTING.md](CONTRIBUTING.md) explains how changes are tested and
credited, and [SECURITY.md](SECURITY.md) how to report a security problem
privately.

## License

Original work in this repository is under the MIT license ([LICENSE](LICENSE)).
Adapted files keep their upstream license, listed in [LICENSE](LICENSE) and
[CREDITS.md](CREDITS.md).
