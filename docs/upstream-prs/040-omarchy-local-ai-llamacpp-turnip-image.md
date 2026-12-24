# C040: Add `llamacpp-turnip` ARM64 Vulkan container image to `omarchy-local-ai`

Target: [omacom/omarchy-local-ai](https://github.com/omacom/omarchy-local-ai).
Status: `submitted` on 2026-12-08 as
[omacom/omarchy-local-ai PR #232](https://github.com/omacom/omarchy-local-ai/pull/232),
head `a10556d` on `TechLuddite/omarchy-local-ai:feat/llamacpp-turnip-image`
(Greptile `5/5` `SUCCESS`, `MERGEABLE`), base `master` at `7026cdfbdb21`.

## Problem

`omacom/omarchy-local-ai` has no ARM64 Mesa Turnip (`vulkan-freedreno`)
`llama.cpp` runtime image for Qualcomm Adreno devices. Its x86 Vulkan image
(`images/llamacpp`) carries AMD RADV and Intel ANV on x86-64 Arch Linux, while
its ARM64 `llamacpp-cuda` image targets NVIDIA GB10/N1x CUDA only.

## Change (`d97c175` + `a10556d`, Stage 1 image pipeline only)

- `images/llamacpp-turnip/Containerfile`: builds official upstream
  `ggml-org/llama.cpp` `v1.1.1` (`1579b02545274244eb159d204218d8dfab37baf0`,
  no patches) on pinned `docker.io/library/fedora@sha256:78bb31de333664aa76c4bf54306791cd294c0bd4fbcfc4346e2286261de544c4`
  (`fedora:rawhide`, shipping Mesa `26.3.1` `mesa-vulkan-drivers` and Vulkan
  loader `1.4.363`, matching Omarchy's host Mesa and avoiding [C036](036-mesa-a740-mixed-version-hang.md))
  with `-DGGML_VULKAN=ON`, `-DGGML_CPU_KLEIDIAI=ON`, `-DGGML_NATIVE=OFF`,
  `-DGGML_BACKEND_DL=ON`, `-DGGML_CPU_ALL_VARIANTS=ON`, and `-DLLAMA_OPENSSL=OFF`.
  Stages stripped binaries, all eight ARMv8/v9 `libggml-cpu-*.so` variants,
  `libggml-vulkan.so`, `libvulkan_freedreno.so`, `freedreno_icd.aarch64.json`,
  `VkLayer_MESA_device_select`, `curl`, `busybox`, exact `ldd` deps, and
  licenses onto `FROM scratch` (`113 MB` uncompressed) with `XDG_CACHE_HOME=/tmp`.
- `.github/workflows/images.yml`: adds `llamacpp-turnip` on `ubuntu-24.04-arm`
  with an offline check verifying `llama-server --version`,
  `freedreno_icd.aarch64.json`, and `libvulkan_freedreno.so`.
- `README.md`: lists `llamacpp-turnip` among built images.

Touches zero files from open PR #203 (`agent_local.py`, `tests/engine-test.sh`).

## Verification, 2026-12-08

- Built natively on the AYN Odin 2 Portal (SM8550, Adreno 740, mainline Linux
  `7.4-rc4`, host Mesa `26.3.1`, rootless Podman `6.2.1` + `crun 1.31`):
  `113 MB` scratch image.
- Offline `--network none --read-only --tmpfs /tmp --cap-drop ALL --security-opt no-new-privileges`
  check passed; `--device /dev/dri/renderD128 --group-add keep-groups`
  enumerated `Vulkan0: Turnip Adreno (TM) 740 (11630 MiB, 10800 MiB free)` with
  zero shader-cache warnings.
- Live hardened server tests on `Vulkan0`:
  - `Qwen3.5-4B-Q4_0.gguf`: `/health` 200, `/v1/models` 401 without/wrong key
    and 200 with `LLAMA_API_KEY`, valid Python completion, clean `SIGTERM` exit
    in `236 ms`.
  - `LFM2.5-8B-A1B-Q4_0.gguf` (`--ctx-size 8192 --flash-attn on`): `/health`
    200, `15.46 tok/s` decode (160 tokens), clean `SIGTERM` exit in `370 ms`.
  - `dmesg` showed zero Adreno GPU hangs, zero translation faults, and zero
    `msm` errors.
- `./omarchy-local-ai validate .` (`37` recipes, `24` runtimes) and
  `./tests/engine-test.sh` (`687` engine checks, `20` unit tests) passed.

## Upstream check, 2026-12-23 (closed unmerged)

Confirmed on `omacom/omarchy-local-ai`:

- **Closed unmerged by `dhh` on `2026-12-24T05:22:29Z`:** `dhh` closed [PR #232](https://github.com/omacom/omarchy-local-ai/pull/232) (`47b8f66`) together with its only consumer [Draft PR #233](https://github.com/omacom/omarchy-local-ai/pull/233) ([C037](037-omarchy-local-ai-qualcomm-sm8550.md)) because Qualcomm hardware support was not measured far enough yet.
- Feedback for any future return with Snapdragon X2 laptop measurements: pin the Mesa version explicitly rather than installing whatever Fedora Rawhide carries on the build date (the image relies on Mesa `26.3.1` compatibility).
- Keep the `llamacpp-turnip` image recipe on `TechLuddite/omarchy-local-ai` for local Portal builds.
