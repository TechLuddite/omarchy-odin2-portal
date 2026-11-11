# C022: Expose the Portal's verified rear paddles in its board device tree

Target: [ROCKNIX/distribution](https://github.com/ROCKNIX/distribution).
Status: `needs_acceptance`. Priority: 2. Reviewed October 15, 2026. No draft and
not submitted. The mainline kernel driver in
[C031](031-kernel-ayn-odin2-gamepad.md) reports the same paddles as grips.

## Finding

Physical left and right presses on the AYN Odin 2 Portal correlate with GPIO57
and GPIO58, active low, on `f100000.pinctrl`. The project's userspace
[`odin-rear-paddles.c`](../../native/odin-rear-paddles.c) bridge exposes a
dedicated input device without changing the kernel. Its combined cycle and
layout interaction is confirmed on the device. Board DTS and kernel behavior are
untested.

Upstream merged [#3050](https://github.com/ROCKNIX/distribution/pull/3050) on
July 30 for the original Odin 2, using GPIO57/58, `gpio-keys-paddles`,
`BTN_Z`/`BTN_C` and InputPlumber integration. At `next`
`68bff3f07a3bdc1f04c7bec327986fcc841ea712`, that node is in
`qcs8550-ayn-odin2.dts`. The Portal has its own `qcs8550-ayn-odin2portal.dts`,
which includes `qcs8550-ayn-common.dtsi` rather than the original model's DTS,
and neither file declares the paddle node. Title and body searches found #3050
and no separate Portal proposal. This is a board-specific follow-up, not a new
paddle driver.

## Proposed change

A minimal Portal DTS/pinctrl addition that reuses upstream's input naming and
mapping conventions, with explicit credits. Confirm with ROCKNIX which
maintained board tree to change. Review GPIO ownership, pulls, debounce, key
codes, InputPlumber matching and suspend/wakeup behavior. Game/OS mode cycling
and desktop policies stay in the port.

## Before submission

Build and validate the DTS, then test a recovery-backed Portal kernel candidate
with physical press and release, held keys, repeated presses and sleep/resume.
Disable the userspace GPIO claimant during that test to avoid competing owners.

## Credits

ROCKNIX and #3050 contributors, Linux gpio-keys/pinctrl/input, AYN and Pocknix
prior art. The Portal physical verification and the userspace bridge are
project work. See the [upstream review record](upstream-review.json).
