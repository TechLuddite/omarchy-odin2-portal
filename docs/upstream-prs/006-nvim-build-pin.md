# C006: Pin the LazyVim starter and preserve the build user home

Target: [omacom/omarchy-pkgs](https://github.com/omacom/omarchy-pkgs).
Status: `prepare_patch`. Priority: 1. Initial evidence October 13, reviewed
October 15, 2026. The package-only part is submitted separately as
[C026](026-nvim-repackage-build-tree.md).

## Scopes

| Scope | Content | State |
|---|---|---|
| C006-HOME | Preserve the build caller's HOME | Local isolation patch, not submitted |
| C006-PIN | Pin the LazyVim starter immutably | Resolved upstream in `omacom/omarchy-pkgs` `8b982ff65a` (`2026-11-28`, `_starter_commit=803bc181d7c0d6d5eeba9274d9be49b287294d99`) |
| C006-META | Describe the bundled Neovim license notices | Local metadata patch, not submitted |
| C026 | Package-only XDG source selection | Submitted as draft PR 2116 |

## Problem

The inspected package fetches a moving starter URL with a fixed checksum, so
later branch movement breaks source retrieval. It overrides HOME during build
and relies on build-time XDG exports during package-only runs.

## Proposed change

Pin the starter archive to an immutable revision and checksum, isolate Neovim
through XDG build directories, retain its Apache-2.0 notice and fail clearly on
plugin sync errors. Keep this separate from ARM catalog work. The package-only
source paths are covered by C026.

## Evidence

Adapted from omarchy-pkgs `aa66710369169d7b7c0eb885dd6f592dd5c5a3bd`. The
native package built and 52 plugin specs load. This is a reproducibility
proposal, not proof of an architecture-tag defect. The October 13 recipe at
`602821f98dca0736510d61c820353b9267f84a1f` and the October 15 recipe at
`ccdf1bde657c5840506ee9bb259bde339b80dfd4` are byte-identical to the inspected
input. The [upstream review record](upstream-review.json) lists the queue
checks. Local recipe: [native/packages/omarchy-nvim/PKGBUILD](../../native/packages/omarchy-nvim/PKGBUILD).

[PR #1146](https://github.com/omacom/omarchy-pkgs/pull/1146) preclones lazy.nvim
and retries before starting headless Neovim. Its diff leaves HOME and
package-only XDG behavior unchanged.

### Draft patches

- [Build/package isolation](patches/006-nvim-build-isolation.patch) applies to
  the recipe at `602821f9` (byte-identical at `ccdf1bde`). It preserves HOME and
  makes package-only source paths explicit. Apply and syntax checks pass, and
  the equivalent native package-only build passed with dummy user XDG paths.
- [License metadata](patches/006-nvim-license-metadata.patch) describes the
  inspected MIT, Apache-2.0, GPL-3.0 and CC0 cache and starter notices. Original
  notices stay installed. Apply checks pass, and pacman metadata of the native
  revision 2026.9.21-8 lists all four license families. No licensing grant is
  changed. [C012](012-theme-license-notices.md) tracks the remaining theme
  declaration gaps.

## Before submission

- Test clean makepkg, package-only/repackage behavior and isolated plugin paths.
- Define how cached plugin revisions are locked. An immutable starter alone does
  not pin every plugin.

## Upstream check, 2026-12-08

Confirmed against `omacom/omarchy-pkgs` `master` (`b0ee83d7bce6`): commit
`8b982ff65a` (`2026-11-28`, "omarchy-nvim: pin LazyVim starter commit and fix
namcap $startdir errors") pinned `_starter_commit=803bc181d7c0d6d5eeba9274d9be49b287294d99`
with explicit `sha256sums`, resolving `C006-PIN`. `build()` still exports
`HOME="$srcdir/build-home"` (`C006-HOME` open) and `license=('MIT')` omits the
bundled non-MIT plugin notices (`C006-META` open). `package()` still reads
`$XDG_CONFIG_HOME/nvim` and `$XDG_DATA_HOME/nvim` (tracked in
[C026](026-nvim-repackage-build-tree.md)).

## Credits

Ryan Hughes/Omarchy packaging (MIT), Folke/LazyVim and plugin authors (their
individual licenses). See [source pins](../../sources.json) and
[credits](../../CREDITS.md).
