# C042: Voxtype `aarch64` Vulkan GGUF worker and Qualcomm Hexagon NPU offload

Target: [peteonrails/voxtype](https://github.com/peteonrails/voxtype)
Status: `research` and prototype on fork (`TechLuddite/voxtype:feat/hexagon-npu`, `232f621e`, 2026-12-10). Not submitted upstream yet.

## Summary

Two verified `aarch64` GPU/NPU gaps were found in `voxtype 1.3.2` (`upstream/dev` `2b5eca09`) on the AYN Odin 2 Portal (Qualcomm SM8550, Adreno 740 Turnip, Hexagon v73 CDSP):

1. **Packaged `aarch64` ONNX worker lacks Vulkan (`Dockerfile.aarch64-onnx`):**
   - `Dockerfile.aarch64-onnx` omits `libvulkan-dev`/`glslc`/`libshaderc-dev` and builds `-p voxtype-gguf-worker` without `--features vulkan`, gated by `verify-gguf-companion.sh --cpu-only`.
   - `.github/workflows/build-linux.yml` checks `matrix.arch == 'x86_64'` before passing `--vulkan`, `src/setup/variant_check.rs` omits `voxtype-gguf-worker-onnx` (`aarch64`) from `packaged_worker_gpu_backends`, and `src/app/info.rs` unconditionally prints that ONNX variants' workers can use Vulkan.
   - Clean, zero-conflict upstream PR candidate to enable `--features vulkan` in `Dockerfile.aarch64-onnx` and register `voxtype-gguf-worker-onnx` in `variant_check.rs`.
   - Note: the separate `voxtype info variants` `AVX2=false` recommendation bug on `aarch64` is already covered by open upstream PR `peteonrails/voxtype#931` (replaying `#765`) and must not be duplicated.

2. **Qualcomm Hexagon v73 CDSP NPU offload (`feat/hexagon-npu`):**
   - Unmodified `handy-computer/transcribe.cpp 0.6.0` (`ggml 1.1.0`, matching open upstream PR `peteonrails/voxtype#1188` at `0.5.2`) cross-compiled cleanly for `aarch64` Linux with `-DGGML_HEXAGON=ON` using `ghcr.io/snapdragon-toolchain/arm64-linux:v0.8`, producing `libtranscribe.a`, `libggml-hexagon.a`, `libggml-htp-v73.so`, and `transcribe-link.json` with zero hard link dependency on `libcdsprpc.so` (loaded via `dlopen`).
   - Verified on `odin2` hardware (2026-12-10) on `14.889 s` 16 kHz mono live speech WAV (`LD_LIBRARY_PATH=$HOME/.local/fastrpc/lib`, `ADSP_LIBRARY_PATH` including `libggml-htp-v73.so`, `GGML_HEXAGON_HOSTBUF=0`):
     - `parakeet-ultra-Q8_0.gguf` on `HTP0`: `262.6 ms` load, `251.8 ms` encode, `120.6 ms` decode, **`382.1 ms` total (`39x` RT)** vs `2,023.5 ms` (`7x` RT) on 5-core GGUF CPU and `750 ms` (`19.9x` RT, `2,300 ms` load) on stock `voxtype 1.3.2` ONNX CPU.
     - `parakeet-ultra-Q4_K_M.gguf` on `HTP0`: `148.9 ms` load, `252.5 ms` encode, `125.6 ms` decode, **`387.8 ms` total (`38x` RT)**.
     - `705.8 MiB` of model weights and `64.3 MB` of compute buffers offloaded to `HTP0` (`2.3 MB` left on CPU), 12 back-to-back runs with zero FastRPC errors or IOVA leaks (within SM8550 3 GiB `opt_vmem` / 4 GiB CDSP IOVA limit, see [C039](039-kernel-sm8550-fastrpc-iova-limit.md)).
   - Prototype wiring (`"hexagon"` backend in CLI/config/TUI, CDSP device detection in `setup npu` / `info variants`, `HTP*` selection in `voxtype-gguf-worker`, and `cmake/arm64-linux-hexagon-toolchain.cmake`) is committed on `TechLuddite/voxtype:feat/hexagon-npu` (`232f621e`, `2,915` lib + `27` worker tests pass). Wait for upstream `peteonrails/voxtype#1188` (`transcribe-cpp 0.5.2+`) before rebasing and submitting upstream.
