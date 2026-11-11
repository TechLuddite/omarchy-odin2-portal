# Repository freshness and contribution workflow

This page describes how contribution branches stay current with their owning
upstream, with the checks of 2026-11-04 and 2026-11-08 as examples.

Fetch the owning upstream at the start of contribution work and again before
opening or updating a PR. Fetch after an upstream merge that affects the work.
The PR branch's base determines freshness. A fork's default-branch counter does
not establish whether a particular contribution uses current source.

- B1: Keep upstream mirror branches free of independent changes. Sync an
  existing fork mirror by fast-forward. If the branch contains independent
  commits, inspect them before choosing a merge or rebase. Preserve contribution
  branches and archived source pins.
- B2: Start each contribution directly from the fetched owning upstream. Refresh
  an unpublished topic branch when upstream advances. Retain the reviewed
  revision, compare the changed files, and repeat the checks affected by the new
  base. Coordinate history changes to an already published PR branch.
- B3: Assemble `portal-integration` from a named upstream base and selected
  contribution revisions. Record those pins here. Source synchronization and
  integration assembly remain separate from device adoption.

For a package contribution, in a checkout of the fork on its topic branch:

```sh
git switch fix/nvim-repackage-build-tree
git fetch upstream master
git merge-base --is-ancestor upstream/master HEAD
git diff --stat upstream/master...HEAD
```

The ancestry check returns zero when the current upstream head is an ancestor
of the topic branch. If upstream advanced, inspect the intervening commits and
refresh the unpublished branch before submission. Update its export, base pin,
PR text and validation record together. A new base that leaves reviewed file
modes and blobs unchanged preserves the source review, while its history and
integration still require verification.

## Check of 2026-11-04

The core fork's `quattro` branch was zero commits ahead and 1,156 behind. It was
synced with `gh repo sync` without force. The public fork and local core mirror
now select upstream `9b525a93513978a535289210621765d87bfe94a7`.

The Neovim contribution started directly on upstream `96cd7d58`. Upstream then
advanced by six commits to `03027516`, touching four unrelated package/inventory
files. The unpublished contribution was rebased from `1795114e` to `2f82c5c8`.
Its three reviewed files retain identical modes and blobs, both focused cases
pass, and its export reconstructs the refreshed tree. The original source review
is retained at local branch `review/nvim-repackage-1795114e`.

Controller PR branches and Fleet work were outside this synchronization. The
package contribution was later opened as draft PR 2116.

## Refresh of 2026-11-08

Fork mirrors were fast-forwarded with `gh repo sync` without force and read
back as 0 ahead and 0 behind: `omarchy` `quattro`, `omarchy-pkgs` `master`,
`distribution` `next` and `linux` `master`. The controller fork `main` is one
commit ahead (`ba34545`) and 42 behind, so it was left for review.

- W1 `portal-integration` fast-forwarded from `9b525a93` to upstream
  `quattro` `cbd0029fd`. This is the revision in the Portal's pending
  `omarchy-dev` and `omarchy-settings-dev` `4.0.0.r7634.gcbd0029-1` packages.
- W2 `portal-integration` is upstream `master` `4ec454cb` merged with the
  Neovim contribution `2f82c5c8` (merge `4e3aef82`).
- Draft PR 2116 keeps `2f82c5c8` on its old base. Upstream changed none of its
  three files. Applied to `4ec454cb`, the three blobs are identical and both
  `tests/neovim-repackage.sh` cases pass, so the published branch was not
  rewritten.
