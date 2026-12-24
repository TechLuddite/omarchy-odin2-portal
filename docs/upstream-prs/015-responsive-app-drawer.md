# C015: Derive app-drawer columns from usable width

Target: [SimonSchubert/omarchy-mobile](https://github.com/SimonSchubert/omarchy-mobile).
Status: **Retired** (2026-12-23, maintainer approved; `omarchy-mobile` retired on the Portal). Priority: 2. Reviewed October 15, 2026. No
generic draft and not submitted.

## Problem

The mobile drawer fixes its column count at four, so landscape leaves large
cells while narrower layouts cannot choose their own density.

## Local change

The local patch derives columns from the grid's usable width after sheet padding
and a minimum icon/label/touch-cell width. It clamps empty geometry and preserves
a viewport anchor without rebuilding the search model. It is a guarded patcher
for the Portal's user-owned mobile shell, not a pristine upstream patch.

## Evidence

Native evidence includes 11 landscape and six portrait columns, search preserved
across rotation, keyboard-open geometry, QML parsing and rejection of repeat or
changed-source runs. The combined drawer layout is confirmed on the device. The
local source is based on mobile pin `08baab5c38573d0e65f74c362cdfd2a5a25e8399`.
The October 15 review found that same default branch, no open or closed PRs and
no open issues. Prior-art source and reference hashes are in
[sources.json](../../sources.json). See the
[upstream review record](upstream-review.json).

## Before submission

- Recheck the current branch, issues and PRs.
- Decide whether density and minimum width should be user-configurable.
- Extract a minimal patch against pristine source.
- Verify non-Portal widths, external outputs, scale changes and scrolled-position
  behavior.

## Credits

Simon Schubert and the mobile, Quickshell and Qt contributors keep source
authorship.
