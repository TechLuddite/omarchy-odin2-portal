# Native ARM64 Steam

Valve's native AArch64 Steam client runs on the AYN Odin 2 Portal in the
Hyprland/Omarchy session through XWayland (installed 2026-10-13). x86 games run
through the Steam-provided FEX compatibility tool, with Proton Experimental for
Windows titles. A native client does not establish x86 game compatibility, so
each game needs its own test.

## Game compatibility

Several Linux and Windows x86-64 games were tested through FEX, Steam Linux
Runtime and Proton Experimental. Some launch and run with low frame rates,
others crash during play. No shared crash cause is established and frame rates
are unmeasured. Results depend on the individual game, so test each one.

## Sources and credit

- **Valve and Steam Runtime contributors** supply the native client and runtime
  directly from Valve's servers. The inspected
  [ARM64 client manifest](https://client-update.steamstatic.com/steam_client_steamdeck_publicbeta_linuxarm64)
  has version `1791856936`, channel `steamdeck_publicbeta`. The downloaded seed
  was checked against the manifest's SHA256 before installation.
- **Shuuri Labs and Pocknix contributors** supply the working home-directory
  layout, channel choice, libibus link and desktop wrapper contract. Adapted
  from `shuuri-labs/pocknix-os` at
  `ba1de097fb0e0df07bcb32f05dc8e957d62090bc`, particularly
  [pocknix-steam-install](https://github.com/shuuri-labs/pocknix-os/blob/ba1de097fb0e0df07bcb32f05dc8e957d62090bc/packages/shared/pocknix-steam/pocknix-steam-install)
  and its adjacent `steam`, `steam.desktop`, `PKGBUILD` and icon. Recipe and
  icon hashes are in `sources.json`. Adapted glue retains GPL-2.0-or-later. The
  original license is in `licenses/pocknix-GPL-2.0.txt` and is installed at
  `/usr/local/share/licenses/odin-steam-arm64/LICENSE`.
- The [Valve ARM64 steamrt3c runtime](https://repo.steampowered.com/steamrt3c/images/3c.0.20261103.268067/)
  is pinned to `3c.0.20261103.268067` (updated from `3c.0.20260824.257593` on
  2026-12-08), checked against its published
  [SHA256SUMS](https://repo.steampowered.com/steamrt3c/images/3c.0.20261103.268067/SHA256SUMS).
  This repository does not redistribute the client or runtime binaries.

| Download | SHA256 |
|---|---|
| `bins_linuxarm64_linuxarm64.zip.1aa8d441995b889cdf503b9162d4d459c3c4f553` | `9a83661b1d254596d680d64bb36f777d523cb59495c224307b5313276b586129` |
| `steam-runtime-steamrt-arm64.tar.xz` (`3c.0.20261103.268067`) | `bc4c1319d24edbd228e62fa7cd351e730fcf1c9d568c497dd23609860e965960` |

## Installation and desktop integration

The active Arch Linux ARM repositories provide no native Steam package.
`native/install-steam-arm64.py` verifies the two pinned archives, checks board
and architecture, refuses existing Steam state and extracts as the desktop
user. The seed has Windows-style separators in some paths and three relative
library symlinks. Extraction normalizes separators and accepts only those
reviewed symlinks. Its ZIP records binaries without execute permissions, so
ELFs and shebang scripts receive executable permissions.

Installed host dependencies: `openal 1.25.2-2`, `libibus 1.5.34-2`,
`lsof 4.99.7-1`, `xorg-xauth 1.1.5-1`, `xorg-server-xvfb 21.1.25-1` and
`libxmu 1.3.1-1`. libcups was already installed. Packages came from signed ARM
repositories. On the ROCKNIX 7.2 kernel, pacman needed the per-command
`--disable-sandbox-filesystem` workaround for missing Landlock support. The
mainline kernel has Landlock (see [mainline-kernel.md](mainline-kernel.md)).

On-device layout:

- `~/.local/share/Steam/steamrtarm64/`: native client and bundled libraries.
- `~/.local/share/Steam/steam-runtime-steamrt-arm64/`: verified Valve runtime.
- `~/.local/share/Steam/lib/aarch64-linux-gnu/`: relative links to runtime
  libibus, GTK2 and GDK2. Host glibc and Mesa remain in use.
- `~/.steam/`: relative root, steam and SDK links following the upstream recipe.
- `/usr/local/bin/steam`: `native/steam-arm64`, with client directory first on
  `LD_LIBRARY_PATH`, pressure-vessel tools on `PATH`, correct working directory
  and a channel guard (adapted from Pocknix `a0fa8ea1c3`, 2026-12-08) that
  preserves stable (`''`), `steamdeck_stable` and `steamdeck_publicbeta` while
  resetting only unsupported channels. It uses the live session's XWayland display.
- `/usr/local/share/applications/steam.desktop`: application launcher and
  `steam://` handler. The default MIME association reads `steam.desktop`.
- `~/.config/hypr/steam-arm64.lua`: `native/steam-arm64-window.lua`, loaded after
  Omarchy defaults. Sizes the sign-in window to 900×560, bounds the main window
  to 86% of monitor size if floated, and caps `Friends List` to 420×86% of
  monitor height (619px on the Portal's 1280×720 logical display, avoiding
  stock Omarchy's hardcoded 460×800 overflow; tracked upstream in
  [omacom/omarchy#20847](https://github.com/omacom/omarchy/pull/20847)).

To reproduce, download the exact artifacts listed above into a staging
directory and run as the desktop user:

```bash
python3 native/install-steam-arm64.py CLIENT_ZIP RUNTIME_TAR
```

Install the wrapper, desktop entry, icon and original license at the paths
above. Copy the Lua fragment into the user's Hyprland directory and add
`require("hypr.steam-arm64")` once to `hyprland.lua`. Validate with
`hyprctl reload` and `hyprctl configerrors` in the desktop session. Launch
Steam from the app drawer to let Valve finish downloading its payload. Valve's
updater manages the installed client afterwards, so these hashes pin the
initial seed and runtime, not every later self-update.

To remove it, undo the wrapper, desktop entry, icon and the single Lua require,
then archive the Steam tree and links. Preserve account and game state before
touching them.

## Client findings

- The first launch downloaded the remaining 666,784 KB client update.
  `steam`, `steamui.so` and the web helper are AArch64 ELFs.
- The updated client failed to load `libgtk-x11-2.0.so.0`. Current ALARM has
  no `gtk2`, and `gtk2-compat` only attempts GTK3 substitution. Valve's
  verified runtime contains ARM64 GTK2/GDK2, and relative links to just those
  libraries resolved the failure without putting the full runtime library
  directory ahead of host libraries.
- `steam-runtime-launcher-service` was not on `PATH`. The wrapper now includes
  the ARM64 pressure-vessel tools directory (updated on 2026-12-08 to
  `3c.0.20261103.268067`, launcher version `0.20261103.0`, backed up under
  `~/.local/state/steamrt3c-update/20261209T064507Z/backup`).
- Unconditionally writing `steamdeck_publicbeta` to `package/beta` on every
  launch caused an update loop when an account was set to stable (`''`): Steam
  downloaded `steam_client_linuxarm64` (`1794536281`) and displayed a restart
  banner on every launch, then the next wrapper run overwrote `package/beta`
  before the update could apply. Replacing the unconditional write with Pocknix's
  channel guard (`a0fa8ea1c3`) fixes the loop.
- The default 466×294 sign-in window clipped the QR area. The user-owned
  window rule sizes it to 900×560.
- Steam GPU enumeration reports Turnip Adreno 740, Mesa 26.2.4.
- The client logs missing optional ARM32 GPU-query binaries and an XRandR
  output-info warning. Neither prevents the client from working.

## FEX guest runtime

Steam downloads FEX app `3127680` (build `24136555`, version
`FEX-2607-76-g37265b1`, `37265b109a4bba9e10241972dfcb3d1fdb8f3f9a`). Its
`fex-compat-tool` expects an x86 guest tree at `/usr/share/guestos/fex-mesa`,
which is absent, and its own `rootfs/` directory is empty. FEX logs report the
missing `graphics_provider.json`. The fix follows Pocknix at the existing pin:

- Official FEX Arch guest image, `ArchLinux/2026-01-08/ArchLinux.sqsh`, SHA256
  `cb059973b7953ad9165845529655189b96f9a174b14a6a149c87ec884b0c5e90`.
- Pocknix's `packages/shared/fex-rootfs/PKGBUILD` pins that image and overlays
  x86 Turnip **26.2.4-1**, libdisplay-info **0.3.0-1** and xcb-util-keysyms
  **0.4.1-5**, avoiding the older image's Vulkan feature limitations. Only those
  libraries and their original license files are extracted from the verified
  Arch packages. Hashes and download URLs are recorded in `sources.json`.
- Since 2026-11-23 the installer departs from the Pocknix pins in two ways.
  It installs Turnip **26.3.1-2** to match the host `mesa` package, and it
  adds the 32-bit driver and the 32-bit copies of both dependency libraries
  (`lib32-vulkan-freedreno` 26.3.1-2, `lib32-libdisplay-info` 0.3.0-1,
  `lib32-xcb-util-keysyms` 0.4.1-2), which 32-bit games need. It refuses to
  run when the host Mesa release differs from its pinned guest release.
- `native/install-steam-guest.sh` checks board, architecture and all seven hashes
  before creating `/usr/local/share/odin-steam/guest/`. It refuses existing guest
  state. The base image remains intact. The small overlay carries the updated
  libraries and the two-architecture graphics-provider manifest.
- `native/odin-steam-guest-mount` and `native/odin-steam-guest.service` present
  the image plus overlay as a **read-only** library filesystem at the exact
  path Valve's tool expects, using squashfs, loop devices and overlayfs.
- This uses the Steam-provided FEX engine and thunks. No system-wide binfmt
  translator, alternate host OS or VM is required. The mount layout and
  graphics-provider contract are adapted from Pocknix with its GPL notice
  retained. FEX, RootFS, Mesa and dependency authors are credited in the README
  and in [CREDITS.md](../CREDITS.md).

With the guest mounted, Valve's FEX runs the guest `/usr/bin/uname -m` and
prints `x86_64`. Boot persistence of the guest service is configured but has
not had a separate reboot test.

To roll back, stop and remove the guest service only after translated games
exit, then unmount the guest tree before removing its files. Do not force an
unmount of a busy runtime.

## Keep guest and host Mesa on the same release

Translated games load the guest tree's x86 Turnip, not the host driver. The
host `mesa` package drives the compositor and desktop applications. Both share
the one GPU, so the guest drivers must be the same Mesa release as the host.

Record, 2026-11-22: a host update from Mesa 26.2.6 to 26.3.1 left the guest at
26.2.4. Every Proton game launch then ended in a kernel GPU hang recovery
(`hangcheck recover!`, offending task `dxvk-submit`) within 40 seconds to 6
minutes, 11 of 11 launches. Tests, each launched by the maintainer with Alien
Isolation:

| Host Mesa | Guest Turnip | Result |
| --- | --- | --- |
| 26.3.1 | 26.2.4 | Recovery on every launch |
| 26.2.6 files restored | 26.2.4 | 62 minutes, no recovery |
| 26.3.1 with Mesa commit `3283fdb9bf2` reverted | 26.2.4 | 36 minutes, no recovery |
| 26.3.1 | 26.3.1 | No recovery from 2026-11-22 23:00 to 2026-11-23 05:26, three games launched |

Commit `3283fdb9bf2` changes the A740 value of `SP_DBG_ECO_CNTL` from
`0x10000000` to `0x10200000`, so a 26.3.1 host and an older guest write
different values to one GPU. Xwayland 24.1.14 in place of 24.1.15 made no
difference. The older guest also logged GPU translation faults
(`type=TRANSLATION source=BR_SP`) in every run since 2026-11-14. With the
guest at 26.3.1 none were logged in that session.

`native/update-steam-guest-turnip.sh` replaces both guest drivers
(`usr/lib` and `usr/lib32`) from the verified Arch packages
`vulkan-freedreno` and `lib32-vulkan-freedreno` **1:26.3.1-2**, whose build
string `26.3.1-arch1.2` matches the host package. It stops the guest mount,
so close Steam first, and it saves the previous drivers to the backup
directory it is given. `install-steam-guest.sh` pins the same two packages
since 2026-11-23. The 32-bit files in the maintainer's overlay were added on
the device on 2026-10-20 outside the installer. They are byte-identical to
the files the installer now extracts.

`native/odin-steam-guest-mesa-check` compares the host `mesa` release with
the `Mesa` version string in each guest driver. It reads the mounted guest
tree, or the overlay when the guest is not mounted. It exits 1 on a mismatch
or when an installed guest has no readable driver, 2 when the host version
cannot be read, and it ignores a package rebuild of the same Mesa release.
Release candidates never compare equal. Both scripts above install it to
`/usr/local/libexec/`. Three places use it:

- `native/steam-arm64` refuses to start Steam on a mismatch and posts a
  critical notification. `ODIN_STEAM_ALLOW_MESA_MISMATCH=1` skips the check.
- `native/portal-update/apply-update.py` runs it after a package update,
  prints any failure and writes it to `guest-mesa-check` in the bank.
- By hand after any host Mesa change:
  `/usr/local/libexec/odin-steam-guest-mesa-check`.

Checked 2026-11-23 on the desktop only: the installer's six package hashes
against fresh downloads from the Arch archive with valid signatures, its
extraction into a scratch overlay, the check against the real drivers
(match, package rebuild, mismatch, no guest tree, unreadable driver) and the
launcher's refusal with a stub check. The launcher and the check were
installed on the maintainer's Portal on 2026-11-23 with the device owner's
go-ahead. The replaced launcher matched the repository's previous version
and is kept in `~/.local/state/steam-mesa-guard/20261123T183048Z/`. On the
device the check exits 0 against the installed pair and 1 against a
simulated host release of 26.3.2. A review the same day changed the check,
the launcher and `update-steam-guest-turnip.sh`: the updater now refuses a
backup directory that is already used, restores both drivers and remounts
the guest if a step fails, and runs the check before it finishes. Those
revisions were tested on the desktop with stubbed system commands and the
real driver packages. The revised launcher and check were installed on the
Portal the same day, with the previous pair kept in
`~/.local/state/steam-mesa-guard/20261123T201518Z/`. Not yet run on the Portal: the installer on a clean
system, `update-steam-guest-turnip.sh` and the changed update tool. The two 26.3.1-2 driver hashes recorded on
2026-11-22 were swapped between the file names and are corrected here.

When a new host Mesa release arrives, change `guest_mesa` and the two driver
hashes in both scripts together, from the matching packages in the Arch
archive. The carried revert is on
`TechLuddite/mesa` branch `portal/26.3.1-a740-eco-revert` for the case where
no matching guest package exists. See
[C036](upstream-prs/036-mesa-a740-mixed-version-hang.md).

## Per-game launcher fix

Some Linux x86 game launcher scripts set `LD_LIBRARY_PATH=.` before starting
the game. That drops the container's library paths, and the ARM FEX executable
can no longer load `libstdc++.so.6`. Changing only the launcher's path
assignments to prepend the local directory while
keeping the inherited container paths fixes the launch. The original launcher
is not redistributed. Steam file verification or a game update may restore it,
so inspect any changed launcher before reapplying. Roll back by restoring the
saved original launcher.

## Performance leads

None of these is applied or measured. Measure a short scene with the current
route and settings first, recording frame times and resolution.

1. Lower 3D render scale, shadows and antialiasing one change at a time. Godot
   documents [resolution scaling](https://docs.godotengine.org/en/4.6/tutorials/rendering/multiple_resolutions.html)
   for GPU-bound cases. A resolution change also separates GPU load from
   translation or CPU limits.
2. Compare a native ARM64 Proton build against the x86 Proton and FEX route,
   with an isolated prefix and the working saves preserved. Valve documents
   [ARM64 builds](https://github.com/ValveSoftware/Proton#arm64-builds). A
   candidate, CachyOS Proton `cachyos-11.0-20261005-slr-arm64` (version
   `1791145021`, archive SHA256
   `e59b646e73de4af21ff2f6c795b28e7b6c889214b3c6daf8e65a56634cd06c37`, SHA512
   matching the pinned Pocknix recipe), is extracted under
   `Steam/compatibilitytools.d/` but not selected or launch-tested. Its
   runtime-manifest requirements must be resolved first. Credit
   [CachyOS Proton contributors](https://github.com/CachyOS/proton-cachyos/releases/tag/cachyos-11.0-20261005-slr),
   Valve, Wine and component authors and
   [Pocknix's packaging recipe](https://github.com/shuuri-labs/pocknix-os/blob/ba1de097fb0e0df07bcb32f05dc8e957d62090bc/packages/shared/proton-cachyos/PKGBUILD).
3. For Godot games, test the Mobile rendering method only after the simple
   settings comparisons. Its
   [renderer documentation](https://docs.godotengine.org/en/4.6/tutorials/rendering/renderers.html)
   describes lower rendering cost and fewer features.

Startup notes from one Unity 6 game: Unity initialization appears at about 53 s
and the main menu at about 82 s, with roughly 45 to 48 s spent in Steam before
the game process starts. Loading a saved map took 29.9 s and 35.1 s, dominated
by scene loading and terrain chunk creation. A locale comparison (7.00 s for
`en_US.UTF-8`, 6.33 s for `C`) did not justify a change. CPU governors were
already at performance. The high-capacity cores are CPUs 3 to 7, so an
affinity test must not assume they start at CPU4. FEX's MonoHacks and
multiblock settings were already enabled.

When backing up a Proton prefix, preserve Wine symlinks without following
them, especially `z:` pointing at `/`. OBS shows fullscreen games as black
(backlog G1), so use native screenshots for visual checks.
