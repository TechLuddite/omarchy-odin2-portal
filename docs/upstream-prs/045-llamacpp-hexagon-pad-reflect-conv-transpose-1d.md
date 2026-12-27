# C045: Hexagon HTP `PAD_REFLECT_1D` and `CONV_TRANSPOSE_1D` ops

Target: [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp) (`master`)
Status: Submitted 2026-12-26 as [ggml-org/llama.cpp#36003](https://github.com/ggml-org/llama.cpp/pull/36003) (`OPEN`) from `TechLuddite/llama.cpp` branch `feat/hexagon-pad-reflect-conv-transpose-1d` (head `26d603b2b`, based on `master` `5ddea817b`, integrated on fork `portal-integration` via [TechLuddite/llama.cpp#1](https://github.com/TechLuddite/llama.cpp/pull/1)).

## Problem

Running native `llama.cpp` Kokoro-82M TTS (`Kokoro-82M-F32.gguf` + `mmproj-Kokoro-82M-F16.gguf`) on Qualcomm Hexagon v73 (`HTP0`) previously split the compute graph 51 times back to CPU because `ggml-hexagon` lacked `GGML_OP_SIN`, `GGML_OP_COS`, `GGML_OP_PAD_REFLECT_1D`, and `GGML_OP_CONV_TRANSPOSE_1D`.

## Scope and changes

- `ggml/src/ggml-hexagon/htp/pad-ops.{c,h}`, `htp-kparams.cpp`, `htp/main.c`, `htp/htp-ops.h`, `htp-opnode.cpp`:
  - Add `HTP_OP_PAD_REFLECT_1D` (`HTP_PAD_KERNEL_HVX_REFLECT_1D`) whole-row VTCM DMA pipeline for F32 tensors with strict shape, pad-width, and VTCM bounds checks.
- `ggml/src/ggml-hexagon/htp/conv-transpose-1d-ops.{c,h}`, `htp/CMakeLists.txt`, `htp/htp-ctx.h`, `htp-kparams.{h,cpp}`, `htp/main.c`, `htp-opnode.cpp`:
  - Add `HTP_OP_CONV_TRANSPOSE_1D` supporting F16 and F32 weights with F32 inputs and outputs (`p0 == 0`, `d0 == 1`), using double-buffered 2D DMA, output-channel blocking, overlap-tail carry across time tiles, 64-lane widening `Q6_Wqf32_vmpy_VhfVhf` FMAs for F16 weights, and 64-bit overflow-checked VTCM layout solving.
- `docs/ops/Hexagon.csv` and `docs/ops.md`:
  - Regenerated from `test-backend-ops support -b HTP0` (`PAD_REFLECT_1D`: 8/8, `CONV_TRANSPOSE_1D`: 118/118, both flipped to supported).
- `GGML_OP_SIN` and `GGML_OP_COS` are intentionally excluded from `#36003` because upstream [ggml-org/llama.cpp#31674](https://github.com/ggml-org/llama.cpp/pull/31674) already covers them; the complete 4-op 0-split Portal build is preserved on `TechLuddite/llama.cpp` branch `portal/kokoro-hexagon-0split`.

## Overlap check, 2026-12-26

Checked open PRs on `ggml-org/llama.cpp` against `master` `5ddea817b`:
- `ggml-org/llama.cpp#31674` covers Hexagon `SIN`, `COS`, and `MEAN` (excluded from our upstream PR).
- No open PR implements Hexagon `PAD_REFLECT_1D` or `CONV_TRANSPOSE_1D`.

## Verification, 2026-12-26

- Cross-compiled with Hexagon SDK `6.7.0.0` (`v73`) and Clang `21.1.8` (`arm64-linux:v0.8`).
- Verified on real Qualcomm SM8550 (`HTP0`, Hexagon v73, 4 HVX, 8 MB VTCM, AYN Odin 2 Portal):
  - `test-backend-ops test -b HTP0 -o PAD`: `OK` (`2/2 backends passed`).
  - `test-backend-ops test -b HTP0 -o PAD_REFLECT_1D`: `OK` (`2/2 backends passed`, `8/8` supported).
  - `test-backend-ops test -b HTP0 -o CONV_TRANSPOSE_1D`: `OK` (`2/2 backends passed`, `118/118` supported).
- End-to-end Kokoro-82M live Portal deployment (`native/voice/odin-kokoro-hexagon.service` + `odin-voice-stt-proxy` with `--mask-cpu-stt --mask-cpu-tts`):
  - `0` graph splits in `mmproj` (`3.7–4.1x RT`, `300 ms` host CPU per 4-second clip vs `15,542 ms` on stock ONNX CPU — `51.8x` less CPU / `98.1%` reduction; `GGML_HEXAGON_OPFILTER=CONV_TRANSPOSE_1D` yields `5.12x RT` burst at `708 ms` CPU).
  - `voice-lite` container RAM dropped from `854.2 MiB` (`1.5 GiB` peak) to `149.7 MiB` (`165.2 MiB` peak); `odin-kokoro-hexagon.service` uses `220.7 MiB` steady-state alongside resident Voxtype Parakeet `HTP0`.
