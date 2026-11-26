# C036: A740 GPU hangs when two Mesa releases share the GPU across 26.3.1

Target: [mesa/mesa](https://gitlab.freedesktop.org/mesa/mesa), an issue
report. Status: [issue 16976](https://gitlab.freedesktop.org/mesa/mesa/-/work_items/16976) open, filed by the maintainer on
2026-11-23 without the crash dumps. The issue text was agent-written.

## Problem

Mesa 26.3.1 carries commit `3283fdb9bf2` (backport of `c534b8df833`),
"freedreno: update SP_DBG_ECO_CNTL magic reg value on A740". It changes the
register from `0x10000000` to `0x10200000` for A740 chip IDs, the Portal's
`0x43050a01` among them.

On the Portal the host runs one Mesa release for the compositor and desktop
clients, and Steam games run x86 under FEX with the Turnip from a guest tree.
After a host update to 26.3.1 with the guest at 26.2.4, every Proton game
launch ended in a kernel GPU hang recovery within 40 seconds to 6 minutes.
The same split exists wherever a container or runtime ships its own Mesa.

## Evidence, 2026-11-22

Kernel 7.4-rc1, Alien Isolation through Proton Experimental and DXVK, each
run launched by the maintainer:

| Host Mesa | Guest Turnip | Result |
| --- | --- | --- |
| 26.3.1 | 26.2.4 | Recovery on 11 of 11 launches |
| 26.2.6 | 26.2.4 | 62 minutes, no recovery |
| 26.3.1 with `3283fdb9bf2` reverted | 26.2.4 | 36 minutes, no recovery |
| 26.3.1 | 26.3.1 | No recovery and no translation fault from 2026-11-22 23:00 to 2026-11-23 05:26, three games launched |

Two kernel GPU crash dumps from the failing state are kept in the private
evidence. Xwayland, memory pressure and msm buffer eviction were tested and
ruled out. The full record is in [steam.md](../steam.md).

## Not established

- Whether the kernel saves and restores `SP_DBG_ECO_CNTL` per context on this
  GPU. One crash dump shows the guest's value in the hung context.
- Whether other A740 devices and kernels behave the same.
- The two GPU recoveries in the journal from 2026-11-15, before the host
  update. The issue discloses them as unexplained.

## Portal fix

The guest drivers were replaced by hand with the 26.3.1-2 files that
`native/update-steam-guest-turnip.sh` installs, and the host is on the stock
26.3.1 packages. Since 2026-11-23 the installer pins the same release and the
Steam launcher refuses to start on a mismatch (see [steam.md](../steam.md)). The revert is kept on `TechLuddite/mesa` branch
`portal/26.3.1-a740-eco-revert` (`0b4b65a092b`) and is not installed.

## Open

- Answer the freedreno maintainer's reply on issue 16976, read 2026-11-25.
  Rob Clark asks whether the hang is tied to preemption: does booting with
  `msm.enable_preemption=0` stop it. He reads the value as lost across
  preemption, expects the shader processor to be idle at that point, and
  suggests trying `tu_cs_emit_wfi(cs);` before the loop that writes the raw
  magic registers. He adds that `comm` and `cmdline` can be redacted by hand
  in a devcoredump. The issue also gained the `turnip` label and one
  thumbs-up.
- Neither test has been run. Both need the failing mix back (host 26.3.1,
  guest Turnip 26.2.4), which the installer pin and the launcher check now
  prevent, so each needs the owner's go-ahead. The parameter exists on the
  Portal as `/sys/module/msm/parameters/enable_preemption`, writable by root.

## Test preparation, 2026-11-25

Prepared on the desktop. Nothing on the Portal was changed and no test was
run.

- Preemption is active on the current kernel: the parameter reads `-1`
  (auto) and `/sys/kernel/debug/dri/0/gpu` lists four ringbuffers.
- The parameter is read once in `a6xx_gpu_init()` to choose four rings or
  one (`drivers/gpu/drm/msm/adreno/a6xx_gpu.c`, kernel commit
  `44d4158f1758`). A write to the sysfs file after boot does not change the
  ring count, so the test needs the parameter on the kernel command line.
- Test image: the installed `KERNEL` (SHA256 `818aa6e2…db0b`) with
  ` msm.enable_preemption=0` appended to the command line in the boot image
  header. 24 bytes differ, the kernel, device tree and ramdisk are
  unchanged. SHA256
  `df2a15c82abc132ae94e853e32a68a26f776c694fa307b31fad693c059d7bc81`. It is
  kept with the private boot images, for `fastboot boot` from RAM. Nothing is
  written to the ESP and a normal reboot returns to the installed kernel.
- The 26.2.4 guest drivers saved on 2026-11-22 are still on the Portal under
  `/var/lib/odin-portal-update/20261122T083518Z/t5-guest-26.2.4/`.
- The host is now `mesa` 1:26.3.1-3, the same Mesa release as in the issue.
- Local Mesa branches with `tu_cs_emit_wfi(cs);` before the raw magic
  register loop in `tu_cmd_buffer.cc`: `portal/26.3.1-a740-wfi-test`
  (`e88b78d61b1`) and `portal/26.2.4-a740-wfi-test` (`65ca524fe44`). Not
  built and not pushed.

Planned order, each step with the owner's go-ahead:

1. Restore the 26.2.4 guest drivers into the guest overlay and remount the
   guest. Launch with `ODIN_STEAM_ALLOW_MESA_MISMATCH=1`.
2. Control on the installed kernel: confirm the hang still reproduces on
   kernel 7.4-rc4 and host 26.3.1-3. The issue's evidence is from 7.4-rc1.
3. Reboot to the bootloader, `fastboot boot` the test image, confirm
   `/proc/cmdline` and one ringbuffer, then repeat the launch for at least
   36 minutes, the shortest clean run in the issue.
4. Report both results on the issue.
5. Wait-for-idle build only if asked again after step 4. It needs a host
   build, and an x86 guest build if the guest side is to be covered.
6. Return the guest to 26.3.1 with `native/update-steam-guest-turnip.sh` and
   confirm `odin-steam-guest-mesa-check` exits 0.

Open before step 3: `fastboot` is not installed on the desktop
(`android-tools` is absent).

## Preemption test, 2026-11-25

Result: the hang also occurs with preemption off. Run on the reference
Portal with the owner launching the games. Kernel
`7.4.0-rc4-ll-portal-clean+` in every run, host `mesa` 1:26.3.1-3, guest
Turnip 26.2.4 restored from the 2026-11-22 copy, Steam started with
`ODIN_STEAM_ALLOW_MESA_MISMATCH=1`. Times are PST.

| Run | Preemption | Game | Launch | Recovery | Kernel log |
| --- | --- | --- | --- | --- | --- |
| Control | on, 4 ringbuffers | Alien Isolation | 21:21:39 | 21:22:46, 67 s | `gpu fault ring 2 … status 00E504E7`, `hangcheck recover!`, offending task `dxvk-submit`. 10 `type=TRANSLATION source=BR_SP` faults in the 9 s before |
| Control | on | Dead Space | not read | 21:30:27 | `gpu fault ring 2 … status 00E705E7`, same recovery and task, no translation fault |
| Test | off, 1 ringbuffer | Alien Isolation | 21:35:58 | 21:40:04, 246 s | `gpu fault ring 0 … status 00E41007`, same recovery and task. 299 translation faults from 21:36:55 to 21:40:03 |

The test run was a RAM boot of the prepared image with `fastboot boot`.
Read back before the launch: `/proc/cmdline` ends in
`msm.enable_preemption=0`, the parameter reads `0`, the GPU debug file lists
one ringbuffer, no unit failed and `/boot/KERNEL` kept its hash. The owner
reported a lower frame rate and constant stutter in the test run before the
hang. One run per configuration, so the longer time to the hang with
preemption off is not a finding.

Three kernel GPU crash dumps and both kernel logs are kept on the device
under `/var/lib/odin-portal-update/c036-preempt-test/20261126T035957Z/`.
They hold local paths and are not published.

The guest was returned to 26.3.1 the same evening from the copy taken before
the test, and `odin-steam-guest-mesa-check` exits 0. The Portal was rebooted to the
installed kernel afterwards: preemption reads `-1`, four ringbuffers, no
failed unit.

The maintainer approved the reply and it was posted on issue 16976 on
2026-11-25. It gives the three runs, offers the crash dumps and asks whether
the wait-for-idle build is wanted on the host alone or in the 26.2.4 guest as
well. Copies of the three dumps with the `cmdline` line replaced are kept in
the private evidence, compressed, ready to attach. `comm` is `dxvk-submit` in
each and was left. The wait-for-idle build waits for the answer.
