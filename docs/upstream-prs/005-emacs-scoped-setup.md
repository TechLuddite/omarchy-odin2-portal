# C005: Avoid a full desktop theme switch during Emacs setup

Target: [scottjones/omarchy-emacs](https://github.com/scottjones/omarchy-emacs).
Status: `submitted_open` ([PR #15](https://github.com/scottjones/omarchy-emacs/pull/15), opened 2026-11-29). Priority: 2. Initial evidence October 13,
reviewed October 15, 2026, source review refreshed 2026-11-12, PR state checked 2026-12-11.
Candidate patch on fork `TechLuddite/omarchy-emacs` branch
`scoped-setup-render`, head `1426023ae0a6ea720b7588ece746724cb6688972`, base
upstream `main` `83227d7`. Export:
[patches/005-emacs-scoped-setup.patch](patches/005-emacs-scoped-setup.patch).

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

## Readiness audit, 2026-11-12

- Confirmed: upstream `main` is still
  `83227d75fb6233a11544af319277ba68f9b4ed49`. `bin/omarchy-emacs-setup` line 84
  still runs `omarchy-theme-set "$theme"` on the current theme. Read against
  Omarchy 4.5.0, that call reapplies the whole theme, cycles the wallpaper and
  can prompt for sudo.
- Confirmed: PR #11 (kstaikov, open, no review) edits the same lines and only
  skips the wallpaper change. PR #9 (yannouuuu, open, no review) does not touch
  setup. Open issues #8, #10, #12, #13 and #14 do not cover this defect.
- Confirmed: the upstream repository has had no commits since 2026-08-26, and
  neither PR has received a maintainer response.
- Confirmed: the candidate patch changes one file, 18 insertions and 2
  deletions. It renders `omarchy-colors.el` in shell with
  `omarchy-theme-color --all`, matching `omarchy--render-colors` in
  `config/omarchy.el`, then calls `omarchy-restart-emacs`. The full theme
  switch remains the fallback when the scoped render is not possible.
- Confirmed, synthetic only: in a mock home with a real `colors.toml` and
  stubbed commands, the changed block rendered the file with no unrendered
  tokens and called only the Emacs restart. With `colors.toml` removed it fell
  back to `omarchy-theme-set`. `bash -n` passes.
- Confirmed on the device on 2026-11-12 (omarchy-emacs 1.10.1-2, emacs-wayland
  31.1-2, maintainer go-ahead in session): the patched setup script ran to
  completion with an Emacs daemon running. `omarchy-theme-set` was not called.
  The regenerated `omarchy-colors.el` was byte-identical to the file Omarchy had
  rendered. `theme.name` and the background link were unchanged. The running
  Emacs picked up the accent color after setup. Only the Emacs color file, the
  two Emacs hooks and the color template changed under the Omarchy state and
  config directories. The device was restored from the test backup afterwards.
- Not tested: a theme whose own files ship `omarchy-colors.el`, and Omarchy 3.
- Likely review objections: a third renderer beside Omarchy's and the Elisp
  one, the overlap with PR #11, and the opt-out requested in issue #13.

Planned route, each step subject to the maintainer's approval of that
submission: test the full setup on the Portal, comment on PR #11 to propose the
scoped render with credit to kstaikov, then open one PR.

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

## Upstream contact, 2026-11-12

The maintainer posted a [comment on PR #11](https://github.com/scottjones/omarchy-emacs/pull/11#issuecomment-6836125032) proposing the scoped render as
a superset of that PR, with a link to the fork branch. It asks whether the
change should go into PR #11 or into a separate PR that credits it.

## Submission and check, 2026-12-11

[PR #15](https://github.com/scottjones/omarchy-emacs/pull/15) ("Render only the
Emacs colors during setup") was opened on 2026-11-29 against `scottjones/omarchy-emacs`
`main` (`83227d75fb6233a11544af319277ba68f9b4ed49`). Checked on 2026-12-11: both
PR #15 and PR #11 remain open with zero new comments, and the upstream repository
has been idle since August 2026.
