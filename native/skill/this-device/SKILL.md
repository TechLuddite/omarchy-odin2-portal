---
name: this-device
description: >
  REQUIRED on this machine, an AYN Odin 2 Portal handheld running the Omarchy port. Read it BEFORE the
  omarchy skill and before any system update, package install or removal, kernel, boot, bootloader or
  reboot action, config refresh or reinstall, shell plugin change, audio or dictation change, and any
  hardware troubleshooting. Where this skill and the omarchy skill disagree, this skill is correct for
  this device. Triggers: update, upgrade, pacman, yay, omarchy update, migrate, channel, kernel, boot,
  reboot, fastboot, recovery, rollback, snapshot, firmware, factory reset, refresh, reinstall, Limine,
  shell plugin, QML, controller, gamepad, paddles, microphone, dictation, Voxtype, sleep, battery,
  "what is this device", "what hardware is this".
---

# This device: AYN Odin 2 Portal

This machine is an AYN Odin 2 Portal, an ARM64 handheld (device tree
`qcs8550-ayntec-odin2portal`). Omarchy runs on it natively through a port, not
through the stock installer. The differences that matter to an agent:

| Stock Omarchy | This device |
| --- | --- |
| x86-64, Limine, btrfs with snapper | ARM64, ROCKNIX ABL bootloader + Omaboot initramfs boot menu, btrfs (`/@`, `/@home`, `/@pkg`, `/@log`) with snapper |
| Kernel from a package | Mainline kernel built for the Portal, loaded as an Android boot image from the file `/boot/KERNEL` |
| `omarchy update` | A reviewed transaction. The stock updater is blocked |
| Keyboard and mouse | Touch screen, gamepad, rear paddles, on-screen keyboard |

The skill was installed from the project repository
`TechLuddite/omarchy-odin2-portal`. The file `VERSION` beside this one names
the commit. Hashes and versions in these sheets were read on the reference
unit on the dates given. Read the live values before relying on them.

## Start here

Run the state report first. It reads only, needs no root, and takes about a
second:

```sh
~/.claude/skills/this-device/scripts/portal-state          # text
~/.claude/skills/this-device/scripts/portal-state --json   # for parsing
```

The same path exists under each agent's skill directory. With root it also
reads the boot image hashes. It exits 1 when a check fails and names the check.

## Rules that override the omarchy skill

| Code | The omarchy skill says | On this device |
| --- | --- | --- |
| T1 | Always update with `omarchy update` | Never. `omarchy update`, `omarchy migrate`, `omarchy-update` and `omarchy-migrate` are replaced by a wrapper that exits 1. Do not call `/usr/bin/omarchy update` to get past it. See [updates.md](updates.md) |
| T2 | Never `pacman -Syu` | Still never, and also never `pacman -Sy`. A pacman hook aborts any transaction that touches a protected package. See [updates.md](updates.md) |
| T3 | `omarchy kernel`, Limine | There is no Limine and no kernel package. Never install `linux*`, `mkinitcpio*` or `limine*`. See [boot-kernel.md](boot-kernel.md) |
| T4 | `omarchy snapshot create` or `restore` | `snapper -c root` is active on `/@` (`NUMBER_LIMIT=5`, `TIMELINE_CREATE=no`), and Omaboot in `/boot/KERNEL` provides an on-device menu (3 s countdown) that boots any read-only snapshot via writable RAM `overlayfs` or launches USB RAM recovery. Create snapshots with `snapper -c root create`. Still back up individual files you edit under `~/.local/state/` |
| T5 | `omarchy update firmware` | `fwupdmgr` is not installed. Firmware is not updated this way |
| T6 | `omarchy channel set` | Do not change the channel. It changes what the next reviewed update has to cover |
| T7 | `omarchy setup factory reset`, `omarchy reinstall` | Never without the person asking for exactly that. Recovery after either is not the stock path. See [recovery.md](recovery.md) |
| T8 | `omarchy refresh <app>` resets a config to the default | It replaces the file with the stock default. `~/.config/omarchy/shell.json` and `~/.config/hypr/hyprland.lua` hold device entries (below). Ask first, then restore the device entries from the backup the command makes |
| T9 | Plugin code under `~/.config/omarchy/plugins/` reloads on save | The shell keeps compiled QML per file path. A changed plugin goes into a new directory name, or, for a `keepLoaded` plugin, its id is removed from `plugins` in `shell.json` and added back |
| T10 | `omarchy system reboot` | Ask the person first. See the list below |
| T11 | `omarchy default dictation <backend>` | Dictation is Voxtype with the Parakeet model and the device's own on-screen display. Do not switch the backend. Superwhisper was tried and removed: it does not type into layer-shell panels |

Everything else in the omarchy skill applies: user configuration under
`~/.config/`, nothing edited under `/usr/share/omarchy/`, themes, bindings,
hooks, capture.

## Ask the person first

Get a yes from the person at the device, for that action, before any of
these. A yes for one does not cover the next.

- Reboot, shutdown, or entering the bootloader.
- Any write to `/boot`, a kernel, a device tree, a boot slot or a partition.
- Any package install, upgrade or removal that the pacman hook covers, and any
  system update.
- Restoring a backup, a factory reset, `omarchy reinstall`.
- Recording from the microphone. The person must be present and see that
  recording is on.
- Injecting keyboard or gamepad input while the person is using the device.

`sudo` asks for a password. Run privileged commands in a terminal the person
can see, as the omarchy skill describes.

## Changing files on this device

1. Compare what is installed with what you intend to install.
2. Copy the files you will change to `~/.local/state/<task>/<UTC stamp>/`
   (for example `20261124T181500Z`).
3. Write the new file beside the old one and rename it into place.
4. Restart only the service that uses it.
5. Read the result back and say what you verified.

Keep the person's newer settings: modes, bindings, theme, overlay position and
hardware choices. Never copy an old backup over them wholesale.

## Device entries in shared files

- `~/.config/hypr/hyprland.lua` loads device files after the stock ones:
  `hypr.odin-controls`, `hypr.odin-gamepad-input`, `hypr.odin-dictation`,
  `hypr.steam-arm64`, `hypr.primary-apps`, `hypr.stray`, `hypr.bugs-glass`.
- `~/.config/omarchy/shell.json` lists device plugins under `plugins`, among
  them `techluddite.touch-gestures`, `techluddite.odin-ui`,
  `io.github.techluddite.voice-osd` and `io.github.techluddite.bugs`.
- `~/.config/owe/config.toml` pauses continuous `owe` video loops on both AC
  power and battery (`blocklist = ["Hyprland"]`, `battery_mode = "poster"`,
  `occupied_workspace = true`) so only one-shot theme-change intro videos play
  and idle SoC CPU stays around 2 to 3% instead of ~10%. Keep this file unless
  the owner asks to re-enable looping video wallpapers.
- Hyprland runs a Lua configuration. `hyprctl dispatch workspace 9` fails.
  Use `hyprctl dispatch "hl.dsp.focus({workspace=9})"` and
  `hl.dsp.exec_cmd("...")`.
- From an SSH shell, `hyprctl` and `omarchy-shell` need `WAYLAND_DISPLAY`,
  `HYPRLAND_INSTANCE_SIGNATURE` and `OMARCHY_PATH=/usr/share/omarchy`. Take
  them from `systemctl --user show-environment`.

## Device services

| Unit | Scope | Purpose |
| --- | --- | --- |
| `odin2-portal-hardware.service` | system | Root helper for the hardware panel |
| `odin-rear-paddles.service` | system | Userspace paddle bridge. A drop-in skips it on the mainline kernel, where the driver reports the paddles |
| `odin-steam-guest.service` | system | Mount for the Steam guest tree |
| `odin-controls.service` | user | Controls broker: modes, mapper, on-screen keyboard state |
| `voxtype.service` | user | Dictation daemon |
| `bugs-overlay.service` | user | The Bugs message overlay (disabled at OS start; launch manually when needed) |

`omarchy-migrate-notify.service` and `omarchy-sleep-lock.service` are absent
or masked on purpose. Do not enable or unmask them.

## Log lines that are not faults

Recorded on every boot of the current kernel on the reference unit. Do not
start a repair from them:

- One `qcom-apm ... CMD timeout` at about 8 s after boot.
- `aw88166` PLL messages from the speaker amplifiers.
- `rcu_preempt kthread starved` reports during s2idle sleep.
- `poll HPWR_DISABLED failed after stopped play` from `qcom-hv-haptics`, and
  `EINVAL` from a rumble effect upload although the motor fires.

## Sheets

| Sheet | Read it before |
| --- | --- |
| [updates.md](updates.md) | Any package or system update, any `pacman` or `omarchy pkg` call, any Mesa change |
| [boot-kernel.md](boot-kernel.md) | Anything that touches `/boot`, the kernel, modules, the device tree or the bootloader |
| [recovery.md](recovery.md) | A risky change, a failed boot, a rollback, restoring files |

The full project documentation is in the repository under `docs/`. If a
checkout exists it is usually `~/Projects/omarchy-odin2-portal`.
