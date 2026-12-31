# C051: WOW64 / ARM64EC BTCpuProcessTerm() -> SuspendAllThreads() infinite loop on process exit

Target: [FEX-Emu/FEX](https://github.com/FEX-Emu/FEX) (issue report only; `FEX/CONTRIBUTING.md` prohibits AI/LLM code contributions)
Status: Submitted 2026-12-30 (`2026-12-31T06:59Z`) as [FEX-Emu/FEX#6281](https://github.com/FEX-Emu/FEX/issues/6281) (`OPEN`, bug report only, zero code/patch links). Local fix branch `fix/suspend-all-threads-ntstatus` (`42bb339` on `77f8921`) is kept on `TechLuddite/FEX`, cross-compiled with `llvm-mingw 20261215` (`libwow64fex.dll` `971a71a0…97b3a9`, `libarm64ecfex.dll` `6d250383…739700`), and deployed locally to `Proton Experimental (ARM64)` on the Portal (originals backed up under `~/.local/state/fex-wow64-fix/20261231T064954Z/`).

## Problem

When a 32-bit WOW64 Windows game (*DiRT 3 Complete Edition*, AppID `321040`, running under `Proton Experimental (ARM64)`) exits via `NtTerminateProcess`, `libwow64fex.dll` hangs indefinitely at ~243% CPU inside `BTCpuProcessTerm()` -> `SuspendAllThreads()`.

In `Source/Windows/WOW64/Module.cpp:707-748` (and identically in `Source/Windows/ARM64EC/Module.cpp:819-859`):

1. `SuspendAllThreads()` initializes `ULONG SuspendCount {}` (zero), calls `RtlWow64SuspendThread(*FrontendData->ThreadHandle, &SuspendCount)`, and ignores the returned `NTSTATUS`.
2. When any entry remaining in `Threads` refers to an already-terminated/exiting thread, Wine's `wineserver` returns `STATUS_ACCESS_DENIED` (`0xC0000022`) without modifying `SuspendCount`, leaving `SuspendCount == 0`.
3. The `if (SuspendCount != 0) ... else { AllSuspended = false; }` branch treats `0` as "not suspended yet", sleeps 50 ms, and retries the `while (true)` loop forever while all live threads saturate to `MAXIMUM_SUSPEND_COUNT = 127` (`STATUS_SUSPEND_COUNT_EXCEEDED`, `0xC000004A`).

## Verification, 2026-12-30

- Live forensic capture on Portal (`dirt3_game.exe` hung on exit): `gdb` showed main thread stuck at `BTCpuProcessTerm + 196` -> `std::this_thread::sleep_for(50ms)` inside `libwow64fex.dll`; `strace` showed ~70 thread handles returning `0xC000004A` (`count=127`) and one handle (`0x1250`) returning `0xC0000022` (`count=0`) every 50 ms.
- Cross-compiled patched `libwow64fex.dll` and `libarm64ecfex.dll` from `TechLuddite/FEX` `fix/suspend-all-threads-ntstatus` (`42bb339`) and deployed to `Proton Experimental (ARM64)` on the Portal:
  - Automated headless Wine smoke tests with `ntsync` active: 64-bit ARM64EC (`regedit.exe`) and 32-bit WOW64 (`syswow64\regedit.exe`) both passed.
  - Confirmed physically on the Portal by the device owner: *DiRT 3 Complete Edition* launches and exits cleanly and quickly with default launch options (`ntsync` enabled).
