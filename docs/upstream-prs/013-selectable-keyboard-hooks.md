# C013: Allow the mobile shell to dismiss a selected alternative keyboard

Target: [SimonSchubert/omarchy-mobile](https://github.com/SimonSchubert/omarchy-mobile).
Status: **Retired** (2026-12-23, maintainer approved; `omarchy-mobile` retired on the Portal). Priority: 3. Source reviewed: `main`
at `08baab5c38573d0e65f74c362cdfd2a5a25e8399`, October 13, 2026. Not submitted.

The Portal returned to the stock on-screen keyboard after a crash in the
project's split keyboard, and work moved to improving the existing stock
keyboard. Alternative-provider hooks are therefore not active patch work. This
card keeps the analysis for later review.

## Problem and smallest useful scope

The mobile shell's `hideKeyboard()` talks directly to the stock `sm.puri.OSK0`
service. An independently implemented keyboard surface can stay visible after
the normal mobile retreat gesture. This is an extension candidate, not a claim
that the stock keyboard is broken.

Offer an optional, user-owned hide/toggle hook or a small keyboard-provider
interface, keeping the existing stock D-Bus behavior by default. Invoke the
selected hide hook from the same retreat path. Avoid Portal command names,
shipping a whole new keyboard, changing packaged defaults or adding a mandatory
dependency. Coordinate text-focus and visibility ownership separately. Auto-show
should not silently replace the working stock fallback when the alternative
input broker is unavailable.

## Local evidence

[native/install-odin-controls.py](../../native/install-odin-controls.py) adds a
marked, single project-owned exec line to the existing user `Shell.qml`
function. It keeps the original stock hide call and all gesture and state
logic. The user-owned Super+I binding and touch helper shared an alternative
toggle with the stock helper as fallback. Native QML syntax and configuration
checks, installer repeats and forced-failure rollback passed. The split
keyboard's D-Bus show/hide lifecycle and scoped pad release had native synthetic
checks. The local selection now returns to stock and survives installer repeats.

This local solution is device-specific. Physical retreat, rapid reopen, touch
reach and true focus-loss retraction are listed in the
[controls checklist](../controls-acceptance.md). The prototype's user-owned QML
can differ from a pristine upstream checkout. No generic draft exists.

## Overlap and remaining gates

A GitHub API check found the same `main` pin, zero open PRs and zero open issues.
The first 100 entries per endpoint were inspected. Closed history and full diffs
were not reviewed. See the [upstream review record](upstream-review.json).

1. Agree on an upstream provider/hook interface and how stock visibility is
   observed without losing focus-loss events.
2. Remove the hard-coded local command and preserve stock behavior and user
   config.
3. Exercise provider absence and crash, fallback, hide/reopen and normal text
   fields.
4. Obtain physical gesture and touch acceptance. Source and fixture success are
   separate.

## Credits

Simon Schubert and the omarchy-mobile/moarchy-keyboard contributors provide the
mobile gesture and stock keyboard architecture. GTK/PyGObject, Sophie Winter and
the GTK4 Layer Shell contributors, evdev/uinput and Hyprland provided the local
alternative's foundations. Better Handheld Keyboard and gamepad-osk are credited
research references, and their implementations were not copied.
