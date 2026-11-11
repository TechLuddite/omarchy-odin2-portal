# Upstream contribution catalog

Fixes found while porting Omarchy to the AYN Odin 2 Portal, tracked as one card
per proposed upstream change. Each card states the problem, the owning
project, the proposed scope, credits, evidence and the remaining checks.
[contribution-catalog.json](contribution-catalog.json) is the structured index,
and [upstream-review.json](upstream-review.json) records the upstream
revisions and related PRs checked for overlap.

Card numbers are stable identifiers. C024 and C025 are unused.

## Cards

| Card | Change | Owner | State |
| --- | --- | --- | --- |
| [C001](001-bluetooth-bond-state.md) | Distinguish Bluetooth trust, pairing and saved bonds | omarchy-mobile | [PR #1](https://github.com/SimonSchubert/omarchy-mobile/pull/1) open |
| [C002](002-controller-back.md) | Keep dedicated Back input distinct from Select | Controller Control | Merged |
| [C003](003-controller-touch-editor.md) | Ordinary-window mapper with searchable live shortcuts | Controller Control | Covered by merged work |
| [C004](004-chromium-host-paths.md) | Resolve Chromium native-message helper paths | omarchy-mobile | Research |
| [C005](005-emacs-scoped-setup.md) | Avoid a full theme switch during Emacs setup | omarchy-emacs | Needs refresh |
| [C006](006-nvim-build-pin.md) | Pin the LazyVim starter, preserve the build home | Omarchy packages | Needs refresh |
| [C007](007-mobile-dialog-size.md) | Keep file and render dialogs within handheld bounds | omarchy-mobile | Needs refresh |
| [C008](008-portal-microphone.md) | Portal onboard microphone through DMIC3/SWR_MIC7 | ROCKNIX | [PR #3514](https://github.com/ROCKNIX/distribution/pull/3514) merged |
| [C009](009-arm-recipes-overlap.md) | Existing ARM recipes, avoid duplicate PRs | Omarchy packages | Existing upstream work |
| [C010](010-docker-kernel.md) | Docker firewall kernel prerequisites | ROCKNIX | Research |
| [C011](011-fullscreen-capture.md) | Fullscreen black capture | wf-recorder | Research |
| [C012](012-theme-license-notices.md) | License notices for cached theme plugins | Omarchy packages | Research |
| [C013](013-selectable-keyboard-hooks.md) | Let the mobile shell dismiss an alternative keyboard | omarchy-mobile | Needs refresh |
| [C014](014-gamepad-mode-isolation.md) | Gate desktop gamepad actions while games own input | Controller Control | Covered by merged work |
| [C015](015-responsive-app-drawer.md) | Derive app-drawer columns from usable width | omarchy-mobile | Needs refresh |
| [C016](016-overview-window-previews.md) | Bounded per-window previews in the overview | omarchy-mobile | Needs refresh |
| [C017](017-keyboard-log-redaction.md) | Keep entered text out of keyboard diagnostics | moarchy-keyboard | [PR #1](https://github.com/SimonSchubert/moarchy-keyboard/pull/1) open |
| [C018](018-controller-key-aliases.md) | Accept more Hyprland/XKB key names in mapper actions | Controller Control | [PR #4](https://github.com/perminder-klair/omarchy-controller-control/pull/4) merged |
| [C019](019-controller-auxiliary-inputs.md) | Explicit option for auxiliary media-key input | Controller Control | Needs refresh |
| [C020](020-app-icon-fallback.md) | Keep app icons visible when themed lookup is empty | Omarchy AppLibrary | Needs refresh |
| [C021](021-qt-color-overlap.md) | Qt 6.12 palette compatibility | Omarchy | Existing upstream work |
| [C022](022-portal-rear-paddles.md) | Expose the Portal rear paddles in the board device tree | ROCKNIX | Needs refresh |
| [C023](023-package-license-files.md) | Install the MIT notices in Try and Omazed packages | Omarchy packages | Needs refresh |
| [C026](026-nvim-repackage-build-tree.md) | Neovim package-only source isolation | Omarchy packages | Draft PR 2116 open |
| [C027](027-controller-os-mode-grab-note.md) | Document that OS mode hides the controller from other readers | Controller Control | [PR #15](https://github.com/perminder-klair/omarchy-controller-control/pull/15) open |
| [C028](028-orb-dock-right-click.md) | Orb right-click skips the dock's transparent band | Orb | Issue drafted |
| [C029](029-qualcomm-platform-needs-uefi.md) | Snapdragon detection requires UEFI | Omarchy | [PR #17977](https://github.com/omacom/omarchy/pull/17977) open |
| [C030](030-kernel-htr3212-leds.md) | HTR3212 joystick ring LEDs in IS31FL32xx | Linux | Draft, not sent |
| [C031](031-kernel-ayn-odin2-gamepad.md) | AYN Odin 2 gamepad driver with rear grips | Linux | Draft, not sent |
| [C032](032-kernel-portal-touch-orientation.md) | Portal device tree touch orientation | Linux | Draft, not sent |
| [C033](033-sdl-ayn-odin2-mapping.md) | SDL mapping for the Odin 2 gamepad | SDL | Draft, not sent |
| [C034](034-kernel-q6apm-dai-ack.md) | q6apm-dai playback DSP wedge after a stream stop | Linux | Draft, not sent |

State meanings: "Needs refresh" means the local evidence is older than the
current upstream branch and the overlap must be rechecked before a patch.
"Research" means a problem is confirmed but no accepted fix exists. "Existing
upstream work" means a related change is already proposed or merged upstream.

## Patches

[patches/](patches/) holds the exported patches that cards link to. Each card
names the base revision its patch applies to.

## Adding or updating a card

1. Check the owning project's current default branch, open issues and PRs, and
   record the revision you checked.
2. Keep one change per card. Retain original notices, include a small
   reproducer, and separate synthetic fixtures from physical results on the
   Portal.
3. Add the issue or PR link to the card and to this table once it exists.

Cards hold source links and summarized results. Raw logs, screenshots, device
dumps, keys and recovery images are not published.
