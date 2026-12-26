# C023: Install the existing MIT notices in Try and Omazed packages

Target: [omacom/omarchy-pkgs](https://github.com/omacom/omarchy-pkgs).
Status: `issue_open` ([omacom/omarchy-pkgs#5465](https://github.com/omacom/omarchy-pkgs/issues/5465), opened 2026-12-11). Priority: 2. Local verified branches (`fix/tobi-try-mit-license` `e0d7c808` and `fix/omazed-mit-license` `f19fdc7e` off `2724feb1`) are held pending maintainer direction on `#5465`, which reports all 24 verified MIT license gaps across `omacom/omarchy-pkgs`.

## Problem

Two recipes declare MIT but do not install the source license file:

| Package at `ccdf1bde657c5840506ee9bb259bde339b80dfd4` | Smallest change |
|---|---|
| `tobi-try` 1.10.1-3 | Add the release's LICENSE URL/checksum and install it under `/usr/share/licenses/tobi-try/` |
| `omazed` 2.2.0-3 | Install the LICENSE already present in the source archive under `/usr/share/licenses/omazed/` |

## Local evidence

The [local Try recipe](../../native/packages/tobi-try/PKGBUILD) and the
[local Omazed recipe](../../native/packages/omazed/PKGBUILD) already do this.
Their native packages were built and installed in the port, with package and
source pins in [sources.json](../../sources.json) and the license checksum in
the Try recipe. Their deltas were compared with both the original packaging pin
and the current recipes. For Try, tie the license URL to the same `${pkgver}` as
the Ruby files instead of the local recipe's literal version string.

## Proposed change

Separate package-specific patches or commits. Keep dependency changes, runtime
behavior and Omazed's install scriptlet out of scope. The local port removes
that scriptlet for its own deployment, and that removal is not part of a
notice-installation fix. Preserve the existing license text and author
attribution.

## Overlap

The open packaging queue and all-state title/body searches found no matching
notice proposal. Omazed PRs [#194](https://github.com/omacom/omarchy-pkgs/pull/194)
(release ring) and [#537](https://github.com/omacom/omarchy-pkgs/pull/537) (Zed
dependency) are different work. Closed-history review covered the latest 100
updated packaging PRs plus indexed searches.

## Before submission

Prepare pristine recipe changes, choose package revisions, verify source
checksums, build each package and inspect the resulting archive for the notice
bytes and installed path. Local native builds do not replace those
branch-specific artifact checks. This is separate from the
[Neovim metadata](006-nvim-build-pin.md) and the author notice gaps in
[C012](012-theme-license-notices.md).

## Upstream check, 2026-12-25

Confirmed on [omacom/omarchy-pkgs#5465](https://github.com/omacom/omarchy-pkgs/issues/5465): `omarchybot` posted **Status: Confirmed** (`2026-12-25T12:00:54Z`) verifying all 24 recipes (covering 26 edge package names, including `opencl-aurora` in the Mesa split) leave `/usr/share/licenses/<pkgname>` empty or absent, and asked maintainers whether contributors can start with per-package fixes (option 2), suggesting `omarchy-fish` as a starting point and noting matching `pkgrel` bumps for `omarchy`, `omarchy-settings`, and `omarchy-boot-systemd`. Local branches `fix/tobi-try-mit-license` (`e0d7c808`) and `fix/omazed-mit-license` (`f19fdc7e`) stay held pending maintainer response.

## Credits

Tobias Lütke/Try, APS6/Omazed and Omarchy packaging contributors. The existing
MIT notices and pinned authorship stay unchanged.
