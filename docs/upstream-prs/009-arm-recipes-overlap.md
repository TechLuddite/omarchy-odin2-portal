# C009: Existing ARM recipes: avoid duplicate upstream PRs

Target: [omacom/omarchy-pkgs](https://github.com/omacom/omarchy-pkgs).
Status: `already_upstream`. Priority: 3. Initial evidence October 13, reviewed
October 15, 2026. No PR planned.

## Finding

An apparent ARM packaging gap in the installed mobile catalog does not mean
upstream lacks ARM recipes. omarchy-pkgs `aa66710369169d7b7c0eb885dd6f592dd5c5a3bd`
already contains ARM support for these applications, including the three Qt
tools. The port's native installs are deployment and integration evidence, not
ownership of those recipes. Current publishing work upstream includes issue 199,
issue 767 and PR 874.

Investigate publishing or catalog plumbing only when a concrete missing
distribution path is confirmed, and reuse the existing recipes and notices.

Upstream `master` was `ccdf1bde657c5840506ee9bb259bde339b80dfd4`. The
[upstream review record](upstream-review.json) lists the queue checks.

- [native/packages/ghostty/PKGBUILD](../../native/packages/ghostty/PKGBUILD)
- [licenses/omarchy-pkgs-MIT.txt](../../licenses/omarchy-pkgs-MIT.txt)

## Before any submission

- Check current ARM build and repository distribution and mobile catalog
  selection.
- Do not submit copied Ghostty, Cursor, 1Password, Sublime Text, LM Studio,
  OmaCalc, OmaCut or OmaWrite recipes as new ARM support.

## Credits

Omarchy packaging authors and the original application publishers. See
[source pins](../../sources.json) and [credits](../../CREDITS.md).
