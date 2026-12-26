# C043: Ignore placeholder-only `power-profiles-daemon` profiles

Target: [omacom/omarchy](https://github.com/omacom/omarchy) (`quattro`)
Status: Submitted 2026-12-25 as [omacom/omarchy#24739](https://github.com/omacom/omarchy/pull/24739) (`OPEN`, `MERGEABLE`, `omarchybot` posted **Recommend: Merge** at `2026-12-26 04:04 UTC`, before/after Portal Power panel screenshots attached) from `TechLuddite/omarchy` branch `fix/powerprofiles-ignore-placeholder` (head `16d96dd31cf9a6723131a25382ffa4343814569c` after `omarchybot` polish commits `88076dcd7` and `16d96dd31` over `b4bb93949` and `ba37a01c0`, based on `quattro` `b3c771c0d`).

## Problem

On systems without a real ACPI `platform_profile` or CPU frequency scaling driver (such as ARM64 handhelds running mainline Linux, Portal backlog `H12`), `power-profiles-daemon` still exposes `balanced` and `power-saver` backed only by the no-op `placeholder` driver (`PlatformDriver: placeholder`).

Previously:
- `bin/omarchy-powerprofiles-list` returned those placeholder-only profiles.
- `bin/omarchy-powerprofiles-set` failed when automatic restore ran against an empty profile list.
- `shell/plugins/panels/power/Panel.qml` showed a non-functional `POWER PROFILE` picker and re-ran `omarchy-powerprofiles-list` every 5 seconds while open when the list was empty.

## Scope and changes

- `bin/omarchy-powerprofiles-list`: parse each `powerprofilesctl list` block and drop profiles that declare at least one driver (`CpuDriver`, `PlatformDriver`, or `Driver`) where every listed driver is `placeholder`. Profiles pairing a real `CpuDriver` (such as `intel_pstate` or `amd_pstate`) with `PlatformDriver: placeholder` are preserved, as are minimal outputs with no driver lines.
- `bin/omarchy-powerprofiles-set`: exit `0` without calling `powerprofilesctl set` on automatic restore (empty argument) when no real profiles exist. Explicit profile selection still exits `1`.
- `shell/plugins/panels/power/Model.js`: omit the `"profile"` focus row in `moveFocus()` when `profileCount === 0`, and return `{ focusRow: "", profileIndex: 0 }` if no rows are visible.
- `shell/plugins/panels/power/Panel.qml`: add `profilesLoaded` (reset on panel open) so the 5-second refresh timer does not re-spawn `omarchy-powerprofiles-list` when genuinely empty, hide the `POWER PROFILE` separator and section when `root.profiles.length === 0`, and clear focus off `"profile"` when no profiles exist.
- `test/shell.d/powerprofiles-set-test.sh` and `test/shell.d/power-test.sh`: regression tests for placeholder-only filtering, mixed real-CPU and placeholder-platform preservation, empty automatic restore, and keyboard focus navigation with zero profiles.

## Overlap check, 2026-12-25

Checked `omacom/omarchy` open PRs against `quattro` `b3c771c0d`:
- `#23267` adds a `busctl` fast path to `omarchy-powerprofiles-list` and `-set` without filtering `placeholder` drivers.
- `#23807` handles `omarchy-powerprofiles-list` failures without filtering `placeholder` drivers.
- No competing PR filters `placeholder`-only profiles or hides the Power panel picker when none exist.

## Verification, 2026-12-25

Automated tests run at `ba37a01c0`:
- `bash test/shell.d/powerprofiles-set-test.sh`: 20 passed, 0 failed.
- `bash test/shell.d/power-test.sh`: 58 passed, 0 failed.
- `bash test/shell.d/power-present-test.sh`: 3 passed, 0 failed.
- `bash test/shell.d/battery-test.sh`: 43 passed, 0 failed.
- `./test/cli`: passed.
- `bash test/shell.d/qmllint-test.sh`: 165 QML files checked, 0 errors.
- `bash test/shell.d/qml-text-format-test.sh`: passed.

Live hardware verification (2026-12-25):
- Desktop (`CpuDriver: intel_pstate` + `PlatformDriver: placeholder`): patched `bin/omarchy-powerprofiles-list` still outputs `power-saver`, `balanced`, and `performance`.
- Reference Portal (`odin2`, mainline Linux, `PlatformDriver: placeholder` only): patched `bin/omarchy-powerprofiles-list` outputs empty. Temporary shell overlay confirmed the Power panel hides `POWER PROFILE` and its separator cleanly below `BATTERY SAVER` (`Charge to only 80%`) with balanced padding and no clipping. Stock Portal shell was restored with `omarchy-restart-shell` and verified with `omarchy-shell shell ping`.

## Review follow-up, 2026-12-25

- Independent contributor verification (`a-polle` on `#24739`): tested `ba37a01c0` across five Intel machines (`Macmini5,2` and `Macmini6,1` placeholder-only filtered to empty, Huawei MateBook 14 and `Macmini8,1` mixed `intel_pstate` plus `placeholder` kept all three profiles, `MacBookAir5,1` with `power-profiles-daemon` masked returned empty output), plus `powerprofiles-set-test.sh`, `power-test.sh`, and `./test/headless` with no QML warnings or errors.
- Greptile Review (`4/5`, 1 P2 finding): flagged that a failed `powerprofilesctl list` lookup during `omarchy-powerprofiles-monitor` startup returned `0` via `tac` and `mapfile`, preventing retries. Fixed in `b4bb93949` by setting `pipefail` and buffering `powerprofilesctl list` in `bin/omarchy-powerprofiles-list`, checking exit status in `bin/omarchy-powerprofiles-set`, gating `profilesLoaded = true` on `exitCode === 0` in `Panel.qml`, and adding failure-propagation checks in `powerprofiles-set-test.sh`. Re-verified on all 5 Omarchy test suites plus live desktop (`exit=0`, 3 profiles) and live Portal (`exit=0`, empty).
- `omarchybot` review (`2026-12-26 04:04 UTC`): posted **Recommend: Merge** after reproducing on ISO workers with a simulated battery and native placeholder drivers, pushed polish commits `88076dcd7` (clear stale profile buttons after a successful empty lookup, keep them during an outage, focus charge limit on first arrow press) and `16d96dd31` (shared profile test fixture), and confirmed CLI, shell suite, and all 7 CI checks pass.
