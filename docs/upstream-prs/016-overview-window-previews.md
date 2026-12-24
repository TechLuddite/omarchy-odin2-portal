# C016: Offer bounded per-window previews in the overview

Target: [SimonSchubert/omarchy-mobile](https://github.com/SimonSchubert/omarchy-mobile).
Status: **Retired** (2026-12-23, maintainer approved; `omarchy-mobile` retired on the Portal). Priority: 2. Reviewed October 15, 2026. No
generic draft and not submitted.

## Problem

The mobile carousel intentionally renders icon/name cards and captures only a
whole-output still at the opening gesture. Settled per-window previews are an
optional feature request, not a fix for a failed existing per-card capture.

## Local change

The local extension adds an in-memory snapshot for nearby cards, bounded startup
retries, aspect-preserving display, a title footer and icon/name fallback.
Closing a card or leaving the viewport releases its capture.

## Evidence

Two distinct native fixtures, eight reopen cycles and synthetic horizontal, tap
and upward-close gestures pass on the Portal. Physical touchscreen and
many-window or long-session resource acceptance remain open. The source pin is
`08baab5c38573d0e65f74c362cdfd2a5a25e8399`. The October 15 review found that same
default branch, no open or closed PRs and no open issues. See the
[upstream review record](upstream-review.json).

## Before submission

- Review current upstream branches, issues and PRs.
- Choose a configurable thumbnail policy and keep the Sway and
  unsupported-compositor fallback.
- Measure full-size capture buffer cost, startup failures, minimized and
  protected windows, rotation and non-Portal layouts.

The Portal fixtures do not establish an upstream defect or a merge-ready patch.

## Credits

Simon Schubert/mobile (MIT), Quickshell/Qt and Hyprland contributors. The
original MIT notice is retained in this project.
