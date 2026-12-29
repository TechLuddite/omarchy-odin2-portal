# C046: Keep Omi's speech worker on fast physical cores

Target: [omacom/omarchy](https://github.com/omacom/omarchy) (`quattro`)
Status: Submitted 2026-12-29 as [omacom/omarchy#25664](https://github.com/omacom/omarchy/pull/25664) (`OPEN`) from `TechLuddite/omarchy` branch `fix/omi-speech-hybrid-cores` (head `389b1dc5c` on `quattro` `004bdadef`).

## Problem

Omi's in-process English TTS (`default/voice/omarchy_voice/speech.py`, `libptts.so` running `gradium/phonon-31m-en` via `gradium-ai/xn-ptts`) sizes its Rayon/worker thread pool (`xn-worker-*`) from `sched_getaffinity(0)` at normal priority. On hybrid CPUs (ARM big.LITTLE, Apple Silicon on Linux, Intel P/E/LPE), spanning every core creates cross-cluster straggler contention, burns 5+ cores simultaneously alongside PipeWire + WebRTC AEC, increases TTFA, and causes audio underruns under load.

## Scope and changes

- `default/voice/omarchy_voice/speech.py`:
  - `_worker_cpu_affinity()` picks up to `min(4, len(allowed) // 2)` distinct physical cores (deduplicating SMT siblings via `thread_siblings_list`), preferring Intel `/sys/devices/cpu_core/cpus`, then ARM/EAS `cpu_capacity` (`>= 50%` of max capacity so homogeneous boost CPUs like Snapdragon X Elite stay together while Little cores are excluded), then `cpufreq` (`>= 80%` of max clock), then symmetric physical cores.
  - `_configure_worker_thread()` runs under `_turn` before `_speaker().say()`, sets thread-local `sched_setaffinity(0, ...)` without mutating `os.environ` (avoiding POSIX `setenv()`/`getenv()` races and child-process env leakage, while respecting any explicit non-empty `RAYON_NUM_THREADS`), and sets Linux thread-local `nice +10`.
- `test/shell.d/voice-test.sh`:
  - Pure synthetic sysfs regression tests for ARM big.LITTLE (`cpu_capacity`), homogeneous boost CPUs, Intel hybrid + SMT (including `intel_p == allowed` no-fallthrough), 3-tier frequency fallback, symmetric SMT, cgroup/`taskset` subsets, and explicit/whitespace `RAYON_NUM_THREADS`.

## Verification, 2026-12-29

- `bash test/shell.d/voice-test.sh`: passed (`EXIT=0`) at `389b1dc5c`.
- Measured on Snapdragon 8 Gen 2 (Portal, 3x A510 Little + 4x A715/A710 Mid + 1x X3 Prime):
  - Before (all 8 cores): 30-35 ms TTFA, 8.7-9.7x RT, 5.18 active cores, 5.65 CPU-s on a 10.6s utterance.
  - After (`{7,3,4,5}`, 4 fast cores): 14-19 ms TTFA, 10.3-11.4x RT, 3.57 active cores, 3.31 CPU-s (-41%).
  - Verified `libptts.so` spawns 3 `xn-worker-*` threads (4 total) inheriting `cpus=3-5,7` while the main Python process stays unpinned on `cpus=0-7`.
