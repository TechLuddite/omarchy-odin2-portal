# C052: WOW64 / ARM64EC internal sync shims steal guest `NtWaitForAlertByThreadId` wakeups

Target: [FEX-Emu/FEX](https://github.com/FEX-Emu/FEX) (existing issue confirmation only; `FEX/CONTRIBUTING.md` prohibits AI/LLM code contributions)
Status: Confirmed 2026-12-31 on existing [FEX-Emu/FEX#6236](https://github.com/FEX-Emu/FEX/issues/6236#issuecomment-8251351362) (`OPEN`, bug report / trace confirmation only, zero code/patch links). Standalone local fix branch `fix/windows-sync-alert-isolation` (`bf718a3` on `77f8921`) and combined deployment branch `portal/wow64-fixes` (`d86d934`, carrying both `C051` and `C052`) are kept on `TechLuddite/FEX`, cross-compiled with `llvm-mingw 20261215` (`libwow64fex.dll` `852cc5d9…7a830`, `libarm64ecfex.dll` `f4c7e11b…3260a`), and deployed locally to `Proton Experimental (ARM64)` on the Portal (previous DLLs backed up under `~/.local/state/fex-sync-alert-fix/20261231T100642Z/`, Valve originals preserved under `~/.local/state/fex-wow64-fix/20261231T064954Z/`).

## Problem

Under `Proton Experimental (ARM64)` (`libwow64fex.dll`, verified on `FEX-2609-137-g0df84d3`, `FEX-2612-63-g6fa382e`, and `77f8921`), 32-bit Windows games such as *Alien: Isolation* (AppID `214490`) experience repeated ~5-second lockups during Criware `.USM` video playback (`FOX_IDENT.USM`, `CA_IDENT.USM`, `AMD_IDENT.USM`, `ATTRACT.USM`), accompanied by:

```text
err:sync:RtlpWaitForCriticalSection section 01FA589C "?" wait timed out in thread 0238, blocked by 0000, retrying (60 sec)
```

The same `blocked by 0000` timeout was also observed on Wine's own `dlls\ntdll\heap.c: main process heap section`.

Root cause in `Source/Windows/Common/WinAPI/Sync.cpp`:

1. Both 32-bit guest `ntdll.dll` (`RtlpWaitForCriticalSection`, `RtlAcquireSRWLock*`, `RtlWaitOnAddress`, `ConditionVariable`) and 64-bit host `ntdll.dll` share a single per-thread alert bit (`NtWaitForAlertByThreadId` / `NtAlertThreadByThreadId`).
2. `libwow64fex.dll` forwards FEX's internal WinAPI sync shims (`AcquireSRWLock*`, `WaitOnAddress`, `EnterCriticalSection`, `SleepConditionVariableSRW`, `InitOnceExecuteOnce`) directly to 64-bit `ntdll` `Rtl*` wait-on-address routines (>32,000 64-bit `RtlWaitOnAddress` calls and >500,000 `RtlWakeAddressAll` calls in 5 seconds of `AI.exe`).
3. When a 32-bit guest thread has enqueued itself on 32-bit `RtlWaitOnAddress` and FEX enters 64-bit host code and blocks on an internal SRWLock before the guest invokes `NtWaitForAlertByThreadId`, another 32-bit thread's `NtAlertThreadByThreadId` wakeup is consumed by FEX's 64-bit wait. The guest thread then sleeps for the full 5-second critical-section timeout (or deadlocks indefinitely on `INFINITE` waits).

## Verification, 2026-12-31

- Baseline on Portal (`Proton Experimental (ARM64)`, SM8550, Linux 7.4 with `ntsync` active): 15/17 automated runs stalled for 4.50–5.09 s on `FOX_IDENT.USM` with 1–5 `RtlpWaitForCriticalSection ... blocked by 0000` timeouts; unchanged by `PROTON_NO_NTSYNC=1`, `PROTON_NO_FSYNC=1`, `xaudio2_7=b`, `DXVK_FRAME_RATE=60`, `FEX_TSOENABLED=1`, `FEX_SMALLTSCSCALE=0`, `PULSE_LATENCY_MSEC=60`, audio disabled, or `PROTON_USE_WINED3D=1`.
- Replaced `Source/Windows/Common/WinAPI/Sync.cpp` wait backend with a private wait table and reusable pool of anonymous `SynchronizationEvent` handles (`NtCreateEvent` / `NtWaitForSingleObject(..., FALSE, ...)` / `NtSetEvent`), verified via `llvm-readobj --coff-imports` to leave zero alert-using `Rtl*` sync imports in both `libwow64fex.dll` and `libarm64ecfex.dll`.
- Automated Portal runs on the patched build:
  - 3/3 consecutive full intro runs (`FOX_IDENT` -> `CA_IDENT` -> `AMD_IDENT` -> `KGCROP` main menu): 0 freezes, 0 `RtlpWaitForCriticalSection` timeouts (`37.17 s`, `37.16 s`, `37.08 s`).
  - 2m 57s full soak (intros -> 2 min idle `KGCROP.USM` -> `ATTRACT.USM` decoding `31.05 MB` at 1.0x): 0 freezes >= 1.5 s, 0 `RtlpWaitForCriticalSection` timeouts.
- Physical hardware check on the Portal by the device owner: *Alien: Isolation* intro/attract videos play without lockups and both *Alien: Isolation* and *DiRT 3* run smoothly (with uncontended SRWLock releases also avoiding Wine's unconditional `RtlWakeAddressAll` overhead).
