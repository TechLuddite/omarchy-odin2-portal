# C041: Superwhisper Adreno 740 Turnip Vulkan ASR corruption and 1-thread CPU fallback

- **Target:** Superwhisper (`superwhisper-bin 1:1.4.1-1`, proprietary upstream `LicenseRef-proprietary`, packaged for `aarch64` in `omacom/omarchy-pkgs`).
- **Status:** `research` (cataloged `2026-12-10`, not yet reported; proprietary binary, report via `superwhisper report` or vendor support channel rather than a code PR).

## Problem

On the AYN Odin 2 Portal (Qualcomm SM8550, Adreno 740, Mesa Turnip `vulkan-freedreno 1:26.3.1-3.1`, `aarch64`), `superwhisper-bin 1:1.4.1-1` (`profile: portable-vulkan`, commit `6868ca0326a1cdce532667b9016389d644a3a863`) fails its built-in GPU self-check on Turnip Vulkan and corrupts transcription when `linux.asrBackend` is forced to `vulkan`.

In `auto` mode it falls back to CPU (`threads: 1`), which runs `7.3x` slower than `voxtype 1.3.2` ONNX INT8 CPU on the same hardware.

## Evidence (2026-12-10, Portal hardware)

Measured on the same `16.174 s` 16 kHz mono WAV speech sample (`espeak-ng` -> `ffmpeg`):

| Backend | Warm ASR time | Real-time factor | Output |
| --- | ---: | ---: | --- |
| `superwhisper` `parakeet-tdt-0.6b-v3-q4` (`Vulkan0`) | `1.87 s` (`1.97 s` wall) | `8.6x` | Corrupted: repeated `"tamb "` tokens; `gpu_self_check: {"asr": "failed: heard \"\""}` |
| `superwhisper` `parakeet-tdt-0.6b-v3-q4` (`CPU`, `threads: 1`) | `5.63 s` (`5.76 s` wall) | `2.9x` | Accurate |
| `voxtype 1.3.2` `parakeet-tdt-0.6b-v3-int8` (ONNX CPU baseline) | `0.77 s` | `21.0x` | Accurate |

## Notes

- `superwhisper-bin` was uninstalled from the Portal after testing (`pacman -Rns superwhisper-bin`, models removed) and `omarchy-default-dictation` remained `voxtype`.
- Because `asr-worker` is closed-source (`LicenseRef-proprietary`), no source patch can be submitted upstream; report the reproducer (`gpu_self_check` failure on `Adreno 740` / Turnip `26.3.1` + single-thread CPU fallback) to Superwhisper's support/bug tracker, and keep `omacom/omarchy-pkgs` informed only if packaging notes or optional-dependency guidance for `vulkan-freedreno` needs updating.
