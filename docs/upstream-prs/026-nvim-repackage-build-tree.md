# C026: Neovim package-only source isolation

Target: [omacom/omarchy-pkgs](https://github.com/omacom/omarchy-pkgs).
Status: `submitted_open` as [PR #2116](https://github.com/omacom/omarchy-pkgs/pull/2116) (opened 2026-11-04; moved out of draft with Greptile 5/5 on 2026-12-05; rebased to `51f9a405` onto `master` `2724feb1` on 2026-12-11 after `#4886` deleted `test.sh` and `#4904` bumped `pkgrel=8`, now `MERGEABLE` at `pkgrel=9`). This is the
package-only part of [C006](006-nvim-build-pin.md).

## Problem and source

`omacom/omarchy-pkgs` master `0302751673d43c7adda3b09917118dd2319bb7ed` reads
`$XDG_CONFIG_HOME/nvim` and `$XDG_DATA_HOME/nvim` in `package()`. Its `build()`
exports those variables, but `makepkg --repackage` skips `build()`. A fresh
package-only shell can copy its caller's Neovim files or fail when the XDG
variables are unset.

The Portal's `native/packages/omarchy-nvim/PKGBUILD` and C006 already use
explicit paths under `$srcdir/build-home`. This contribution ports only the
package-only source selection to current upstream. Build-time HOME preservation,
source pinning, license metadata and plugin bootstrap are separate work.

## Branch and export

| Field | Value |
| --- | --- |
| Fork | `TechLuddite/omarchy-pkgs` |
| Branch | `fix/nvim-repackage-build-tree` |
| Base | `0302751673d43c7adda3b09917118dd2319bb7ed` |
| Commit | `2f82c5c8843aac0a5fc61ee574b9167118939fba` |
| Tree | `426c0f84cf941abfb71836c36bbf2a9c5f4a0932` |

The [export](patches/026-nvim-repackage-build-tree.patch) reconstructs the exact
tested tree when applied to the recorded base. Its SHA-256 is
`8e2ef2640ccb6d47d3e4a9ceef39dd4749fd82e8c8b6831959f9d402d336a352`.

The recipe derives its package sources from `$srcdir/build-home`, and `pkgrel`
increases from 5 to 6. `tests/neovim-repackage.sh` checks the real `package()`
function with synthetic staged files and caller or unset XDG variables. One line
adds it to the existing Arch self-test job. These are the only three changed
files: 42 insertions and three deletions.

## Verification

| Case | Unchanged upstream | Fixed contribution |
| --- | --- | --- |
| Caller XDG paths, real `makepkg --repackage` | Exit 0, packages caller fixture config and data | Exit 0, packages build fixture config and data |
| Unset XDG paths, real `makepkg --repackage` | Exit 4, `cp: cannot stat '/nvim'` | Exit 0, packages build fixture config and data |
| Focused regression | Exit 1 on wrong packaged config | Both cases pass |

Real makepkg runs used `--repackage --nodeps --nosign --noarchive` and synthetic
saved build outputs. They did not download plugins or install packages. The
regression exercises actual filesystem copies and the recipe's real `package()`
function. Bash syntax and whitespace checks pass. The patch export was applied
to a detached upstream checkout and its complete Git tree matched the tested
commit.

The branch was first reviewed at commit `1795114e`. Upstream then advanced by
six commits that changed four unrelated package and inventory files. The branch
was rebased to `2f82c5c8` on `03027516`, and all three changed files kept
identical Git modes and blob IDs. Both regression cases pass after the rebase.
Two separate shell reviews of the branch found no source defect.

Luddite Scout 0.4.0 (`949c34b1d7afc485166708702b16f3da3d0aab05`) scanned the
package repository at `96cd7d58` before any of its code ran. Its findings
concerned existing workflows, vendor text and unrelated build files. The chosen
recipe and package-only execution were reviewed directly.

## Upstream check, 2026-11-12

Confirmed: draft PR 2116 remains open at `2f82c5c8`, with no submitted reviews.
Upstream `master` is `4641589d`. The recipe is unchanged from the PR base, while
`.github/workflows/test.yml` has changed. `git merge-tree --write-tree` reports
a clean merge with tree `b38b3280d0e6864c5de91e2e2cb5cabb9d33baf6`.
This checks merge compatibility only. The contribution branch and its export
were preserved, and no tests were rerun.

The Tests and Build changed packages runs still report `action_required`.
The successful Auto-merge approved package PRs run does not establish a passing
test or build. Await upstream workflow approval and review. The remaining
unsubmitted package cards still need separate source and overlap checks.

## Upstream check, 2026-12-08

Confirmed against `omacom/omarchy-pkgs` `master` (`b0ee83d7bce6`): PR 2116 moved
out of draft (`draft: false`, head `ec35d5ae9f`) and scored `5/5` in Greptile on
`2026-12-05`. Upstream `package()` in `pkgbuilds/omarchy-nvim/PKGBUILD` still
reads `$XDG_CONFIG_HOME/nvim` and `$XDG_DATA_HOME/nvim`, so the defect remains
live. However, upstream commits `3e46068bb7` (`#4882`, `2026-12-05`, adding
`pkgbuilds/omarchy-nvim/test.sh` and `arch=('x86_64' 'aarch64')`) and
`ce86c3a4d0` (`#4904`, `2026-12-06`, `pkgrel=8`) touched both files modified by
PR 2116, leaving the PR at `mergeable=False` (`dirty`). Refresh and rebase onto
current `master` before requesting merge.

## Upstream overlap and limits

PR searches for `nvim XDG` and `nvim repackage` returned no matches. Open PR
1146 changes plugin bootstrap, open PR 1618 changes command metadata and open PR
2102 preserves formatter executable modes. None of them fixes package-only
source selection. PRs 1618 and 2102 also propose `pkgrel=6`, so the release
number needs a refresh if either merges first. The review did not enumerate
every upstream issue or PR diff.

Full LazyVim download and build and upstream CI remain untested. GitHub reports
`action_required` for both the Tests run `41807839114` and the Build changed
packages run `41807839097`, with no jobs executed. This is most likely the
upstream workflow approval gate rather than a test failure. Upstream review is
pending.
