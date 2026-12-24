# C017: Keep entered text out of keyboard diagnostics

Target: [SimonSchubert/moarchy-keyboard](https://github.com/SimonSchubert/moarchy-keyboard).
Status: `submitted` on 2026-11-06 as [moarchy-keyboard PR #1](https://github.com/SimonSchubert/moarchy-keyboard/pull/1),
open, not a draft and mergeable at readback. Priority: 1. First reviewed
October 15, 2026.

## Upstream check, 2026-11-12

Confirmed: PR #1 remains open with no submitted reviews. Its head `e782bcd`
and upstream `main` `1a4585d` are unchanged. GitHub reports a clean merge.
Await upstream review. This metadata check did not rerun the earlier tests.

## Problem

At `main` `1a4585d986b350b3fad533abfb1750f6873681fd`, `src/keyrouter.cpp`
passes entered text to `reportLatency()` on both the text-input and
virtual-keyboard paths, and that function emits its detail through `qCInfo`.
The failure branches in `KeyRouter::sendText()`, `sendChord()` and
`InputMethod::commitString()` also include input content. The latency logger
does not consult `isSensitive()`. Upstream's README explains that Qt logs go to
journald on Arch. This is a source-level disclosure path. The review did not
type credentials or collect anyone's input log.

The port's [wrapper](../../native/moarchy-keyboard-safe) disables three entire
logging categories as a mitigation. The upstream fix removes text, character and
keycode payloads at the logging call sites while keeping timing, route and
failure diagnostics. Sensitive-field detection alone is not enough, because a
terminal may not expose a field purpose. Turning info messages into debug
messages is not enough either, since enabling diagnostics would expose the
content again.

## Change

Branch `fix/keep-input-out-of-logs` on the fork `TechLuddite/moarchy-keyboard`,
commit `e782bcd`, against `main` `1a4585d`. Nine files. Export:
[`patches/017-keyboard-log-redaction.patch`](patches/017-keyboard-log-redaction.patch),
SHA256 `28841cb6f1d494bc5ee616048bd6f5661b8f2167c67b94f62e2ce2148af2ee66`.

`reportLatency()` loses its detail argument, and the dropped-text,
dropped-chord, `commitString` drop and dropped-keycode warnings no longer print
the input. The unknown-named-key warning keeps its name, because that name comes
from a layout file, not from typing. A new QtTest, `tests/log_redaction_test.cpp`,
enables every `moarchy.*` category, sends a sentinel through each drop path and
requires every captured line to match a known template. It is built behind
`MOARCHY_BUILD_TESTS` (default off, so packaging is unchanged). `scripts/build.sh`
turns it on and `scripts/check.sh` runs it. The README's offline-checking section
describes it.

## Validation

On x86-64 Arch with Qt 6.12.0, upstream's full `scripts/check.sh` passes: build
with `qmllint`, layouts, the new test, keymap, `ui.toml` and the theme contrast
sweep. Against the original source the test fails all five cases and shows the
leaked sentinel, keycode 35, the chord character and the key name.

Not done: an aarch64 build, a Portal install of the patched binary and the
upstream on-device `tests/` scripts. Before building, Luddite Scout (`949c34b`)
reported no agent files, hidden Unicode or workflows, and CMake plus a Dockerfile
as build-time code. GitHub had no CI registered for the PR at readback.

## PR text

Title: Keep what was typed out of the log

Body:

I suggest the keyboard never log what was typed, at any log level. Today the
latency line and four drop paths print the input itself, so with
`moarchy.router`, `moarchy.input` or `moarchy.keys` enabled a password or a
`sudo` prompt typed into a terminal reaches journald. `isSensitive()` cannot be
the guard because terminals and many fields declare no purpose.

What changes:

- `KeyRouter::reportLatency()` takes only the route. The line keeps the route
  and the milliseconds.
- The dropped-text, dropped-chord, `commitString` drop and dropped-keycode
  warnings keep the failure and drop the text, character or keycode.
- The unknown-named-key warning still names the key, since that name comes from
  a layout file.

How it is tested: `tests/log_redaction_test.cpp` enables every `moarchy.*`
category, sends a sentinel through each drop path with no compositor, and fails
if the sentinel or any line outside the known templates is logged. It builds
behind `MOARCHY_BUILD_TESTS`, off by default so packaging does not change.
`scripts/build.sh` turns it on and `scripts/check.sh` runs it. Against the
current `main` all five cases fail and print the sentinel, keycode 35 for `h`,
the chord character and `Return`.

`scripts/check.sh` passes on x86-64 Arch with Qt 6.12.0. I have not built it
for aarch64 or run the on-device `tests/` scripts. I can run them on an AYN
Odin 2 Portal, where moarchy-keyboard is the on-screen keyboard and currently
runs under a wrapper that turns those three categories off.

## Upstream check, 2026-12-23

Confirmed on `SimonSchubert/moarchy-keyboard` `main` (`1a4585d986b3`): [PR #1](https://github.com/SimonSchubert/moarchy-keyboard/pull/1) remains `OPEN` and `MERGEABLE` with zero comments (repository idle since 2026-09-16). On the Portal, `moarchy-keyboard` was replaced by `io.github.techluddite.luddite-osk` on 2026-12-15, so C017 is no longer active on the reference device even though PR #1 remains valid upstream.

## Open

- Upstream review of PR #1.
- Optional: an aarch64 build and a Portal check of the patched binary.
- Retire the Portal's `moarchy-keyboard-safe` category suppression only after a
  release containing the fix is installed and checked.

## Credits

Simon Schubert and moarchy-keyboard contributors (MIT), Qt and Wayland
input-method/virtual-keyboard contributors. See the
[upstream review record](upstream-review.json).
