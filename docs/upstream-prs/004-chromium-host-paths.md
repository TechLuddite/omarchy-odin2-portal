# C004: Resolve Chromium native-message helper paths from installed executables

Target: [SimonSchubert/omarchy-mobile](https://github.com/SimonSchubert/omarchy-mobile).
Status: **Retired** (2026-12-23, maintainer approved). Priority: 3. Initial
evidence October 13, reviewed October 15, 2026 and refreshed 2026-11-12.
Not submitted. Retired because `omarchy-mobile` is retired on the Portal and
no supported upstream reproducer exists.

## Current disposition, 2026-11-12

Keep the Portal adaptation locally. Current source inspection does not justify
an upstream patch for the reported missing helper path.

Confirmed: Omarchy `quattro` `ac6cb9c71` uses `__HOST_PATH__` in both manifest
templates. `bin/omarchy-install-chromium-copy-url` and its yt-dlp counterpart
render the path from `$OMARCHY_PATH/bin`. The package repository `master`
`4641589d`, in `pkgbuilds/omarchy-dev/PKGBUILD`, installs the helpers into
`/usr/bin` and creates corresponding `/usr/share/omarchy/bin` symlinks. That
package layout provides the path the installers use.

Confirmed: mobile `main` remains `08baab5`. Its `vm/build-disk.sh:201` copies
the commands to `/usr/bin`, and `vm/packages/omitted:151` explicitly says that
the image does not run Chromium setup. The Portal's
`native/install-primary-apps.sh:226` repairs this custom layout locally.
These observations do not establish a defect in supported stock provisioning.

The mobile open queue contains only C001. Focused open issue and PR searches
for `native messaging` in Omarchy and its package repository found related
browser integration work, including core PR 12384 on JSON path encoding. This
check did not review every matching diff or all closed history, and does not
establish whether another report reproduces C004. No runtime tests were run.

Reopen patch preparation only with a failing supported-layout reproduction
and a confirmed provisioning owner. The earlier Portal fixtures remain
evidence for its local repair.

## Problem

The originally inspected native prototype placed helpers under `/usr/bin`,
while its Chromium manifests referred to `/usr/share/omarchy/bin`. Pacman owned
neither inspected file, so the local path repair does not identify an upstream
package defect. Mobile's `vm/build-disk.sh` also relocates commands to `/usr/bin`,
while `vm/packages/omitted` states that Chromium/native-host setup is not run.
The relocation comes from prototype-style image assembly, and mobile
intentionally omits Chromium setup.

## Proposed change

Render the copy-URL and yt-dlp host manifests with the installed helper path
during mobile Chromium setup. Preserve extension IDs, Firefox/Foot defaults and
browser secure-store settings.

## Evidence

The installed Chromium copy-URL and download fixtures passed, with manifests
derived from pinned stock templates. Upstream `main` at
`08baab5c38573d0e65f74c362cdfd2a5a25e8399` matched the inspected pin, and its
issue and PR queues were empty. The [upstream review record](upstream-review.json)
lists the queue checks.

- [native/install-primary-apps.sh](../../native/install-primary-apps.sh)
- [docs/primary-apps.md](../primary-apps.md)
- [native/primary-apps.md](../../native/primary-apps.md)

## Before submission

- Identify the supported provisioning owner and a reproducer. The target owner
  is provisional.
- Replace the local adaptation with a direct source patch.
- Test both repository-style and packaged layouts, and keep failing when a
  helper is missing.

## Credits

Simon Schubert/mobile, Omarchy and Chromium contributors. See
[source pins](../../sources.json) and [credits](../../CREDITS.md).
