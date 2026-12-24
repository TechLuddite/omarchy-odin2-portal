# C007: Keep desktop file/render dialogs within handheld display bounds

Target: [SimonSchubert/omarchy-mobile](https://github.com/SimonSchubert/omarchy-mobile).
Status: **Retired** (2026-12-23, maintainer approved; `omarchy-mobile` retired on the Portal). Priority: 3. Initial evidence October 13,
reviewed October 15, 2026. Not submitted.

## Problem

LibreOffice and Kdenlive dialogs can place filename and action controls outside
the Portal's 1280×720 logical display.

## Proposed change

Use scoped dialog matching with dimensions derived from the usable display size,
or fix toolkit geometry upstream if a minimal reproducer confirms the cause.

## Evidence

The scoped local rules passed the recorded office/save and Kdenlive render
fixtures. Their fixed landscape dimensions and title matching are local policy
and should not be copied globally. Upstream `main` at
`08baab5c38573d0e65f74c362cdfd2a5a25e8399` matched the inspected pin, with no
open issue or PR listed. The [upstream review record](upstream-review.json)
lists the queue checks.

- [native/primary-apps-window-rules.lua](../../native/primary-apps-window-rules.lua)
- [docs/primary-apps.md](../primary-apps.md)

## Before submission

- Replace the fixed 1100×580 geometry with a generic mobile policy.
- Test multiple scales, orientations, translations and dialog titles.
- Determine whether the owner is the mobile shell or the individual toolkit or
  application.

## Credits

Simon Schubert/mobile, Omarchy/Hyprland, LibreOffice and Kdenlive contributors.
See [source pins](../../sources.json) and [credits](../../CREDITS.md).
