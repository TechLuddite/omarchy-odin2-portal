# Where each app on the reference unit comes from

State of the reference AYN Odin 2 Portal on 2026-12-06 (app migration table from
2026-11-25). The rule is one source per app, the one stock Omarchy uses: pacman
packages for desktop apps, mise for the agent CLIs it declares and for `gh`.
Backlog item G12 tracks what is left.

## pacman

No package is pinned: `IgnorePkg` is unset. The reviewed update of 2026-12-06
(bank `/var/lib/odin-portal-update/20261207T050300Z/`, 145 archives, 135
upgrades plus 10 new dependencies including `greetd` and `sway`) brought
Omarchy from `4.0.0.r8308` to `omarchy-dev 4.6.0.r8961.ga31cf3f-1`,
`omarchy-settings-dev 4.6.0.r8961.ga31cf3f-1`, `hyprland 0.57.2-14` and
`quickshell 0.3.2.r7.g2b4501a-16`, and `pacman -Qu` listed nothing afterwards.
`mesa` (`1:26.3.1-3`), kernel, `systemd`, `mkinitcpio` and `voxtype-bin` were
unchanged, `alsa-ucm-conf-1.2.16.1.r45.gd260eed-13` contained no AYN or Odin
files, `greetd.service` remained disabled, and all new migrations stay held.
Excluding `/var/lib/odin-update-recovery` (33 GiB from 2026-10-19) in the
bank's `backup.sh` kept `system.tar.zst` to 7.0 GiB (down from 41 GiB in the
previous bank `/var/lib/odin-portal-update/20261125T080953Z/`, 36 archives).
The update's staging databases were copied to `/var/lib/pacman/sync` after the
transaction, so the sync databases match the installed set and a single
`pacman -S <package>` resolves against the same snapshot.

`mise` and `yay` are the packages `mise-bin` and `yay`. `git` is the
repository's current release.

The `btsouth` repository was removed from `/etc/pacman.conf` on 2026-11-25:
it supplied only an older `omakade`. `moarchy` supplies `moarchy-keyboard`.
Ten orphan packages and their unneeded dependencies (27 packages) were removed
the same day. `qt6-graphs` remains an orphan because the transaction guard
covers `qt6-*`.

## Moved from hand-unpacked copies to packages on 2026-11-25

Twenty apps were unpacked by hand into `~/.local/share/odin-apps/` on
2026-10-13, before ARM64 packages existed. These now come from the `omarchy`
repository. Each opened a window from its package on the device, and the
profile under `~/.config` was kept.

| App | Package | Version | Window check |
| --- | --- | --- | --- |
| Bitwarden | `bitwarden` | 2026.10.4 | Wayland, with the flags below |
| VS Code | `visual-studio-code-bin` | 1.147.0 | Wayland |
| Zed | `zed` | 1.29.3 | Wayland |
| Obsidian | `obsidian` | 1.15.1 | Wayland |
| LocalSend | `localsend` | 1.19.0 | Wayland |
| Aether | `aether` | 4.33.0 | Wayland |
| Tensaku | `tensaku` | 0.29.0 | Wayland |
| cliamp | `cliamp` | 2.4.1 | `--version` only |
| Herdr | `herdr` | 0.9.5 | `--version` only |

The old wrappers passed `--ozone-platform=wayland --enable-wayland-ime`.
VS Code reads them from `~/.config/code-flags.conf`. Bitwarden has no flags
file and opened under XWayland without them, so
`~/.local/share/applications/bitwarden.desktop` overrides the packaged entry
with the two flags.

Removed at the owner's request, not migrated: 1Password, the 1Password CLI,
Brave, Zen, Cursor, Sublime Text and OpenClaw. Their profile directories under
`~/.config` were left in place.

## Still outside pacman

`portal-state` lists these as "apps outside pacman".

| App | Installed | Why |
| --- | --- | --- |
| Ollama | 0.40.3 | The package is older (0.35.0) |
| Bitwarden CLI (`bw`) | 2026.9.1 | The package is older (2026.2.0) |
| LM Studio | 0.4.26-4 | No package |

Each lives in `~/.local/share/odin-apps/<name>/<version>/` with a wrapper in
`~/.local/bin`. Nothing updates them. `bc` and `ninja` in `~/.local/bin` are
also copied binaries.

## Agent CLIs and gh

| Tool | Source | Version on 2026-11-25 |
| --- | --- | --- |
| Claude Code | mise | 2.1.332 |
| Codex | mise | 0.172.0 |
| OpenCode | mise | 2.4.1 |
| gh | mise | 2.105.0 |
| Pi | package `pi-coding-agent`, as Omarchy r8308 ships it | 1.6.0 |
| Grok | its own updater in `~/.grok/bin`, started by `~/.local/bin/grok` | 1.0.92 |

The fixed copies under `~/.local/share/odin-harnesses/` (OpenCode 1.19.0, Pi
0.73.1, Grok 1.0.60) and the native Claude Code and Codex links were removed.
Node is installed twice and both are needed: pacman's `nodejs` is a
dependency of `npm` and `yt-dlp`, and mise's Node runs the mise npm tools.

## Held migrations from r8160 to r8308

The 21 new migrations were read and none was run by the migration runner.

| Disposition | Migrations |
| --- | --- |
| Applied by hand | 1794472964 (`xdg-user-dirs` marked explicit), 1795318856 (Pi as a package), 1795294173 and 1795372675 and 1795376239 (Pi defaults through `omarchy-agent-pi-defaults`), 1795538865 (user manager reload) |
| Already met | 1795380483 (no `omarchy.local-models` entry in `shell.json`) |
| Other hardware | 1794864665, 1795284903, 1795337583, 1795348551, 1795354093, 1795430592, 1795450903, 1795551325, 1795570820 |
| Not applied | 1795354646 (Podman and crun), 1795354955 (kmscon), 1795441583 (shutdown ramfs timer, needs mkinitcpio), 1795507470 (Firefox update policy), 1795509904 (zram and reclaim tuning: the Portal has no swap and keeps its own sysctl file) |

## Open

- Give Ollama, `bw` and LM Studio an installer with a version file in
  `native/`, or move them when a current package exists.
- Firefox update policy (1795507470) and Podman (1795354646) are undecided.
- `qt6-graphs` is an orphan and needs a reviewed transaction to remove.

## Owner reports after the first reboot, 2026-11-25

Reported by the owner through the Bugs overlay after a reboot on Omarchy
r8308. Recorded only. No fix was applied and none of these was reproduced by
an agent.

| Code | Report | Read from the device |
| --- | --- | --- |
| B1 | The Obsidian window does not fit the screen perfectly. | Not examined. |
| B2 | The LocalSend window does not fit the screen perfectly. | Not examined. |
| B3 | Herdr is missing from the app menu. | Resolved 2026-12-21: copied `/usr/share/omarchy/applications/Herdr.desktop` into `~/.local/share/applications/Herdr.desktop` and ran `omarchy-theme-set-icons`. |
| B4 | The Omarchy agent plugin lists only Grok. | `~/.claude/.credentials.json` and `~/.codex/auth.json` are absent, so Claude Code and Codex have not been signed in on the device. Whether the plugin lists a harness by its login is not checked. |
| B5 | Dictation feels slower after the owner changed the Voxtype model. | Confirmed from the Voxtype journal. `[parakeet] model` went from the ONNX directory `parakeet-tdt-0.6b-v3-int8` to `parakeet-tdt-0.6b-v3-Q8_0.gguf` at 00:50 PST. ONNX: 0.27 to 0.31 s for about 40 characters, 0.90 s for 241 characters. GGUF: 0.73 to 0.98 s for about 3 s of audio, 4.54 s for 16.2 s (250 characters). The ONNX directory is still on the device. |

## Video wallpaper loop policy (`owe`), 2026-12-16

Investigating a steady ~10% idle SoC CPU baseline on the Portal showed
`owe-render` (`owed.service`) using 57.1% of one core (7.14% of the 8-core SoC)
and ~865 MiB RAM to software-decode `backgrounds/loops/*.mp4` through `mpv` on
CPU (no CUDA/VDPAU backend), plus `Hyprland` at 11.6% of one core (1.45% SoC)
compositing continuous frames.

To keep theme-change intro animations (`backgrounds/intros/*.mp4`) while
stopping continuous background video loops on both AC power and battery,
`~/.config/owe/config.toml` was configured on the Portal with:

```toml
[pause]
fullscreen = true
occupied_workspace = true
battery_poster = true
battery_mode = "poster"
blocklist = ["Hyprland"]
```

Verified on the device on 2026-12-16 after `owe reload-config`:

- Switching themes (`kanagawa` then back to `ristretto`) still plays the
  one-shot `backgrounds/intros/0-launch.mp4`, fades to the static still
  `0-launch.webp`, and returns `engine: shell` without launching
  `loops/0-launch.mp4`.
- Testing `battery_mode = "play"` with `blocklist = ["Hyprland"]` confirmed
  `paused: true`, `reason: "blocklist"`, and `engine: "shell"`, so loops stay
  off on AC power as well.
- 5-second idle SoC CPU dropped from 10.3% (82.6% of one core) to 2.62%
  (21.0% of one core), with `owe-render` at 0.0% (and exiting after its 60 s
  park timer) and `Hyprland` down to 2.8% of one core (0.35% SoC).

## Stock Omarchy apps, launchers, and skills catch-up, 2026-12-21

Because Portal updates upgrade installed packages and hold bulk migrations,
newly added stock Omarchy apps, `.desktop` launchers, and agent skill links
were caught up selectively on 2026-12-21:

- Installed 26 signed packages through a reviewed `odin-portal-update.service`
  bank (`package-exit: 0`, `visudo -c` clean): `fantasi`, `flowtunes`,
  `omarchy-local-ai`, `omarchy-tiny-background`, `omarchy-tiny-launcher`,
  `omarchy-tiny-status`, `omarchy-hyprland-titlebars`, `omarchy-screensaver`,
  `monologue`, `hype`, `plain`, `signed`, `disktree-bin`,
  `gpu-screen-recorder`, `playwright-cli`, `bluez-tools` (`bt-agent`), `iw`,
  `tzupdate`, `uv`, `qrencode`, `graphicsmagick`, `zbar`, `exfatprogs`,
  `ffmpegthumbnailer`, `gst-plugin-pipewire`, and
  `hyprland-preview-share-picker`.
- Skipped `wireless-regdb` because `/usr/lib/firmware/regulatory.db` and
  `/usr/lib/firmware/regulatory.db.p7s` are already present as unowned Portal
  firmware files.
- Copied non-web-app stock launchers into `~/.local/share/applications/`
  (`Game Vibes.desktop`, `Activity Monitor.desktop`, `Herdr.desktop`,
  `omarchy-agent.desktop`, `omarchy-terminal.desktop`) and refreshed themed
  icons via `omarchy-theme-set-icons`.
- Ran `/usr/share/omarchy/bin/omarchy-agent-skills-link` to link
  `omarchy-browser`, `omarchy-computer`, and `omarchy-phone` alongside
  `this-device`.
- Disabled unused `seatd.service` (`preset: disabled`, backup under
  `~/.local/state/seatd-disable/`), which had been enabled since 2026-10-12 and
  failed under `systemd 262.3-1` (`ProtectSystem=strict` blocking
  `/run/seatd.sock`). Hyprland uses `systemd-logind` via `libseat`, and
  `portal-state` returned to `0 failed of 27 checks`.

## Agent CLI package migration and app updates, 2026-12-23

Because stock Omarchy emptied `/etc/mise/conf.d/omarchy-tools.toml` (held
migration `1795441383.sh`), the Portal's mise copies of `claude`, `codex`,
`opencode`, `crush`, and `gh` were orphaned and frozen. In reviewed bank
`/var/lib/odin-portal-update/20261223T215228Z/` (31 signed archives, Snapper
root snapshot `#3`, `package-exit: 0`, `visudo -c` clean):

- Upgraded 26 packages (`omarchy-dev 4.6.0.r9575.ga94a472-1`,
  `omarchy-settings-dev 4.6.0.r9575.ga94a472-1`, `hyprland 0.57.2-27`,
  `omarchy-hyprland-titlebars 0.7.4-16`, `omakade 2.0.1-1`, `obsidian 1.16.2-1`,
  `omarchy-local-ai 0.27.0-1`, `pi-coding-agent 1.11.0-1`,
  `alsa-ucm-conf 1.2.16.1.r45.gd260eed-16`, `pam 1.7.4-1`, `git 2.98.0-1`, and
  the `2026.12.23.1-1` theme media packages) while holding
  `vulkan-mesa-implicit-layers` at `1:26.3.2-2` until `omacom/omarchy-pkgs#6321`
  (`mesa 26.3.3-2`) lands.
- Migrated the 5 orphaned mise CLI tools to signed pacman packages
  (`claude-code 2.1.357-1`, `openai-codex 0.180.0-1`, `opencode 2.6.7-2`,
  `crush-bin 1.1.0-1`, `github-cli 2.108.0-1`), ran `mise uninstall --all` on
  their orphaned copies and `mise reshim`, leaving only `node 26.15.1` in
  `~/.config/mise/config.toml`.
- Re-linked stock Omarchy agent skills via
  `OMARCHY_PATH=/usr/share/omarchy /usr/share/omarchy/bin/omarchy-agent-skills-link`.
- Updated `grok` to `1.0.116`, updated user Flatpaks
  (`org.freedesktop.Platform.GL.default 26.2.8`, `org.gnome.Platform 51`,
  `Pinta 3.1.2`), and deployed Luddite Scout-verified `tcballard/omarchy-plugin-orb`
  `0.4.0` (`9db04a1976b1`) into fresh directory
  `~/.config/omarchy/plugins/io.github.tcballard.orb.local-0.4.0` (prior `0.2.0`
  backed up under `~/.local/state/orb-deploy/20261223T215516Z/`).
- Rebooted cleanly and confirmed `portal-state` passed `0 failed of 27 checks`
  with Steam guest Mesa matching the host (`26.3.2`).

