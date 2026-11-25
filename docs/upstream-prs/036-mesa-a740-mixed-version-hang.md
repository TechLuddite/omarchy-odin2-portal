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
  Whether a runtime write takes effect without a reboot is not checked.
