# C001: Distinguish Bluetooth trust, pairing and saved bonds

Target: [SimonSchubert/omarchy-mobile](https://github.com/SimonSchubert/omarchy-mobile).
Status: `submitted` as [PR #1](https://github.com/SimonSchubert/omarchy-mobile/pull/1),
commit `93a14a9e4858c6f09a1e5a4fcd442914549bf7bd` on
`TechLuddite/omarchy-mobile:fix/bluetooth-pairing-state`. Priority: 2.
Reviewed October 15, 2026.

## Upstream check, 2026-11-12

Confirmed: PR #1 remains open with no submitted reviews. Its head `93a14a9`
and upstream `main` `08baab5` are unchanged. GitHub reports a clean merge.
Await upstream review. This metadata check did not rerun the earlier tests or
physical checks.

## Upstream check, 2026-12-08

Confirmed: [PR #1](https://github.com/SimonSchubert/omarchy-mobile/pull/1) was
closed without merge on `2026-11-29T08:42:25Z` with zero comments or reviews.
Keep the Portal Bluetooth adaptation locally unless a fresh upstream thread
reopens the panel state work.

## Problem and scope

The panel labels a trusted-only record `Paired`, offers only Connect for that
record, and clears a Pair action as soon as a connection appears. The connection
can precede authentication, while a helper can leave trust set after failure.
Neither state proves pairing or a stored bond.

An earlier local draft required a saved bond for every connection and directed
temporary pairings to Forget. That policy does not fit a generic panel: BlueZ
distinguishes paired, bonded and trusted, and a connection or pairing without
persistent bonding can be legitimate. The submitted change replaces that draft.

## Change

| State/action | Result |
|---|---|
| Trusted, disconnected, not paired/bonded | Shows `Trusted`, retains Connect and also offers explicit Pair |
| Paired without a saved bond | Shows `Paired (not saved)`, retains Connect |
| Connected without a saved bond | Shows `Connected (not saved)`, retains Disconnect without an error or forced re-pair |
| Saved pairing/connection | Shows `Paired` / `Connected` |
| Pair attempt has only established a connection | Stays pending until paired or bonded and no longer pairing |
| Successful paired connection without a bond | Completes normally, and the lack of saved information remains visible |
| An open drawer's row becomes stale | Pair rechecks live primitives and refuses a vanished, connected, paired, bonded, pairing or blocked device |
| Three actions do not fit | Flow wraps them and the expanded row grows. Touch height remains 44 style pixels |

Remembered sorting and Forget still use the existing known-state union.
Pairing, Connect and Forget retain the upstream helper name. Native Disconnect
is unchanged. The existing 25-second timeout is retained. The patch does not
start an agent, install Blueman, modify helper error behavior, remove device
records, change BlueZ policy or include a custom pairing wizard.

Files: `BluetoothScreen.qml`, `scripts/test-bluetooth-state.mjs`,
`docs/spec/shade.md` and the existing README's acceptance section, based on
upstream `main` at `08baab5c38573d0e65f74c362cdfd2a5a25e8399`. The
[patch export](patches/001-bluetooth-bond-state.patch) is generated from that
branch. The upstream issue and PR queues were empty before submission. The
[upstream review record](upstream-review.json) lists the queue checks.

## Validation

- A pristine-source reproducer confirms that a trusted connected row with no
  paired/bonded state incorrectly clears the upstream Pair action.
- **49 regressions pass** against the panel's extracted JS, including
  primitive state preservation, labels, existing sorting, explicit Pair/Connect,
  valid unbonded devices, frozen-row rechecks, busy/block guards, early connection,
  correct-device completion, Disconnect and Forget. No Bluetooth or helper process
  is accessed. From the repository root:

  ```bash
  node --test scripts/test-bluetooth-state.mjs
  ```

- Host Qt 6.11.2 `qmlformat` parses the complete modified QML file.
- An offscreen QtTest fixture extracts the production action Flow and
  expanded-row height. Nine scenario/data rows pass plus two lifecycle hooks
  (11 total): 320, 360 and 720-pixel screen widths at normal and 1.25×
  spacing/font tokens, synthetic button clicks, blocked actions and a connected
  unbonded row. Labels, touch height, bounds and placement below the heading
  pass. This uses fixture style tokens, not full-shell or device rendering.
- The draft applies to an upstream snapshot and its included suite passes.
  Whitespace checks pass.

## Portal results

An adapted panel is installed on the Portal and the full panel renders. Both
the generic and installed sources pass the 49 regressions natively, and Qt
6.12.0 parses them. The Portal keeps its existing helper, agent and longer Pair
timeout. Because that helper enforces a saved-bond policy, the generic
unbonded-helper path is not accepted on the device.

Confirmed on the device: fast mouse reconnect. A keyboard reported Connected
after passcode entry but initially had no working input. A keyboard restart and
a later allow/accept prompt restored input, after which bonds, connections and
kernel HID interfaces were confirmed for both devices. Clean keyboard setup and
reconnect remain unresolved. [Bluetooth notes](../bluetooth.md) record the
authorization failure, timeout and Blueman agent exception observations. They
do not establish a panel regression. Helper failure propagation and visible
default-agent startup are separate follow-up changes for their owning projects.

## Remaining review and acceptance

Review the generic panel on the supported BlueZ/Quickshell versions and verify
real HID, unpaired-connect and paired-but-unbonded workflows. Broader
supported-version, agent/helper and physical input acceptance remain separate.
The early-start Blueman unit failure remains open.

## PR description

**Title:** Distinguish Bluetooth trust, pairing and saved bonds

A trusted-only device currently appears Paired, and a Pair action finishes as
soon as its initial connection appears. Keep the three BlueZ states distinct,
wait for actual pairing, and offer explicit Pair alongside Connect for trusted
unpaired records. Keep legitimate unbonded connections working, recheck live
state before pairing a frozen row, and wrap actions on narrow screens.

Validation: 49 hardware-free actual-panel regressions, host QML parsing and an
offscreen action-layout/click fixture. Real-device/full-panel/helper acceptance
remains open. Helper and authentication-agent behavior are outside this patch.

## Credits

The upstream `LICENSE` is unchanged (SHA256
`ffe22c5e8cff686ba5b2db50c42ea1d98e93a28a205be0c369e22ad217a07da7`). It retains
Simon Schubert's MIT notice and the existing Omarchy/David Heinemeier Hansson
notice. The new logic and regression harness are original project work, and no
third-party implementation is copied. The PR credits those authors plus the
BlueZ and Quickshell documentation, Qt and the Blueman validation agent.

Primary semantics: [BlueZ Device1 documentation](https://github.com/bluez/bluez/blob/master/doc/org.bluez.Device.rst)
and [Quickshell BluetoothDevice properties](https://quickshell.org/docs/v0.2.0/types/Quickshell.Bluetooth/BluetoothDevice/).
See the [source ledger](../../sources.json) and [credits](../../CREDITS.md).
