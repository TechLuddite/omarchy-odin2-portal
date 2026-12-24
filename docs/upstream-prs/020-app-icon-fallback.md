# C020: Keep application icons visible when themed fallback lookup is empty

Target: [Omarchy AppLibrary](https://github.com/omacom/omarchy/blob/8a787b6a8bec830b04543bf14c760ee0a10591f6/shell/services/AppLibrary.qml).
Status: `needs_generalization`. Priority: 2. Reviewed October 15, 2026. No draft
and not submitted.

## Problem

Native probes on the Portal found empty icon results for four launcher icons and
for `application-x-executable`. AppLibrary belongs to core Omarchy, and mobile
consumes its `iconSource()`, so this is not primarily a mobile-drawer problem.

At core revision `8a787b6a8bec830b04543bf14c760ee0a10591f6`, `iconSource()`
returns the themed executable fallback without checking that it exists. Its live
index intentionally scans apps and devices to avoid action-icon collisions, and
MIME/category assets are outside that index. The mobile splash already documents
this empty fallback and draws an outline of its own.

The local repair replaces the four icons with existing asset paths and keeps
commands and custom icon choices. It does not implement a shared fallback.

## Proposed change

Add a narrow, theme-independent final placeholder at the consumer/shared library
boundary, or deliberate fallback resolution for MIME/category names after
app/device lookup. Choose that contract before preparing a patch. Preserve
explicit paths, installed app icons, live refresh and the `zoom` action-icon
guard. Breeze-specific absolute paths are not a universal solution.

## Overlap

- [#10480](https://github.com/omacom/omarchy/pull/10480), closed without merge,
  changes active-theme/inheritance precedence and keeps the apps/devices limit.
- [#14879](https://github.com/omacom/omarchy/pull/14879), open, validates
  configured Yaru theme names. It does not supply this final AppLibrary
  fallback.
- [#6507](https://github.com/omacom/omarchy/pull/6507) and
  [#9985](https://github.com/omacom/omarchy/pull/9985), open, concern
  notification image resolution. Coordinate shared behavior without bundling
  those fixes.

## Before submission

Test no or missing theme, absent fallback, MIME/category names, explicit files,
app/action name collisions and live installs on stock Omarchy. Recheck upstream
scope first.

## Upstream check, 2026-12-23 (resolved upstream)

Confirmed on `omacom/omarchy` `quattro` (`d5d5415288a3`) and on the live Portal running `omarchy-dev 4.6.0.r9575.ga94a472-1`:

- [omacom/omarchy PR #20751](https://github.com/omacom/omarchy/pull/20751) (merged `2026-11-29`) directly resolved the `AppLibrary.qml` fallback gap:
  - `shell/services/AppLibrary.qml` (line 234) now indexes `*/mimetypes/application-x-executable.png` alongside app and device icons.
  - Omarchy ships themed `/usr/share/omarchy/icons/arcade/application-x-executable.svg.tpl` and `/usr/share/omarchy/icons/papercraft/application-x-executable.svg.tpl` fallback icons.
  - `AppLibrary.iconSource()` (line 110) resolves `indexedUrl("application-x-executable") || Quickshell.iconPath("application-x-executable", true)` when candidate icon lookups are empty.
- No further upstream PR is needed for C020.

## Credits

Omarchy, Simon Schubert/mobile, Quickshell/Qt and KDE Breeze contributors. No
icon artwork is copied.
