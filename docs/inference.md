# Local AI inference on the AYN Odin 2 Portal

Measured local LLM inference capabilities, build configuration, and runtime
integration on the AYN Odin 2 Portal (Qualcomm SM8550 / QCS8550, 15.1 GiB
LPDDR5X unified RAM, Adreno 740 GPU, Hexagon v73 CDSP).

See [native/inference/README.md](../native/inference/README.md) for the
`odin-llama-router.service` build and installation procedure.

## Hardware and software baseline

Measured on 2026-12-06 and 2026-12-07 on the reference Portal:

- CPU: Qualcomm SM8550 8-core ARMv9 (`1x Cortex-X3` at 2.96 GHz, `2x A715` and
  `2x A710` at 2.80 GHz on `cpu3-7`, `3x A510` at 2.02 GHz on `cpu0-2`), ISA
  features `asimddp`, `i8mm`, `fphp`, `asimdhp`, `asimdfhm`.
- GPU: Adreno 740 on Mesa `26.3.1-arch1.3` Turnip Vulkan `1.4.363` (11.36 GiB
  unified heap, 4 GiB max allocation and buffer size, `fp16=1`, `int dot=1`,
  `warp size=128`, `shared memory=32 KiB`).
- NPU: Hexagon v73 CDSP (`/dev/fastrpc-cdsp`, `remoteproc1` running
  `qcom/sm8550/ayntec/cdsp.mbn`, `CDSP.HT.2.8-00906-KAILUA-1`, 8 IOMMU compute
  context banks, `UNSIGNED_PD_SUPPORT=1`, 8 MiB VTCM SRAM, 4x 128B HVX, HMX).
- OS and kernel: `omarchy-dev 4.6.0.r8961.ga31cf3f-1`, mainline
  `7.4.0-rc4-npu-ll-portal-clean+` (built from `portal/v7.4-rc4-clean-q6apm-v8-fan`
  `901f3ffb03ec`, `/boot/KERNEL` `5b444e0a…`, `CONFIG_DMABUF_HEAPS=y`,
  `CONFIG_DMABUF_HEAPS_SYSTEM=y`, `CONFIG_DMABUF_HEAPS_CMA=y`,
  `CONFIG_CMA_SIZE_MBYTES=128`, 8 GiB `zstd` zram swap via
  `odin-zram-swap.service`, and `70-qualcomm-hexagon-npu.rules`),
  `odin2-portal-hardware` `fan_owner: "helper"`, `fan_mode: max` (PWM 255,
  ~6370 to 6397 RPM), CPU policies on `performance`.
- Native inference build: `ggml-org/llama.cpp` at `bfc7585f888b552474a0e9a5a5be441ed2b378e4`
  compiled natively on the Portal with `-DGGML_VULKAN=ON`,
  `-DGGML_CPU_KLEIDIAI=ON`, `-DGGML_NATIVE=OFF`, and
  `-DGGML_CPU_ARM_ARCH=armv8.2-a+fp16+fp16fml+dotprod+i8mm`.

## Packaged ARM64 runtime limits

All three packaged local AI stacks checked on 2026-12-06 lack Qualcomm Turnip
Vulkan acceleration on ARM64 Linux:

- `lm-studio 0.4.26-4`: bundles `llama.cpp-linux-arm64@2.86.1` with CPU-only
  `libggml-cpu.so`. Its `backend-manifest.json` couples `llama-server` to
  proprietary N-API libraries (`llm_engine.node` and
  `liblmstudio_bindings.node`), so swapping in a stock Turnip binary is not a
  clean path.
- `ollama 0.40.3` (installed) and `0.40.19-1` (`omarchy` edge `aarch64`):
  CPU-only on Snapdragon/Adreno ARM64 Linux.
- `omarchy-local-ai` (`0.22.0-1` stable, `0.24.0-1` edge): `agent_local.py` has
  no Qualcomm or Turnip DRM detector, ships x86 AMD/Intel Vulkan containers and
  ARM64 NVIDIA GB10/N1x CUDA containers only, and lists no text recipes sized
  for 15 GiB RAM. `omarchy-mlx` and `omarchy-mlx-vulkan` target Apple Silicon.

## Progression across baselines (`gemma-4-E4B-it-Q4_K_M.gguf`)

End-to-end API measurements using identical prompts (`short_gen`: 48 prompt
tokens, 160 generated tokens; `prefill_512`: 2019 prompt tokens, 96 generated
tokens), `temperature=0`, `seed=42`, `-c 4096 --parallel 1`.

| Runtime and configuration | `short_gen` wall / gen | `prefill_512` wall | 2019-tok TTFT / pp | Peak CPU / GPU / Fan |
| --- | --- | --- | --- | --- |
| LM Studio r8308 (PWM 175 cap) | 32.82 s / 5.32 tok/s | 163.13 s | 142.23 s (14.19 pp) | 98.7 C / 65.4 C / 6328 RPM |
| LM Studio 4.6 (PWM 175 cap) | 33.22 s / 5.24 tok/s | 164.88 s | 144.32 s (13.99 pp) | 97.9 C / 64.6 C / 5873 RPM |
| LM Studio 4.6 + `H8` Max (PWM 255) | 31.45 s / 5.53 tok/s | 155.40 s | 135.40 s (14.91 pp) | 98.7 C / 60.6 C / 6392 RPM |
| Native `llama-server` Hybrid (`-ngl 0 -fa on -t 5`, `cpu3-7`) | 17.22 s / 9.87 tok/s | 29.64 s | 17.56 s (114.56 pp) | 95.9 C / 65.8 C / 6388 RPM |
| Native `llama-server` Turnip Vulkan (`-ngl 99 -fa on -t 5`, `cpu3-7`) | 22.04 s / 7.56 tok/s | 29.98 s | 16.89 s (119.13 pp) | 87.6 C / 67.7 C / 6388 RPM |

Native `llama-server` reduces 2019-token end-to-end wall time from 155.40 s in
LM Studio to 29.64 s (5.24x faster) and keeps peak CPU temperature 11.1 C
cooler in pure Turnip Vulkan mode.

## Model and backend benchmark matrix (`llama-bench`)

Measured with native `llama-bench` (`bfc7585f888b`, Turnip Vulkan 1.4.363 +
KleidiAI, zero Adreno GPU faults in `dmesg`):

| Model | Size / Active | Pure CPU (`-dev none -t 5`, `cpu3-7`) | Hybrid (`-ngl 0 -fa 1 -t 5`, `cpu3-7`) | Turnip Vulkan (`-ngl 99 -fa 1 -t 5`) |
| --- | --- | --- | --- | --- |
| `gemma-4-E4B-it` (`Q4_K_M`) | 4.95 GiB / 7.52B (PLE) | 51.75 pp / 10.12 tg | 126.63 pp / 10.21 tg | 133.62 pp / 7.63 tg |
| `Nemotron-3.5-Bolt-E4B` (`Q4_K_M`) | 5.74 GiB / 7.52B | n/a | 126.01 pp / 9.57 tg | 133.46 pp / 7.64 tg |
| `Bonsai-27B` (`Q1_0`) | 3.53 GiB / 26.9B | n/a | 7.11 pp256 / 1.22 tg64 | 7.17 pp256 / 2.43 tg64 |
| `Qwen3.5-4B` (`Q4_0`, `rpk=1`) | 2.40 GiB / 4.21B | 48.17 pp / 11.70 tg | 108.79 pp / 8.52 tg | 113.75 pp / 7.38 tg |
| `Qwen3.5-4B` (`Q4_K_M`, `rpk=1`) | 2.54 GiB / 4.21B | 37.73 pp / 10.28 tg | 81.12 pp / 9.06 tg | 83.49 pp / 8.08 tg |
| `LFM2.5-8B-A1B` (`Q4_0`) | 4.50 GiB / 8.47B (1.5B act) | 75.15 pp / 31.22 tg | 193.94 pp / 22.41 tg | 211.82 pp / 16.59 tg |
| `granite-4.0-h-tiny` (`Q4_0`) | 3.69 GiB / 6.94B (1B act) | 84.32 pp / 27.27 tg | 162.89 pp / 16.81 tg | 209.15 pp / 11.51 tg |
| `Inkling-2-Mini-GSQ-RCO` (`IQ2_S`) | 8.35 GiB / 26.07B looped MoE | 8.88 pp / 6.05 tg | 11.42 pp / 5.36 tg | 11.89 pp / 3.48 tg |
| `Qwen4-35B-A3B` (`UD-IQ1_S`, `--lazy-mode on`) | 9.08 GiB active + 10.73 GiB Engram / 56.38B (3B act) | 18.75 pp / 9.66 tg | 35.49 pp / 8.40 tg | 36.10 pp / 6.38 tg |

End-to-end `llama-server` on `LFM2.5-8B-A1B-Q4_0.gguf` (40p / 160g short gen,
1675p / 96g long prefill):

| `LFM2.5-8B-A1B-Q4_0` mode | `short_gen` wall / gen | `prefill_512` wall / pp | Peak CPU / GPU |
| --- | --- | --- | --- |
| Pure CPU (`-dev none -t 5`, `cpu3-7`) | 5.73 s / 30.50 tok/s (0.51 s TTFT) | 26.05 s / 74.39 pp (26.87 tg) | 96.7 C / 61.8 C |
| Hybrid (`-ngl 0 -fa on -t 5`, `cpu3-7`) | 8.38 s / 22.65 tok/s | 14.60 s / 167.78 pp (20.58 tg) | 95.9 C / 66.2 C |
| Turnip Vulkan (`-ngl 99 -fa on -t 5`) | 10.78 s / 16.57 tok/s | 14.86 s / 185.35 pp (16.34 tg) | 78.9 C / 63.0 C |

## Architectural findings and dead ends

- **Big.LITTLE core pinning is mandatory on SM8550.** Running 8 threads across
  all cores (including `cpu0-2` Cortex-A510) cut `gemma-4-E4B` decode from
  10.12 tok/s (`taskset -c 3-7 -t 5`) to 4.28 tok/s (2.36x regression from
  thread barrier stalls). Thread scaling on `cpu3-7` was monotonic: 3 threads
  7.91, 4 threads 8.98, 5 threads 9.68 to 10.21 tok/s.
- **Compiler `-mcpu=native` trap with GCC 16.** On heterogeneous SM8550 cores,
  `-DGGML_NATIVE=ON` failed the `HAVE_DOTPROD`, `HAVE_MATMUL_INT8` (`i8mm`),
  and `HAVE_FP16_VECTOR_ARITHMETIC` CMake probes. Explicit
  `-DGGML_NATIVE=OFF -DGGML_CPU_ARM_ARCH=armv8.2-a+fp16+fp16fml+dotprod+i8mm`
  enabled all three SIMD paths and Arm KleidiAI microkernels.
- **`Q4_0` KleidiAI repacking vs `Q4_K_M`.** On `Qwen3.5-4B Q4_0` pure CPU,
  `--repack 1` vs `0` improved `pp512` by 2.19x (21.98 to 48.17 tok/s) and
  `tg128` by 22.5% (9.55 to 11.70 tok/s). `Q4_0` also led `Q4_K_M` on Turnip
  Vulkan prefill by 36% (113.75 vs 83.49 tok/s). Note that enabling Vulkan at
  `-ngl 0` leaves `Q4_0` unpacked for GPU `op_offload`, lowering CPU decode
  compared to `-dev none` (for example `LFM2.5-8B-A1B` 31.22 vs 22.41 tok/s).
  For `Q4_0` models, pick pure CPU (`-dev none`) for maximum decode speed or
  pure Turnip Vulkan (`-ngl 99`) for long-context prefill and cooler CPU
  temperatures.
- **Bandwidth vs compute crossover.** Five pinned big ARMv9 cores saturate
  LPDDR5X read bandwidth faster than Adreno 740 Turnip on batch-1 `Q4_0` and
  `Q4_K_M` decode, while Turnip Vulkan wins compute-bound prefill by 2.2x to
  2.8x and 1-bit unpacking decode (`Bonsai-27B-Q1_0`) by 2.0x while lowering
  peak CPU temperature by 11 to 18 C.
- **Ruled out: GPU devfreq governor lock.** Locking `3d00000.gpu` to
  `performance` (680 MHz) produced identical throughput to `simple_ondemand` on
  both `gemma-4-E4B` (133.52 vs 133.45 pp, 7.62 vs 7.59 tg) and `Bonsai-27B`
  (7.17 pp, 2.43 tg).
- **Ruled out: partial GPU layer offload.** Testing `-ngl 10`, `20`, and `30`
  on `gemma-4-E4B` landed strictly between `-ngl 0` (best decode) and `-ngl 99`
  (best prefill and thermals).
- **Ruled out: MoE speculative drafting on bandwidth-bound ARM64.** Adding
  `dspark-Inkling-2-Mini-Q8_0.gguf` (`--spec-type draft-dspark`) to
  `Inkling-2-Mini-GSQ-RCO-IQ2_S` reduced pure CPU generation from 6.3 to
  5.0 tok/s, and enabling embedded `--spec-type draft-mtp` on
  `Qwen4-35B-A3B-UD-IQ1_S` Hybrid reduced generation from 8.40 to 7.0 tok/s
  because multi-token verification reads additional routed experts per step.

## Native router service (`odin-llama-router.service`)

`native/inference/install-llama-router.py` installs `odin-llama-router.service`
as a `systemd --user` service bound to `127.0.0.1:8088` with `CPUAffinity=3-7`,
`Nice=10`, `--models-max 1`, `--sleep-idle-seconds 300`, `--offline`, and
`--no-webui`. Each local model gets a Portal-tuned preset in
`~/.config/odin-inference/models.ini`, and `install-llama-router.py` registers
an `odin-local` provider in `~/.pi/agent/models.json` (preserving existing
providers such as `odin-desktop`) so `pi` can load any preset on demand.

Verified live on 2026-12-07 on the reference Portal (12 presets from 7 GGUFs):

- `lfm2.5-8b-a1b` (pure CPU KleidiAI): 5.23 s wall including cold load,
  77.84 tok/s pp, 29.76 tok/s tg, router and worker both pinned to `3-7`.
- `gemma-4-e4b-vk` (headless Turnip Vulkan under `systemd --user`): 18.15 s
  wall including model swap and cold load, 7.52 tok/s tg, router and worker
  both pinned to `3-7`, `loaded_after_swap=['gemma-4-e4b-vk']`.
- `qwen4-35b-a3b` -> `inkling-2-mini` swap (16 presets across 9 GGUFs,
  `odin-local` registered in `~/.pi/agent/models.json` alongside existing
  `odin-desktop` entries and verified in `pi --list-models`): `qwen4-35b-a3b`
  17.25 s wall including cold load (8.12 tok/s tg, pinned `3-7`), swapped
  cleanly to `inkling-2-mini` in 24.85 s wall (4.71 tok/s tg, pinned `3-7`,
  `loaded_after_swap=['inkling-2-mini']`).

## Qualcomm Hexagon v73 CDSP NPU status

Verified live on 2026-12-07 on the reference Portal (`7.4.0-rc4-npu-ll-portal-clean+`):

1. **Hardware and firmware confirmed.** Probing `/dev/fastrpc-cdsp` via
   `FASTRPC_IOCTL_GET_DSP_INFO` confirmed that `remoteproc1`
   (`qcom/sm8550/ayntec/cdsp.mbn`, `CDSP.HT.2.8-00906-KAILUA-1`, 8 IOMMU
   compute context banks) exposes Hexagon v73 (`0x1008c73`),
   `UNSIGNED_PD_SUPPORT=1`, 8 MiB VTCM SRAM, 4x 128B HVX, and HMX
   (`depth=1, spatial=3`).
2. **Matching unsigned shell present on internal UFS.** The intact Android
   `dsp_a` ext4 partition (`/dev/disk/by-partlabel/dsp_a`) contains
   `cdsp/fastrpc_shell_unsigned_3` (1,249,368 bytes) built from the exact
   matching DSP image (`CDSP.HT.2.8-00906-KAILUA-1_20240104_214203`), readable
   read-only via `debugfs` without mounting `dsp_a` or unpacking an external
   backup. Never commit any file extracted from `dsp_a` to Git.
3. **Kernel DMA-BUF heaps, CMA, udev ACL, and zram enabled.** Rebuilding
   `7.4.0-rc4-npu-ll-portal-clean+` with `CONFIG_DMABUF_HEAPS=y`,
   `CONFIG_DMABUF_HEAPS_SYSTEM=y`, `CONFIG_DMABUF_HEAPS_CMA=y`, and
   `CONFIG_CMA_SIZE_MBYTES=128`, together with
   `native/kernel/70-qualcomm-hexagon-npu.rules` (`uaccess` on
   `/dev/fastrpc-cdsp` and `/dev/dma_heap/system`, matching
   `omacom/omarchy#21464`) and `odin-zram-swap.service` (8 GiB `zstd` zram
   swap), enabled unprivileged desktop-user `rpcmem_alloc` and full-model
   `ggml-hexagon` offload. `fastrpc-healthcheck` reports
   `System heap -> available`, and `fastrpc_test -d 3 -U 1 -t linux` passes
   3 of 3 tests (`libcalculator.so`, `libmultithreading.so`, and
   `libhap_example.so` including `HAP_perf`) as the desktop user. Accepted
   tradeoff: `70-qualcomm-hexagon-npu.rules` grants the active local seat user
   access to load unsigned CDSP code and allocate system-heap DMA-BUFs.
4. **Full-model Hexagon v73 `HTP0` benchmark results (`Qwen3.5-4B-Q4_0.gguf`).**
   Cross-compiled `ggml-org/llama.cpp` (`bfc7585f888b`) with
   `ghcr.io/snapdragon-toolchain/arm64-linux:v0.8` (`libggml-hexagon.so` +
   `libggml-htp-v73.so`) and `qualcomm/fastrpc` (`cee3789f0dad`), running as
   the unprivileged desktop user with `GGML_HEXAGON_HOSTBUF=0`:

   | Backend (`Qwen3.5-4B Q4_0`, `cpu3-7`, `-t 5`) | `pp512` | `pp1024` | `tg128` | Peak CPU / GPU / NPU |
   | --- | ---: | ---: | ---: | --- |
   | Pure CPU KleidiAI (`-dev none`) | 48.17 tok/s | n/a | 11.70 tok/s | n/a |
   | Adreno 740 Turnip Vulkan (`-ngl 99 -fa 1`) | 113.75 tok/s | n/a | 7.38 tok/s | n/a |
   | Hexagon v73 `HTP0` (`-ngl 99 -fa 1 -b 512 -ub 256`) | **1109.99 to 1117.77 tok/s** | **1106.78 tok/s** | **15.96 to 16.49 tok/s** | **73.7 to 80.0 C / 54.7 to 56.3 C / 55.5 to 57.0 C** |
   | Hexagon v73 `HTP0` (`-ngl 99 -fa 1 -b 2048 -ub 512`) | **1346.74 tok/s** | n/a | **16.39 tok/s** | n/a |

   Hexagon v73 `HTP0` beats Adreno 740 Turnip Vulkan by **9.8x to 11.8x** on
   prompt prefill and **2.2x** on decode, and beats 5-big-core KleidiAI CPU by
   **23x to 28x** on prompt prefill and **1.4x** on decode while keeping the
   NSP die at **55.5 to 57.0 C**. Coherent single-turn `llama-cli` generation
   on `HTP0` (`-c 1024 -b 512 -ub 256`) ran at 16.0 tok/s with clean exit 0,
   and immediate back-to-back runs reused `compute-cb@1` with zero IOVA leak.
5. **32-bit FastRPC IOVA ceiling and mainline `fastrpc.c` abort-path leak.**
   On SM8550, mainline `drivers/misc/fastrpc.c` uses `default_soc_data`
   (`dma_addr_bits_cdsp = 32`), capping each `compute-cb@N` context bank to a
   4 GiB IOVA window. Keeping `GGML_HEXAGON_HOSTBUF=0` and bounded batch sizes
   (`-b 512 -ub 256`) keeps `Qwen3.5-4B Q4_0` comfortably inside 4 GiB IOVA.
   If a process exceeds 4 GiB IOVA and terminates via `SIGABRT` mid-session
   (with `-ERESTARTSYS` / `-512` on invoke teardown), the affected
   `compute-cb@N` context bank retains leaked IOVA mappings until reboot
   (suspected `fastrpc_device_release()` teardown path, pending minimal
   reproducer); clean process exits release all IOVA mappings cleanly. Larger 4.5 to 5 GiB models (`LFM2.5-8B-A1B`,
   `gemma-4-E4B`) require either partial offload or widening
   `dma_addr_bits_cdsp` past 32 bits if supported by the SM8550 CDSP firmware.

## Upstream `omarchy-local-ai` status (`C037` and `C040`)

Checked and submitted on 2026-12-08 against `omacom/omarchy-local-ai` `master`
(`7026cdfbdb21`):

- Upstream `omacom/omarchy#17977` ([C029](upstream-prs/029-qualcomm-platform-needs-uefi.md))
  and `omacom/omarchy#21464` (Hexagon NPU udev rule) are merged. Because
  `#17977` intentionally classifies non-UEFI device-tree Qualcomm devices as
  `aarch64`, the Portal prints `aarch64` from `omarchy-hw-platform`.
- Open `omacom/omarchy-local-ai` PR #203 adds `qualcomm_gpus()` for Snapdragon
  X2 Elite (`qcom,glymur`) but gates on `platform == "aarch64-qualcomm"`,
  reports 100% of RAM instead of Turnip's 75% Vulkan device-local heap, does
  not reject a missing `msm` render node, and received an `omarchybot` hold on
  2026-12-08 because adding `48` to `RAM_CLASSES` broke video recommendations
  on 48 GB Strix Point machines.
- **Stage 1 image PR ([omacom/omarchy-local-ai#232](https://github.com/omacom/omarchy-local-ai/pull/232), [C040](upstream-prs/040-omarchy-local-ai-llamacpp-turnip-image.md)):**
  Adds a self-contained `images/llamacpp-turnip/Containerfile` (`llama.cpp`
  `v1.1.1` `1579b025` + KleidiAI + all eight ARMv8/v9 CPU backends + Fedora
  Rawhide Mesa `26.3.1` Turnip `libvulkan_freedreno.so` on `FROM scratch`,
  `113 MB`, `XDG_CACHE_HOME=/tmp`) and its `ubuntu-24.04-arm` workflow entry
  (`TechLuddite/omarchy-local-ai:feat/llamacpp-turnip-image`, `a10556d`,
  Greptile `5/5`, `MERGEABLE`, zero overlap with PR `#203`). Using Mesa
  `26.3.1` inside the container matches Omarchy's host Mesa and avoids the
  [C036](upstream-prs/036-mesa-a740-mixed-version-hang.md) mixed-Mesa Adreno
  740 GPU hang (Ubuntu `26.04`, Debian `sid`, and Fedora `44`/`45` all ship
  pre-`26.3.1` Mesa).
- **Stage 2 Draft PR ([omacom/omarchy-local-ai#233](https://github.com/omacom/omarchy-local-ai/pull/233), [C037](upstream-prs/037-omarchy-local-ai-qualcomm-sm8550.md)):**
  Cross-linked companion Draft PR (`TechLuddite/omarchy-local-ai:feat/qualcomm-turnip-runtime`,
  `9fbecbf` + `e59bee7`, blocked on `#232` publishing the official GHCR digest)
  adds `qualcomm_gpus()` (both `aarch64-qualcomm` and `aarch64`, verified
  `/dev/dri/renderD*` `stat.S_ISCHR()`, 75% Turnip estimate, `RAM_CLASSES`
  unchanged), `runtimes/llamacpp-turnip.toml` (`tmpfs = "/tmp"`,
  `--device Vulkan0`), `recipes/gemma-4-e4b-llamacpp-turnip.toml` (fits 16 GB
  devices within `RESERVE_GIB = 8`), `recipes/qwen4-35b-a3b-llamacpp-turnip.toml`
  (24+ GB Qualcomm devices), `best.toml` (`qualcomm-adreno-740`, `ram_class = 32`),
  and `docs/engine.md`. Both stages are integrated on
  `TechLuddite/omarchy-local-ai:portal-integration` (`186af8d073f7`, fork PRs
  `#1`, `#2`, and `#3`), while `master` stays a clean mirror of upstream.
- **Rootless Podman verification on the Portal (2026-12-08):** Installed
  `podman 6.2.1-1` and `crun 1.31-1` (12 non-protected packages, `crun rootless=true`),
  built `llamacpp-turnip` natively, and verified hardened `--read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges --device /dev/dri/renderD128 --group-add keep-groups`
  execution on `Vulkan0: Turnip Adreno (TM) 740` with zero Adreno hangs or
  faults in `dmesg`:
  - `Qwen3.5-4B-Q4_0`: `/health` 200, API key auth 401/200, `236 ms` `SIGTERM`.
  - `LFM2.5-8B-A1B-Q4_0` (`8K` ctx): `15.46 tok/s` decode (`160` tok), `370 ms` `SIGTERM`.
  - `gemma-4-E4B-it-Q4_K_M` (`32K` ctx, `q8_0` KV): `12.4 s` load, `6.4 GiB`
    model footprint (`6.43 GiB` RAM available), `6.91 tok/s` decode (`160` tok).
  - `Qwen4-35B-A3B-UD-IQ1_S` (`--lazy-mode on`, `32K` ctx, `q8_0` KV): `17.7 s`
    load, `9.4 GiB` GPU heap (`2.99 GiB` RAM available), `5.55 tok/s` decode
    (`160` tok), `721 ms` `SIGTERM`.
  - `./omarchy-local-ai use best` resolved `text: gemma-4-e4b-llamacpp-turnip`
    and `voice: parakeet-kokoro-voice`, and `/usr/lib/podman/quadlet --dryrun --user`
    passed (`rc: 0`). All 691 engine checks and 20 unittest tests pass.

## Local `pi` agent tuning and Hexagon ASR (2026-12-10)

- **`pi` 1.8.0 local model context sizing:** The default `pi` base prompt
  (`28,182` chars, `~12,029` `pi`-estimated tokens) exceeded `8192`-token router
  slots on turn 1 and `16384`-token slots after a skill read on turn 2, while
  `compaction.reserveTokens = 16384` clamped `max_completion_tokens` to `1`.
  Updated `~/.config/odin-inference/models.ini` (`ctx-size = 32768` for Qwen4
  and Inkling 2, `24576` for 4B to 8B models, `cache-type-k/v = q8_0`,
  `threads = 5`), `~/.pi/agent/models.json` (`maxTokensField: "max_tokens"`,
  `thinkingTokenBudgetField: "thinking_budget_tokens"`), and
  `~/.pi/agent/settings.json` (`compaction.modelOverrides` for `odin-local/*`;
  backup in `~/.local/state/pi-local-fix/20261210T084537Z/`). Verified
  `pi -p --model odin-local/lfm2.5-8b-a1b` completes cleanly.
- **CPU-only `inkling-2-mini-cpu` and thread count findings:** Setting
  `threads-batch = 8` on Snapdragon 8 Gen 2 doubled prefill latency on
  `lfm2.5-8b-a1b` (`34 s` to `69.8 s`) due to Cortex-A510 little-core barrier
  stalls; keep `threads = 5`. Running `inkling-2-mini` with `n-gpu-layers = 0`
  without `device = none` at `ctx-size = 32768` still allocated `3.8 GiB` of
  Turnip Vulkan shared RAM (`4.4 GiB` total) and caused swap thrashing; setting
  `device = none` (`inkling-2-mini-cpu`) dropped shared RAM to `456 MiB`
  (`7.6 GiB` free).
- **Hexagon v73 CDSP speech-to-text offload:** Unmodified `transcribe.cpp 0.6.0`
  (`ggml 1.1.0`, `-DGGML_HEXAGON=ON`, `libggml-htp-v73.so`,
  `GGML_HEXAGON_HOSTBUF=0`) transcribed `14.889 s` of live speech in `382.1 ms`
  (`39x` RT) on `parakeet-ultra-Q8_0.gguf` (`7.5x` faster encoder than 5-core
  GGUF CPU and `1.96x` faster than stock `voxtype 1.3.2` ONNX CPU). Full table
  in [dictation.md](dictation.md) and upstream tracking in
  [C042](upstream-prs/042-voxtype-aarch64-vulkan-and-hexagon.md).
