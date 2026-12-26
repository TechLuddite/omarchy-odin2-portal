# C042: Voxtype `aarch64` Vulkan GGUF worker and Qualcomm Hexagon NPU offload

Target: [peteonrails/voxtype](https://github.com/peteonrails/voxtype)
Status: `partial_submitted` (2026-12-11):
- Split PR 1 (graceful EOF worker shutdown, signed `50ba9773` on `fix/gguf-worker-eof-shutdown`): submitted upstream as [peteonrails/voxtype#1228](https://github.com/peteonrails/voxtype/pull/1228) against `dev`.
- Split PR 2 (`aarch64` Vulkan GGUF worker, signed `f2868c8c` on `feat/aarch64-vulkan-gguf-worker`): verified locally (`fmt`/`clippy`/`cargo test`/packaging tests), held for physical Portal testing before upstream submission.
- Split PR 3 (Qualcomm Hexagon v73 CDSP NPU offload): submitted upstream on 2026-12-21 as [peteonrails/voxtype#1250](https://github.com/peteonrails/voxtype/pull/1250) (Draft PR from signed `215d732f` on `feat/hexagon-npu-upstream`, excluding the duplicate `#1228` commit and adding `docs/CONFIGURATION.md`), waiting for upstream `#1188` (`transcribe.cpp 0.5.2+`) before rebasing and marking ready. Fork Draft PR [TechLuddite/voxtype#1](https://github.com/TechLuddite/voxtype/pull/1) (`feat/hexagon-npu` at `4a0acd36`) stays as the original combined prototype.

## Summary

Three verified `aarch64` GPU/NPU and worker-lifecycle findings were confirmed in `voxtype 1.3.2` (`upstream/dev` `2b5eca09`) on the AYN Odin 2 Portal (Qualcomm SM8550, Adreno 740 Turnip, Hexagon v73 CDSP):

1. **Packaged `aarch64` ONNX worker lacks Vulkan (`Dockerfile.aarch64-onnx`):**
   - `Dockerfile.aarch64-onnx` omits `libvulkan-dev`/`glslc`/`libshaderc-dev` and builds `-p voxtype-gguf-worker` without `--features vulkan`, gated by `verify-gguf-companion.sh --cpu-only`.
   - `.github/workflows/build-linux.yml` checks `matrix.arch == 'x86_64'` before passing `--vulkan`, `src/setup/variant_check.rs` omits `voxtype-gguf-worker-onnx` (`aarch64`) from `packaged_worker_gpu_backends`, and `src/app/info.rs` unconditionally prints that ONNX variants' workers can use Vulkan.
   - Clean, zero-conflict upstream PR candidate to enable `--features vulkan` in `Dockerfile.aarch64-onnx` and register `voxtype-gguf-worker-onnx` in `variant_check.rs`.
   - Note: the separate `voxtype info variants` `AVX2=false` recommendation bug on `aarch64` is already covered by open upstream PR `peteonrails/voxtype#931` (replaying `#765`) and must not be duplicated.

2. **`Worker::drop` sends immediate `SIGKILL` without closing worker `stdin` (`src/transcribe/gguf_subprocess.rs`):**
   - `voxtype-gguf-worker` already implements clean EOF teardown when `stdin` closes (`crates/gguf-worker/src/main.rs:170`), but `impl Drop for Worker` in `src/transcribe/gguf_subprocess.rs` called `self.child.kill()` immediately before `stdin` was dropped.
   - On SM8550 mainline Linux (`C039`), sending `SIGKILL` while CDSP DMA-BUF mappings are active leaks `compute-cb@1` IOVA space until reboot (reproduced live on run 4 after 3 consecutive `voxtype transcribe` CLI invocations).
   - Fixed in `4a0acd36` (`TechLuddite/voxtype#1`) by closing `stdin` first, waiting up to `2 s` via `try_wait()` for clean EOF teardown, and falling back to `SIGKILL` only if the worker wedges (`17/17` `gguf_subprocess` unit tests pass, including `worker_drop_closes_stdin_for_clean_eof_shutdown_before_sigkill`). This fix benefits all GPU/NPU backends and is a clean standalone upstream PR candidate.

3. **Qualcomm Hexagon v73 CDSP NPU offload (`feat/hexagon-npu`):**
   - Unmodified `handy-computer/transcribe.cpp` (`0.5.2` and `0.6.0`, `ggml 1.1.0`, matching open upstream PR `peteonrails/voxtype#1188` at `0.5.2`) cross-compiled cleanly for `aarch64` Linux with `-DGGML_HEXAGON=ON` using `ghcr.io/snapdragon-toolchain/arm64-linux:v0.8`, producing `libtranscribe.a`, `libggml-hexagon.a`, `libggml-htp-v73.so`, and `transcribe-link.json` with zero hard link dependency on `libcdsprpc.so` (loaded via `dlopen`).
   - Verified on `odin2` hardware (2026-12-10) on both `transcribe-cli 0.6.0` and end-to-end `voxtype 1.3.2` + `voxtype-gguf-worker` (`transcribe.cpp 0.5.2`, `LD_LIBRARY_PATH=$HOME/.local/fastrpc/lib`, `ADSP_LIBRARY_PATH` including `libggml-htp-v73.so`, `GGML_HEXAGON_HOSTBUF=0`):
     - `14.889 s` live speech WAV (`transcribe-cli`): `parakeet-ultra-Q8_0.gguf` on `HTP0` ran in **`382.1 ms` (`39x` RT, `262.6 ms` load)** and `parakeet-ultra-Q4_K_M.gguf` in **`387.8 ms` (`38x` RT, `148.9 ms` load)** vs `2,023.5 ms` (`7x` RT) on 5-core GGUF CPU and `750 ms` (`19.9x` RT, `2,300 ms` load) on stock ONNX CPU.
     - End-to-end `voxtype 1.3.2` + Hexagon `voxtype-gguf-worker` (`parakeet-ultra-Q8_0.gguf`): `jfk.wav` (`11.00 s`) in `0.42 s` (`26.2x` RT), `fleurs-en.wav` (`10.56 s`) in `0.43 s` (`24.6x` RT), and long-form `dots.wav` (`35.33 s`) in `1.19 s` (`1.85 s` wall vs `3.44 s` wall on stock ONNX CPU). Live `voxtype.service` loads resident on `HTP0` in `0.20 s`.
     - Sustained battery power and thermals (`qcom-battmgr-bat` `|I * V|` at `4 Hz`, `Discharging`, `Performance` `2,956 MHz`, `14.89 s` clip): `HTP0` drew `9.90 W` (`+6.04 W` above `3.86 W` idle, `367.3 ms`/clip = **`3.64 J`/clip**, `cpu7 56.3°C`, `cdsp0 46.3°C`) vs `12.74 W` (`+8.88 W`, `2,178 ms`/clip = `27.75 J`/clip, `cpu7 74.1°C`) on 5-core GGUF CPU (`7.6x` less total energy, `17.8°C` cooler CPU) and `9.64 W` (`7.23 J`/clip, `cpu7 62.6°C`) on stock ONNX CPU (`~2.0x` less energy).
     - `705.8 MiB` of model weights and `64.3 MB` of compute buffers offloaded to `HTP0` (`2.3 MB` left on CPU), within the SM8550 3 GiB `opt_vmem` / 4 GiB CDSP IOVA limit ([C039](039-kernel-sm8550-fastrpc-iova-limit.md)).
   - Prototype wiring (`"hexagon"` backend in CLI/config/TUI, CDSP device detection in `setup npu` / `info variants`, `HTP*` selection with `..ModelOptions::default()` in `voxtype-gguf-worker`, graceful EOF worker shutdown, and `cmake/arm64-linux-hexagon-toolchain.cmake`) is on [TechLuddite/voxtype#1](https://github.com/TechLuddite/voxtype/pull/1) (`feat/hexagon-npu`, `4a0acd36`, `2,915` lib + `17` `gguf_subprocess` + `27` worker tests pass). Wait for upstream `peteonrails/voxtype#1188` (`transcribe-cpp 0.5.2+`) before rebasing and submitting Hexagon support upstream.

## Upstream check, 2026-12-23

Confirmed on `peteonrails/voxtype` `dev` (`2b5eca094089`) and `rc/1.4.0` (`0d81800abf38`, +426 commits ahead of `dev`):

- [PR #1228](https://github.com/peteonrails/voxtype/pull/1228) (EOF worker shutdown) and [Draft PR #1250](https://github.com/peteonrails/voxtype/pull/1250) (Hexagon NPU) remain `OPEN` and `MERGEABLE` against `dev` with zero comments. Upstream `#1188` (`transcribe.cpp 0.5.2`) remains `OPEN` with a comment (`2026-12-10`) noting GigaAM v4 load breakage on `0.5.2`.
- **Architecture shift on `rc/1.4.0`:** Upstream merged `native-engine` (`voxasr`, `fbcc9d205` and `057960a57`), which handles GGUF models in-process by default and puts `voxtype-gguf-worker` behind `VOXTYPE_RUNTIME=legacy`. `rc/1.4.0` still carries `src/transcribe/gguf_subprocess.rs` and `Dockerfile.aarch64-onnx` line 101 still ships a CPU-only worker (`aarch64 has no Vulkan worker`). Re-evaluate both `#1228` and staged `feat/aarch64-vulkan-gguf-worker` (`f2868c8c`) against `rc/1.4.0`'s `native-engine` path before investing further work in the legacy worker path.

## Upstream update, 2026-12-25 and fork sync, 2026-12-26

- **Split PR 1 ([peteonrails/voxtype#1228](https://github.com/peteonrails/voxtype/pull/1228), EOF worker shutdown) landed in Voxtype `v1.4.1`:** Pete Jackson pulled the fix into `v1.4.1` via [PR #1253](https://github.com/peteonrails/voxtype/pull/1253) (merged `2026-12-25T22:10:34Z`) and closed `#1228` at `2026-12-25T22:31:03Z`.
- **`#1188` (`transcribe.cpp 0.5.2`) and `#1149` (shipped `luddite` Quickshell OSD style) also landed in `v1.4.1`.** Upstream `v1.4.0` / `v1.4.1` defaults GGUF inference to the plain-Rust `voxasr` (`native-engine`) backend while retaining `VOXTYPE_RUNTIME=legacy` + `VOXTYPE_GGUF_WORKER` (and `Dockerfile.aarch64-onnx` still builds `parakeet-gguf` + `voxtype-gguf-worker` + `voxtype-osd-quickshell`).
- **Fork sync (`2026-12-26`):** `TechLuddite/voxtype` `dev` fast-forwarded to upstream `00e4b50a` (with tag `v1.4.1` pushed). All NPU/Vulkan branches (`feat/hexagon-npu`, `feat/hexagon-npu-upstream`, `feat/aarch64-vulkan-gguf-worker`) remain preserved untouched, paused before any NPU porting to `voxasr`.
- **Portal live upgrade (`2026-12-26`):** Upgraded `odin2` to PGP-verified `voxtype-bin 1.4.1-1` (Snapper `#4`), added `VOXTYPE_RUNTIME=legacy` to `hexagon.conf` (keeping the 40x Hexagon `HTP0` worker resident in `0.20 s`), switched to built-in Quickshell `luddite` OSD (disabling `io.github.techluddite.voice-osd`), and wired Omavoice STT to Voxtype `[api]` via `odin-voice-stt-proxy.service` (`--mask-cpu-stt`, cutting `voice-lite` RAM from `2.155 GB` to `447.9 MB`; `3.30 s` synthetic Kokoro WAV transcribed on `HTP0` in `0.25 s`). Restoring native Hexagon NPU without `VOXTYPE_RUNTIME=legacy` / `transcribe.cpp` remains paused for future `peteonrails/voxasr` work.
