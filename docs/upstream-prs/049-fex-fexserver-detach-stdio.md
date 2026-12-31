# C049: FEXServer holds inherited stdin/stdout/stderr open when daemonizing

Target: [FEX-Emu/FEX](https://github.com/FEX-Emu/FEX) (issue report only; `FEX/CONTRIBUTING.md` prohibits AI/LLM code contributions)
Status: Submitted 2026-12-30 (`2026-12-31T04:40Z`) as [FEX-Emu/FEX#6280](https://github.com/FEX-Emu/FEX/issues/6280) (`OPEN`, bug report only, zero code/patch links). Earlier PR `#6278` was immediately closed upon reading `CONTRIBUTING.md`; local reference branch `fix/fexserver-detach-stdio` (`fcd4172`) remains on `TechLuddite/FEX` only and is not installed over Steam's managed `FEX-Emu`.

## Problem

When `FEXServer` is spawned in background/daemon mode (`!Options.Foreground`, outside `FEXServerManager`), `DeparentSelf()` in `Source/Tools/FEXServer/Main.cpp` forks and calls `setsid()`, but leaves inherited `stdin`, `stdout`, and `stderr` file descriptors open until `PersistentTimeout` expires.

Similar to merged [FEX-Emu/FEX#5109](https://github.com/FEX-Emu/FEX/pull/5109) (which closed `FEXServerManager`'s original stdout pipe), any caller capturing stdout/stderr over a pipe (such as `$(...)`, `subprocess.run(..., capture_output=True)`, or wrapper scripts) blocks for the full `PersistentTimeout` (~1,011 ms at default 1 s, ~2,019 ms at `-p 2`) waiting for EOF after the short-lived FEX client has already exited.

## Verification, 2026-12-30

- Reproduced on `FEX` `77f8921` (`-DBUILD_STEAM_SUPPORT=ON`):
  - `FEXServer --wait_pipe -p 2` with `/dev/null`: ~18-33 ms.
  - `FEXServer --wait_pipe -p 2` with `subprocess.run(..., capture_output=True)`: `2,019 ms` (blocked until `PersistentTimeout`).
- Verified root cause locally on desktop `x86_64` host build (`fix/fexserver-detach-stdio` `fcd4172`): redirecting stdin/stdout (and stderr when logging thread is disabled) to `/dev/null` dropped captured `--wait_pipe -p 2` from `2,019 ms` to `18.5-33.2 ms` (`109x`) in both normal and systemd sessions. Kept on fork only per upstream policy; filed `#6280` as a plain bug report.
