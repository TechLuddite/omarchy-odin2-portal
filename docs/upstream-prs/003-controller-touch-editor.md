# C003: Offer an ordinary-window mapper with searchable live shortcuts

Target: [perminder-klair/omarchy-controller-control](https://github.com/perminder-klair/omarchy-controller-control).
Status: `merged`. Submitted October 18, 2026 as PRs #5 to #8, which the
contribution catalog records as merged, together with follow-ups #13 and #14.
PR #5 indexed the dependent stack through #11 ([C014](014-gamepad-mode-isolation.md)),
and all of them referenced the upstream maintainer's concurrent PR #3. Priority: 2.

## Problem

The original editor interaction makes handheld touch and on-screen keyboard
access difficult, and assigning actions benefits from the current live shortcut
catalog.

## Change

Four upstream-based branches form a review stack:

| Branch | PR | Scope |
|---|---|---|
| `pr/003a-editor-window` | #5 | Optional ordinary window for editing mappings |
| `pr/003b-live-shortcuts` | #6 | Pick mappings from current Hyprland keyboard shortcuts |
| `pr/003c-key-picker` | #7 | Searchable standard-key picker |
| `pr/003d-mapping-context` | #8 | Show potential compositor mapping overlaps |

The shared form retains custom keys, commands and descriptions. A single
service-owned editor preserves drafts and capture across bar and window access,
and keyboard focus scrolls into view. B reads public Hyprland JSON instead of a
private v11 cache. C offers 119 validated keys. D shows alias-aware potential
compositor overlap without Portal device guesses or inferred native application
behavior. These use the shared UI controls, and the upstream proposal uses
generic dropdown behavior in place of the Portal's full-window picker. The CLI
and configuration format are unchanged.

Related splits: key aliases are [C018](018-controller-key-aliases.md),
auxiliary input nodes are [C019](019-controller-auxiliary-inputs.md) and Qt
palette overlap is [C021](021-qt-color-overlap.md).

## Validation

The four isolated real-Qt fixtures pass, with only the compositor layer wrapper
replaced. Pure/mocked counts are 19 chord, 16 shortcut, four keyboard and 16
overlap tests, plus four parser tests when C018 is applied. No live input or
audio test ran for the upstream branches.

On the Portal, the installed plugin also carries a full-height selection overlay
for both catalogs, with Back/search controls and a scrollable list. Live
rendering and selection of both catalogs are confirmed on the device. The 59
mapper regressions pass with the shared `qs.Ui.Button`, result/search surfaces
and popup foreground roles. [Themed UI](../themed-ui.md) tracks the light/dark
shared-style checks.

Open: physical and fresh ARM checks, touchscreen keyboard, real popup and broader
accessibility acceptance on non-Portal desktops.

## Credits

Parminder Klair/Controller Control (MIT), Omarchy shortcut metadata and Qt
contributors. The shortcut reader follows the ownership design of
TechLuddite/Luddite Gestures as inspected prior art, without copying gesture
code. Fork: [TechLuddite/omarchy-gamepad-mapping](https://github.com/TechLuddite/omarchy-gamepad-mapping).
See [source pins](../../sources.json), [credits](../../CREDITS.md) and
[repositories](../repositories.md).
