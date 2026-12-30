# Mainline 7.4-rc1 kernel

This page records the mainline Linux 7.4-rc1 candidates for the Portal, their
RAM boot tests on 2026-11-07 and the follow-up changes. Installation and
rollback are in [boot-recovery.md](boot-recovery.md).

## Current state (2026-12-30)

The Portal runs `7.4.0-rc4-npu-ll-portal-clean+` (`#2 SMP PREEMPT Wed Dec 30 12:26:11 PST 2026`, `/boot/KERNEL` `65c2e3e1…38cbd`), built from `TechLuddite/linux`
branch `portal/v7.4-rc4-clean-q6apm-v8-fan` (`901f3ffb03ec`) plus the 4-patch
[C047](upstream-prs/047-kernel-input-async-rcu-detach.md) `linux-input` async
RCU detach series, with DMA-BUF heaps
(`CONFIG_DMABUF_HEAPS=y`, `CONFIG_DMABUF_HEAPS_SYSTEM=y`,
`CONFIG_DMABUF_HEAPS_CMA=y`) and 128 MiB CMA (`CONFIG_CMA_SIZE_MBYTES=128`) in
[native/kernel/](../native/kernel/README.md), which also holds the build and
install procedure. The sections below are the dated record, oldest first.
Candidate A and the 7.4-rc1 builds are history.

## RAM boot tests (2026-11-07)

Both candidates were RAM-booted with `fastboot boot` from ROCKNIX-ABL, slot A.
Nothing was flashed. `/boot/KERNEL` stayed V3 (`3c6b2569…`). A normal reboot
returned to 7.2.0. Results marked "on the device" were observed physically on
the Portal. The others come from logs and enumeration.

### Candidates

| | A | B |
|---|---|---|
| Kernel | `7.4.0-rc1-portal+` | `7.4.0-rc1-portal-clean+` |
| Source | Fork `portal/v7.4-rc1` `c62f07ba9`: mainline plus carried ROCKNIX drivers | Fork `portal/v7.4-rc1-clean` `9690f7af4`: mainline plus draft drivers (C030, C031), touch fix (C032), X/Y fix |
| Image sha256 | `6fdea5a1…ffc3d2` | `48514723…c394` |
| Modules | `/usr/lib/modules/7.4.0-rc1-portal+` (327) | `/usr/lib/modules/7.4.0-rc1-portal-clean+` (327) |
| Boot | Accepted first try, SSH in about 15 s | Same |

Rootfs additions, all additive and inert on 7.2: firmware link
`/usr/lib/firmware/qcom/sm8550/ayntec -> ayn`, the two module trees,
`/etc/udev/rules.d/61-odin2-gamepad-mainline.rules` (joystick tag for bus
0x19) and `/etc/systemd/system/odin-rear-paddles.service.d/10-skip-mainline-clean.conf`
(skips the userspace paddle bridge on `*-portal-clean+`).

### Results

| Area | A | B |
|---|---|---|
| Display, GPU, Hyprland | Works (on the device) | Works |
| Touch | Rotated (recorded as mirrored until 2026-11-12) with the standard Hyprland transform 1. Transform 0 correct (on the device) | Correct with the unchanged config (on the device) |
| Speakers | Browser audio works (on the device). aw88166 logs PLL lock failures at boot only | Same boot log |
| Microphone | Not tested | 10 s of counting aloud heard clearly on playback (on the device). Recording deleted |
| Wi-Fi, USB network, battery, fan, DSPs | Works | Works |
| Netfilter for ufw/Docker | 12 of 12 rules load in a throwaway namespace (comment, limit, LOG, conntrack, state, multiport, recent, addrtype, REJECT, MASQUERADE, IPv6). `br_netfilter` not loaded or tested. ufw is not installed on this rootfs | Not repeated (same config) |
| Gamepad buttons and axes | All 16 buttons, 6 axes (ROCKNIX driver) | All 16 buttons, 6 axes (draft driver) |
| X/Y | Swapped in SDL and Steam: top Y sends BTN_NORTH (0x133), which SDL reads as X | Fixed: top Y sends BTN_Y 0x134, left X sends BTN_X 0x133 |
| Rear paddles | Userspace bridge, mode gesture works | BTN_GRIPL/BTN_GRIPR on the gamepad device, IRQs and events confirmed. Mode gesture does not work: the controls daemon still expects the old paddle device |
| Ring LEDs | Dim red at 30, per side correct (on the device) | Brightness 15 looks like A's 30 (on the device): full Imax versus the carried driver's Imax/2 |
| Rumble | Device present | A 400 ms rumble felt on the device (carried qcom-hv-haptics). Driver logs "poll HPWR_DISABLED failed after stopped play" |

### Findings

- Touch pre-rotation in the mainline Portal DT, fix confirmed on B. C032.
- X/Y swap since 7.2 came from positional face-button codes. Fixed in the
  draft driver (v4). Steam's stored mapping is SDL's guess and was rewritten
  by Steam after a manual edit. C033 is now only needed if C031 keeps
  positional codes.
- Draft driver used the deprecated `system_wq` (7.4 warns). Fixed in v5.
- Ring LED current doubles under the mainline driver. LED rating unknown.
- The Controller Control bindings on the test device follow labels (`X`=0x133,
  `Y`=0x134). Today "Y: close window" fires on the physical X button. Under
  the fixed driver the bindings follow the printed labels. Swap the two
  `combo` names when moving to the fixed kernel to keep current behaviour.
- The controls daemon must read BTN_GRIPL/BTN_GRIPR from the gamepad for the
  mode gesture on the mainline driver.

## Mode gesture follow-up (2026-11-07, backlog D11)

The mode gesture needed the paddles from the gamepad device. The wrapper
`native/odin-native-mapper` now relays them to a virtual "Odin Rear Paddles"
device. First deploy: switching worked but was inconsistent (needed a second
right press, or switched without the left held). The relay log showed lost
releases around mode switches. After adding reconciliation against the
kernel key state (EVIOCGKEY after every batch and rescan), consistent, fast
switching with no misfires and working dictation were confirmed on the device.
16 of 72 relayed edges in that run were reconciled releases.

The device's Controller Control binds were swapped through the plugin CLI
(X: Close window, Y: Universal paste) to keep the same physical buttons under
the fixed driver, with a backup of the previous configuration. Under 7.2 these
binds are now reversed.

## Hardware plugin follow-up (2026-11-07)

A Proton game stuttered on the installed 7.4 kernel at the saved Saver level
(CPU ceilings 1.23/1.79/1.84 GHz, GPU 401 MHz). At Full it ran normally again
(on the device). The plugin also needed two presses per power
level: startup kept retrying the fan, which the mainline kernel owns.
Odin2-Portal-Hardware 0.4.1 (`31f387b`) reports `fan_owner`, restores power
alone when the kernel owns the fan, explains kernel fan control on the Fan
tab, and replaces the power explanation and preview buttons with a ceilings
table. 91 unit tests and the hardware, startup and lighting QML suites pass
on the Portal. Deployed with the root helper reinstalled, the plugin in
`io.github.techluddite.odin2-portal-hardware.local-0.4.1`, 0.4.0 banked under
`~/.local/state/odin2-portal-hardware/deployments/` and the same right-bar
position. After deployment: Full applied in one pass, GPU ceiling
680 MHz, `fan_owner` kernel, no error. Manual fan control is backlog H8.

0.4.1 still left power buttons unresponsive and the refresh indicator
flashing (on the device): `Service.qml` also required a fan mode, so startup
reran on every refresh. 0.4.2 (`c2e1424`) fixes that check, removes the
refresh button and the panel note (now in the README), and adds the live UFS
ceiling to the table. The startup QML test now requires stable readiness and
fails against 0.4.1's `Service.qml`. Deployed in
`io.github.techluddite.odin2-portal-hardware.local-0.4.2`, with 0.4.1 banked
the same way. No startup process ran in an 8 s sample
afterwards, Full applied, `fan_owner` kernel.

## Installation

Candidate B was installed to `/boot/KERNEL` on 2026-11-07. See
[boot-recovery.md](boot-recovery.md) for the installed images and rollback.

## Landlock follow-up (2026-11-08)

`checkupdates` and every `pacman -Sy` on the Portal failed: "restricting
filesystem access failed because Landlock is not supported by the kernel".
pacman 7.1.0 downloads as `DownloadUser = alpm` (`/etc/pacman.conf:38`)
inside a Landlock sandbox. The running config had
`# CONFIG_SECURITY_LANDLOCK is not set` while `CONFIG_LSM` already listed
landlock, and `/sys/kernel/security/lsm` read `capability`.

Config change in the native build tree on the Portal (previous config saved),
after `olddefconfig`:

```text
CONFIG_LOCALVERSION="-ll-portal-clean"   (was "-portal-clean")
CONFIG_SECURITY_NETWORK=y                (selected by Landlock)
CONFIG_SECURITY_PATH=y                   (selected by Landlock)
CONFIG_SECURITY_LANDLOCK=y
CONFIG_SECURITY_LANDLOCK_LOG=y
```

The source tree on the Portal (`c93b84b9c`) has the
same tree as fork commit `eb68a2e5c` (`a1af997`), so no source changed. The
new release name keeps a separate module tree, because without
`MODVERSIONS` a module built for the other config would load unchecked. It
still matches the `*-portal-clean+` condition in the paddle bridge drop-in.
Built natively with `make -j8 Image modules dtbs` (exit 0). Installation,
image packing and rollback are in [boot-recovery.md](boot-recovery.md).

Results after a normal reboot:

| Check | Result |
|---|---|
| `uname -r` | `7.4.0-rc1-ll-portal-clean+` |
| `/sys/kernel/security/lsm` | `capability,landlock` |
| Failed system and user units | None |
| Kernel errors | The known aw88166 PLL lock messages at boot only |
| Root `pacman -Sy` into a temporary database | `omarchy`, `moarchy` and `btsouth` synced through the `alpm` sandbox. `core`, `extra`, `alarm` and `aur` timed out because `ca.us.mirror.archlinuxarm.org` was unreachable from the desktop as well |
| Non-root `checkupdates` | Still fails. Under fakeroot the sandbox reports a Landlock `EPERM`. Not yet compared with a healthy mirror |
| Physical acceptance on this kernel | Display, touch, speakers, microphone, gamepad, LEDs, rumble and sleep confirmed on the device as one combined check (2026-11-08). Per-item results were not recorded separately |

## Rebase to v7.4-rc4, 2026-11-23

`portal/v7.4-rc4-clean` (`487c1a1b55b0`) on `TechLuddite/linux` is the 20
commits of `portal/v7.4-rc1-clean` rebased onto `v7.4-rc4` (`b6a9fa34ce41`).
The rebase had no conflict and `git range-diff` reports all 20 patches
unchanged. `portal/v7.4-rc1-clean` is untouched and is still what the Portal
runs. Between rc1 and rc4, mainline changed one file the carried commits also
touch: `3857bc06e5a4`, "ASoC: qcom: q6apm-dai: reject compress rings larger
than the DMA buffer".

The upstream candidate branches also merge cleanly onto v7.4-rc4:
`upstream/q6apm-dai-ack-v8`, `upstream/portal-touch-orientation-v2`,
`upstream/htr3212-v4` and `upstream/ayn-odin2-gamepad-v5`.

Built and installed the same day. `portal/v7.4-rc4-clean-q6apm-v8`
(`44d4158f1758`) is `portal/v7.4-rc4-clean` with its last commit, the older
single q6apm fix, replaced by the two patches of `upstream/q6apm-dai-ack-v8`.
That is the series the Portal had been running as a separately built module.
`q6apm-dai.c` differs from the v8 branch only by mainline's own change
between rc1 and rc4.

Built natively on the Portal in a new worktree `~/Projects/linux-rc4` with
`O=~/.cache/k74/rc4-build`, from the previous config after `olddefconfig`.
The only config differences are two options new in mainline,
`CONFIG_ARM64_ERRATUM_2738461=y` and
`CONFIG_ARM64_WORKAROUND_BROKEN_AMU_CORECNT=y`. `make -j8 Image modules dtbs`
exited 0 with no warnings. The build needs `bc`, which is not a package on
the Portal: put `~/.local/bin` on `PATH`, where the copy used by the earlier
builds lives. The device tree is byte-identical to the previous build's.
Installation and rollback are in [boot-recovery.md](boot-recovery.md).

## Userspace fan control DTB update, 2026-12-06 (H8)

Inspection of live sysfs and the decompiled Portal DTB showed that
`qcs8550-ayntec-common.dtsi` bound `pwm-fan` across four thermal zones
(`cpu0-thermal`, `cpu3-bottom-thermal`, `cpu7-bottom-thermal` and
`gpuss-0-thermal`) with `cooling-levels` capped at 175/255 (~69% duty), and
that its `gpuss-0-thermal` `map0` overwrote `sm8550.dtsi`'s GPU passive
throttling entry (`<&gpu THERMAL_NO_LIMIT THERMAL_NO_LIMIT>`).

Branch `portal/v7.4-rc4-clean-q6apm-v8-fan` (`901f3ffb03ec`) adds a Portal-only
overlay in `arch/arm64/boot/dts/qcom/qcs8550-ayntec-odin2portal.dts` that
deletes the active trips and `pwm-fan` cooling maps from all four zones, keeps
the SoC passive (90 / 95 C CPU, 85 C GPU), hot (90 C GPU) and critical (110 C)
trips intact, and restores `gpuss-0-thermal` `map0` to GPU passive throttling.
`pwm-fan` retains its probe-time fail-safe PWM default until
`odin2-portal-hardware.service` claims `pwm1`.

Only `qcs8550-ayntec-odin2portal.dtb` was rebuilt (`8d61c6c5…`) and repacked
with the existing `Image.gz`, modules, ramdisk and command line. Both RAM boot
and internal UFS boot passed 27 of 27 `portal-state` checks with 0 `pwm-fan`
thermal bindings, `gpuss-0-thermal` bound to `devfreq-3d00000.gpu`, and helper
Auto/Manual/Max control confirmed on hardware up to PWM 255 (~6367 RPM).
Installation and rollback are in [boot-recovery.md](boot-recovery.md).

## Linux input async RCU detach update, 2026-12-30 (C047)

Profiling Windows game launches on the Portal showed that sequential
`close(/dev/input/*)` calls during `SDL_Init(GAMECONTROLLER | HAPTIC)` and
Wine's `winebus.sys` startup were blocking for 10-68 ms each (~875 ms total
across 36 closes) due to back-to-back `synchronize_rcu()` calls in
`evdev_detach_client()` / `joydev_detach_client()` and `input_close_device()`
on `CONFIG_HZ=250` `PREEMPT_RCU`.

The 4-patch [C047](upstream-prs/047-kernel-input-async-rcu-detach.md) series
(submitted upstream to `linux-input` on 2026-12-30) removes both blocking grace
periods by synchronizing `handle->open` under `dev->event_lock` in `input.c`
and reclaiming detached clients asynchronously via `kvfree_rcu()` (`evdev.c`,
with `client->evmasks[]` detached under `buffer_lock` and freed synchronously)
and `kfree_rcu()` (`joydev.c`, `mousedev.c`).

Built incrementally on the Portal (`W=1` clean, `Image` SHA256 `42b6e007…468b`)
and repacked with the unchanged H8 DTB and Omaboot ramdisk (`65c2e3e1…38cbd`).
On live Portal hardware, `strace` 36x `close(/dev/input/*)` dropped from
`874.73 ms` to `0.57 ms` (`1,535x`), `SDL_Init(GAMECONTROLLER | HAPTIC)` median
dropped from `973.72 ms` to `62.39 ms` (`15.6x`), cold `Proton Experimental
(ARM64)` launch dropped by `-1.0 to -1.1 s`, and cold bare ARM64 Wine launch
dropped by `-0.9 to -1.36 s`, with zero kernel warnings or failed units.
Installation and rollback are in [boot-recovery.md](boot-recovery.md).
