# C028: Orb desktop right-click skips the stock dock's transparent band

Target: [tcballard/omarchy-plugin-orb](https://github.com/tcballard/omarchy-plugin-orb).
Status: filed by the maintainer on 2026-11-12 as [issue #17](https://github.com/tcballard/omarchy-plugin-orb/issues/17). Upstream was rechecked that day: `main` still at `d3d20152`, `desktop-click.lua` unchanged, no overlapping issue or PR.

## Problem

Orb's `desktop-click.lua` opens the wheel on right-click only when no mapped
non-background layer's geometry contains the pointer. Omarchy's stock dock
(`omarchy-dock`, `DockWindow.qml` in `omarchy-dev`) stays mapped as a full-width
layer whose height includes `popupRoom`, and it uses an input mask so clicks
outside the dock body fall through. Orb sees the whole band as a panel and
passes the click. The click then reaches the wallpaper and Omarchy's background
switcher opens. Orb's README already describes this exclusion ("Conservative
panel bounds, including the dock's transparent area, are excluded").

On the Portal the band is 1280x245 logical. With the on-screen keyboard shown,
the dock keeps clear of the keyboard and moves to y 275 to 520, so roughly half
of the visible desktop above the keyboard cannot open Orb.

## Evidence

- Observed on the device on 2026-11-06: with the on-screen keyboard up,
  right-click on the desktop opens the background switcher instead of Orb over
  most of the screen outside the keyboard.
- `hyprctl layers -j` with the keyboard shown: `omarchy-dock` 0,275 1280x245 at
  level 2, `moarchy-keyboard` 0,520 1280x224, background 1280x720.
- A second cause was in this project and is fixed: the touch plugin's
  `odin-desktop-keyboard-dismiss` surface was a full-screen overlay layer with a
  16x48 input mask while the keyboard showed (commit `863608d`). After that fix
  the remaining dead area matches the dock band.
- Read without running: Orb `main` at `d3d20152` (v0.3.0, 2026-10-30) has the
  same `desktop-click.lua` as installed 0.2.0 (`14b6c348`). No existing issue or
  PR covered it on 2026-11-06.
- Not checked: whether the bottom band (y 475 to 720) also skips Orb with the
  keyboard hidden. The code predicts it does.

## Draft issue

Title: Desktop right-click skips the dock's whole transparent band, which grows into the desktop when an on-screen keyboard is shown

Body:

I suggest Orb treat a click inside the dock's transparent band as a desktop
click when the pointer is outside the dock's visible body. Today the band
removes a large part of the desktop from right-click, and the click falls
through to the wallpaper's background switcher instead.

**What happens**

`desktop-click.lua` passes the click when any mapped non-background layer's
geometry contains the pointer. Omarchy's stock dock (`omarchy-dock`) stays
mapped as a full-width layer sized for its popups and uses an input mask, so
clicks outside the dock body reach the wallpaper. Orb sees the whole band as a
panel and passes. Omarchy then opens the background switcher. The README
mentions that the dock's transparent area is excluded, so this may be a known
trade-off.

On an AYN Odin 2 Portal (1280x720 logical) the band is 1280x245. With an
on-screen keyboard shown, the dock moves above the keyboard, and the band
covers y 275 to 520. About half of the visible desktop then opens the
background switcher on right-click.

`hyprctl layers -j` with the keyboard shown:

```
0 omarchy-background 0 0 1280 720
2 omarchy-bar 0 0 1280 30
2 omarchy-dock 0 275 1280 245
2 moarchy-keyboard 0 520 1280 224
```

**Environment**

- Orb 0.2.0 (`14b6c348`). `desktop-click.lua` on `main` at `d3d20152` (v0.3.0) is unchanged, read but not run.
- omarchy-dev 4.0.0.r7083.g81fd2d2-1, Quickshell 0.3.2.r7.g2b4501a-1, Hyprland 0.56.2 (`efb50993`)
- moarchy-keyboard 0.1.0-5 as the on-screen keyboard
- Display 1080x1920 at scale 1.5, rotated to landscape

**Possible directions**

I may be missing an API that exposes a layer's input region to Lua. If there
is none, two options come to mind:

1. Ask the dock for its body rectangle (for example through `omarchy-shell`
   IPC) and exclude only that rectangle plus any open dock menu.
2. Let the shell's background surface report its right-click to Orb, since it
   already receives exactly the clicks that no other surface accepted.

I have not checked whether the same band at the bottom of the screen skips Orb
with the keyboard hidden. The code suggests it does.

I can test a change on the Portal with and without the keyboard.

## Upstream check, 2026-12-23

Confirmed on `tcballard/omarchy-plugin-orb` `main` (`9db04a1976b1`, `v0.4.0`):

- [Issue #17](https://github.com/tcballard/omarchy-plugin-orb/issues/17) remains `OPEN` with zero comments.
- Orb `v0.4.0` (PR `#18`, merged `2026-11-23`) added desktop right-click fixes under the full-screen bar and on named workspaces and was deployed to the Portal (`io.github.tcballard.orb.local-0.4.0`) on 2026-12-23. Because the Portal runs with `"dock": {"visibility": "off"}` in `~/.config/omarchy/shell.json`, the dock band no longer affects the reference Portal.

## Open

- Confirm the bottom band without the on-screen keyboard on the device, or keep
  the sentence that says it was not checked.
