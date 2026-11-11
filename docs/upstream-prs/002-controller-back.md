# C002: Keep dedicated Back input distinct from Select

Target: [perminder-klair/omarchy-controller-control](https://github.com/perminder-klair/omarchy-controller-control).
Status: `merged` as [PR #2](https://github.com/perminder-klair/omarchy-controller-control/pull/2),
upstream commit `53a496a9a32a065476a48d2b8ee19a6c945171b1` (October 18, 2026).
Priority: 1. Submitted October 15, 2026.

## Problem

The Portal exposes a dedicated Back/media event. Upstream decodes raw `BTN_BACK`
as `BACK`, but binding parsing normalizes `BACK` to `SELECT`, so the raw event
cannot activate a saved binding. It needs an independent name.

## Change

Commit `02c3485a5b86af073879e95ef8e4646899023e5d` on branch
`fix/dedicated-back-button` of the fork
[TechLuddite/omarchy-gamepad-mapping](https://github.com/TechLuddite/omarchy-gamepad-mapping),
based on upstream `master` at `d5ac4cb41926fc93d2516a4f54bc5ec300d7838e`. Five
files:

- `engine/buttons.py`: add canonical `BACK_BUTTON` for Linux `BTN_BACK` (278).
  `BTN_SELECT` (314) still emits `SELECT`, and legacy config `BACK` still parses
  as `SELECT`.
- `tests/test_back_button.py`: six identity, chord/action, alias and config
  save/reload checks.
- `tests/virtual_pad.py`: optionally expose dedicated Back on the existing
  synthetic controller. Ordinary upstream fixtures keep their capabilities.
- `tests/test_e2e.py`: four real-daemon/uinput checks for independent actions,
  legacy Select binding, Back chord/release reporting and a second evdev reader.
- `README.md`: explain both tokens, selection scope, test permissions and input
  isolation.

Only the token table changes runtime behavior. Binding JSON, defaults, plugin
identity, scanning and nonexclusive input policy are unchanged. This does not
select a media-only input node, which is candidate
[C019](019-controller-auxiliary-inputs.md). The
[patch export](patches/002-controller-back-button.patch) holds the change.

## Validation

On an x86-64 Linux host:

- Pristine upstream: 44 tests pass.
- Branch: 54 tests pass (44 upstream, six focused, four daemon integration),
  using the real kernel uinput/evdev path and dry-run actions.
- Negative control: the six focused tests on pristine upstream produce exactly
  two failures, raw Back identity and independent activation. The four
  compatibility checks already pass upstream.
- `git diff --check` passes. The original Parminder Klair MIT `LICENSE` is
  byte-for-byte unchanged.

The first unprivileged full run failed four Back fixtures at device discovery:
udev classifies the extended fixture as a mouse, and the test account had
joystick access but no read access to that event node. The full passing run used
`sudo -n /usr/bin/python3 -m unittest discover -s tests -v`. No input-group, ACL
or udev rule was changed. Single Back fixtures hold for 100 ms to exceed the
existing 60 ms chord window when a longer chord is bound.

### Test input isolation

The uinput fixtures emit real controller input that desktop applications on the
same host receive. The daemon's `--dry-run` flag suppresses only its own output
actions. It does not isolate the synthetic controller from other applications.
Static reconstruction from the test code and three full-run logs gives 90
button/direction presses: A 27, B 3, X 6, Y 9, L 9, R 9, SELECT 5, START 4,
BACK_BUTTON 3 and UP 15 (nine hat, six left-stick movements). Every press has a
release. Run the integration tests only where their input devices cannot reach
desktop applications. A temporary config, dry-run daemon, different device name
or root runner does not provide that isolation. The PR README documents this.

Physical conventional-gamepad and fresh ARM checks were not performed, as the
PR states.

### Submitted PR text

**Title:** Keep dedicated BTN_BACK input distinct from Select

A controller reporting Linux `BTN_BACK` currently produces `BACK`, while the same token in a binding is normalized to `SELECT`. This prevents a dedicated Back press from matching its saved binding.

Add `BACK_BUTTON` for the raw input and retain the legacy `BACK` → `SELECT` configuration alias. Binding format, defaults and device selection stay unchanged; this does not add media-only device selection.

Coverage includes config save/reload, independent actions, chord/release reporting and simultaneous nonexclusive evdev readers. The README documents the new token and the event-node permissions needed by the integration fixtures.

Validation:
- Pristine upstream: 44 tests passed.
- Prepared branch: 54 tests passed on x86-64 Linux using real uinput and dry-run daemon actions. The full passing run used root because this host denied read access to the mouse-classified Back fixture.
- Negative control: the new raw-identity and independent-activation regressions fail on pristine upstream.
- After the documentation-only input-isolation clarification: 19 existing chord tests and six focused Back/config tests pass without creating input devices; all four project draft patches validate.

The uinput fixtures emit desktop-visible controller input. The daemon’s dry-run flag suppresses mapped actions only; integration tests require an environment isolated from desktop applications. No live input tests were rerun after this limitation was identified. Physical conventional-gamepad and fresh ARM acceptance remain untested.

Built on Parminder Klair’s Controller Control engine and test harness, with the original MIT notice preserved. The dedicated-input fix originates in TechLuddite’s Portal adaptation; no additional third-party implementation is copied into this change.

## Credits

Parminder Klair/Controller Control (MIT) and Omarchy contributors. See
[source pins](../../sources.json), [credits](../../CREDITS.md),
[repositories](../repositories.md) and [hardware](../hardware.md).
