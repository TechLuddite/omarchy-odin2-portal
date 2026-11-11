# C005: Avoid a full desktop theme switch during Emacs setup

Target: [scottjones/omarchy-emacs](https://github.com/scottjones/omarchy-emacs).
Status: `coordinate_existing_pr`. Priority: 2. Initial evidence October 13,
reviewed October 15, 2026. Not submitted.

## Problem

The inspected v1.10.1 setup calls `omarchy-theme-set` for the current theme
only to generate the new Emacs asset. That runs unrelated desktop hooks and can
prompt for policy actions.

## Proposed change

Render the Emacs asset alone during setup, preferably by reusing upstream's
existing `omarchy--render-colors` logic. Keep the normal theme and font hooks
for later user changes. The port's Python renderer should not be proposed as a
new subsystem, because upstream already has a scoped renderer.

## Evidence and overlap

A native themed GUI and file-save fixture passed without a full theme switch.

- [PR #11](https://github.com/scottjones/omarchy-emacs/pull/11), open at review,
  addresses wallpaper changes by refreshing the current theme. Its diff
  preserves the wallpaper but still performs a global refresh. Scoped rendering
  is complementary to it, so coordinate a follow-up or review instead of opening
  a duplicate wallpaper PR.
- [PR #9](https://github.com/scottjones/omarchy-emacs/pull/9) covers nonstandard
  configuration locations. Account for that work.

Upstream `main` was `83227d75fb6233a11544af319277ba68f9b4ed49`. The
[upstream review record](upstream-review.json) lists the queue checks. Local
package recipe: [native/packages/omarchy-emacs/PKGBUILD](../../native/packages/omarchy-emacs/PKGBUILD).

## Before submission

- Review the PR #11 and #9 diffs and agree the smallest complementary scope.
- Build a minimal patch to upstream setup and run its theme-reload tests.
- Exercise fresh and custom configs and legacy hook layouts.
- Keep global password policy separate. A Portal theme-password prompt was
  traced to a local rootfs permission omission, not an Emacs defect.

## Credits

Scott Jones/omarchy-emacs (MIT) and Omarchy contributors. kstaikov and
yannouuuu wrote the related upstream proposals, and their changes were not
copied. See [source pins](../../sources.json) and [credits](../../CREDITS.md).
