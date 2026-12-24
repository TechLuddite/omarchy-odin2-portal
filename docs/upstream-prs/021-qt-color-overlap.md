# C021: Coordinate Qt 6.12 palette compatibility instead of duplicating the fix

Target: [omacom/omarchy](https://github.com/omacom/omarchy).
Status: `coordinate_existing_pr`. Priority: 3. Reviewed October 15, 2026. Not
submitted.

## Problem

The port's [`fix-qt-color.py`](../../native/fix-qt-color.py) limits the relevant
QtQuick imports to 6.11. This repaired an invisible bar and undefined palette
roles on Qt 6.12. The mapper also namespaces shared Ui controls to avoid generic
type collisions, which is part of [C003](003-controller-touch-editor.md). See the
[bring-up notes](../bring-up.md) for the local diagnosis.

## Existing upstream work

- [#14553](https://github.com/omacom/omarchy/pull/14553), merged October 8 into
  `quattro`, qualifies the shell palette with `Commons.Color`.
- [#14845](https://github.com/omacom/omarchy/pull/14845), merged October 10,
  enables a packaged import-version workaround for plugin compatibility.
- [#14597](https://github.com/omacom/omarchy/pull/14597), open, handles existing,
  newly added and updated plugin palette references.
- [#15265](https://github.com/omacom/omarchy/pull/15265), open, backports the
  palette fix to `v4-0-4`.

## Proposed direction

Do not propose the port's rewrite script as a new core fix. If a complementary
mobile source patch is useful, use the same qualified palette convention in
mobile's own files and check interaction with these migrations and workarounds.
Mobile still has unqualified source references at `08baab5c`, but source text
alone does not establish the behavior of a package whose build applies
compatibility rewrites.

The useful contribution is coordinated mobile/plugin or stable-branch validation
of the existing work. Any separate patch must demonstrate a remaining gap on its
intended branch and Qt versions. The core default branch was `quattro` at
`8a787b6a8bec830b04543bf14c760ee0a10591f6`.

## Upstream check, 2026-12-23 (resolved for Portal)

Confirmed on `omacom/omarchy` `quattro` (`d5d5415288a3`) and the live Portal (`omarchy-dev 4.6.0.r9575.ga94a472-1`, Qt 6.12):

- `#14553` and `#14845` merged in October 2026, `#15265` (`4.0.4` backport) closed `2026-10-18`, and `#14597` remains open upstream only for cloned built-in plugins.
- The Portal retired `omarchy-mobile` and runs stock Omarchy on Qt 6.12 cleanly without `fix-qt-color.py`. No upstream contribution is needed.

## Credits

Omarchy and mobile contributors, the linked PR authors and Qt/Quickshell
contributors.
