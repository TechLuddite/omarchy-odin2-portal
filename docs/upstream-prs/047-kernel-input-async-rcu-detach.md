# C047: Avoid blocking synchronize_rcu() on /dev/input/* char device close

Target: Linux input subsystem (`linux-input@vger.kernel.org`, Dmitry Torokhov)
Status: Submitted 2026-12-30 (`21:20 UTC`) as a 4-patch series ([lore.kernel.org thread](https://lore.kernel.org/linux-input/LV5PR84MB402680EE58CB563C05E19A6EA720A@LV5PR84MB4026.NAMPRD84.PROD.OUTLOOK.COM/T/)) from local branch `upstream/input-async-rcu-detach` (`653405113520` on `torvalds/linux` `master` `f69035c81d74`, checked zero-overlap against `dtor/input` `next` `295899b6fd1b`). Backported cleanly onto the Portal's `7.4.0-rc4-npu-ll-portal-clean+` kernel and installed in `/boot/KERNEL` (`65c2e3e1…38cbd`) on 2026-12-30.

## Problem

When userspace opens and closes `/dev/input/*` nodes sequentially (for example during `SDL_Init(SDL_INIT_GAMECONTROLLER | SDL_INIT_HAPTIC)` or Wine/Proton `winebus.sys` startup), every `close()` stalls for one or two full RCU grace periods:

1. `evdev_detach_client()`, `joydev_detach_client()`, and `mousedev_detach_client()` call `synchronize_rcu()` before freeing the detached client struct.
2. When the last reader closes an idle node, `input_close_device()` calls a second `synchronize_rcu()` after decrementing `handle->open`.

On `CONFIG_HZ=250` `PREEMPT_RCU` kernels (including the Portal's mainline ARM64 kernel), each `synchronize_rcu()` blocks ~10-35 ms. Across 15 input nodes probed sequentially at launch, these blocking closes added ~1.0-1.3 s to every cold SDL/Wine/Proton startup.

## Scope and changes

Four atomic patches (`34 insertions(+), 24 deletions(-)` across 4 files):

1. `drivers/input/input.c` (`Input: synchronize handle->open with dev->event_lock`): updates `handle->open` under `scoped_guard(spinlock_irq, &dev->event_lock)` in `input_open_device()` and `input_close_device()`, eliminating the `synchronize_rcu()` calls while keeping exact synchronous exclusion with `input_pass_values()` (which already runs under `dev->event_lock`) and fixing KCSAN races on `handle->open`.
2. `drivers/input/evdev.c` (`Input: evdev - free detached clients asynchronously via kvfree_rcu()`): adds `#include <linux/rcupdate.h>`, detaches `client->evmasks[]` under `spin_lock_irq(&client->buffer_lock)` in `evdev_release()`, frees the bitmaps synchronously outside the lock, and reclaims `evdev_client` asynchronously via `kvfree_rcu(client, rcu)`.
3. `drivers/input/joydev.c` (`Input: joydev - free detached clients asynchronously via kfree_rcu()`): adds `#include <linux/rcupdate.h>` and reclaims `joydev_client` via `kfree_rcu(client, rcu)`.
4. `drivers/input/mousedev.c` (`Input: mousedev - free detached clients asynchronously via kfree_rcu()`): adds `#include <linux/rcupdate.h>` and reclaims `mousedev_client` via `kfree_rcu(client, rcu)`.

## Verification, 2026-12-30

- `scripts/checkpatch.pl --strict`: 0 errors, 0 warnings, 0 checks on all four patches.
- `W=1` compile (`x86_64` on `v7.5-rc1` and `aarch64` on `v7.4-rc4`): 0 warnings.
- QEMU `x86_64` (`v7.5-rc1` `f69035c81d74`, `CONFIG_HZ=250`, `PREEMPT_RCU`, `PROVE_LOCKING`, `PROVE_RCU`, `DEBUG_ATOMIC_SLEEP`, 15 `uinput` devices, `evdev`/`joydev`/`mousedev` as modules):
  - 60 closes (`30x event* + 15x js* + 15x mouse*`): `989.89 ms -> 7.44 ms` (`133x faster`).
  - 20 held-open `event0` closes: `163.24 ms -> 1.44 ms` (`114x faster`).
  - Stress (6,000 concurrent open/close cycles + 500 `EVIOCSMASK` + live IRQ event injection + `uinput` hotplug destroy + immediate `rmmod` of all 3 modules): `432.52 ms`, `rc=0,0,0`, zero lockdep/RCU/atomic-sleep warnings.
- Real SM8550 hardware (Portal, `7.4.0-rc4-npu-ll-portal-clean+` `#2 SMP PREEMPT Wed Dec 30 12:26:11 PST 2026`, `/boot/KERNEL` `65c2e3e1…38cbd`):
  - `strace` 36x `close(/dev/input/*)` in `SDL_Init(GAMECONTROLLER | HAPTIC)`: `874.73 ms` (max `67.77 ms`) `-> 0.57 ms` (max `0.03 ms`, `1,535x faster`).
  - `SDL_Init(GAMECONTROLLER | HAPTIC)` wall time (median of 3): `973.72 ms -> 62.39 ms` (`15.6x faster`).
  - Cold `Proton Experimental (ARM64)` + `SLR4-arm64` launch: `2,670.9 / 2,580.2 ms -> 1,574.7 / 1,610.0 ms` (64-bit PE) and `2,770.1 / 2,858.2 ms -> 1,772.5 / 1,757.0 ms` (32-bit FEX WOW64), saving `-1.0 to -1.1 s`.
  - Cold bare ARM64 Wine launch: `2,138.4 / 1,639.1 ms -> 1,119.5 / 758.8 ms` (64-bit) and `2,171.7 ms -> 810.5 ms` (32-bit FEX WOW64), saving `-0.9 to -1.36 s`.
  - Clean internal UFS reboot, `0` failed system/user units, zero kernel warnings/errors across boot, benchmarks, and gameplay tests.
