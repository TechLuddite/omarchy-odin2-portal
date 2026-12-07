# C037: Detect Qualcomm SM8550/Adreno 740 Turnip GPUs and 16 GB RAM class in `omarchy-local-ai`

Target: [omacom/omarchy-local-ai](https://github.com/omacom/omarchy-local-ai).
Status: `prototype`, local branch `portal/qualcomm-sm8550-turnip` at
`dbbe4b217ae2` on top of upstream `master` `7e11ee3ef3b5` (checked 2026-12-07).
Not submitted yet; overlaps with open upstream
[PR #203](https://github.com/omacom/omarchy-local-ai/pull/203)
("Detect Qualcomm Snapdragon X2 Elite (qcom,glymur) and add 48 GB RAM class").

## Problem

On 2026-12-07, `omacom/omarchy-local-ai` (`master` `7e11ee3ef3b5`, packaged as
`0.24.0-1` on edge) has no Qualcomm GPU detection in `agent_local.py`, no 16 GB
RAM class, and no ARM64 Mesa Turnip `llamacpp` runtime or 15 GiB RAM recipes.

Open upstream PR #203 begins Qualcomm detection for Snapdragon X2 Elite
(`qcom,glymur`), with four gaps for SM8550 / Adreno 740 devices such as the
AYN Odin 2 Portal:

1. **Non-UEFI platform gate.** PR #203 returns early whenever
   `platform != "aarch64-qualcomm"`. Because merged upstream
   [omacom/omarchy#17977](https://github.com/omacom/omarchy/pull/17977) ([C029](029-qualcomm-platform-needs-uefi.md))
   intentionally reports non-UEFI device-tree Snapdragon devices (handhelds,
   phones, SBCs) as plain `aarch64`, PR #203 skips every non-UEFI Snapdragon
   device even when its SoC is listed.
2. **SoC family coverage.** PR #203 maps only `qcom,glymur`
   (`qualcomm-x2-elite`), not `qcom,sm8550` or `qcom,qcs8550`
   (`qualcomm-adreno-740`).
3. **Turnip Vulkan heap share.** PR #203 reports `memory_gib = round(ram, 2)`
   (100% of system RAM). Mesa Turnip on `msm` caps the Vulkan device-local heap
   at 75% of RAM (verified live on the Portal: 11.36 GiB on 15.14 GiB LPDDR5X,
   matching `INTEL_MEMORY_SHARE = 0.75`). Reporting 100% of RAM overstates
   addressable GPU memory by 33% on Turnip runtimes.
4. **16 GB RAM class.** PR #203 adds `48` to `RAM_CLASSES`
   (`(32, 48, 64, ...)`), omitting `16`. A 16 GB machine (15.14 GiB `MemTotal`)
   therefore classifies into `32` and would match 32 GB recommendations that
   exceed physical RAM.

## Prototype change (`portal/qualcomm-sm8550-turnip`, `dbbe4b217ae2`)

Two files in `omarchy-local-ai`:

- `agent_local.py`:
  - Add `16` and `48` to `RAM_CLASSES`.
  - Add `"qualcomm"` to `VENDORS`, `QUALCOMM_MEMORY_SHARE = 0.75`, and
    `QUALCOMM_SOC_FAMILIES` (`qcom,glymur`, `qcom,sm8550`, `qcom,qcs8550`).
  - Add `qualcomm_gpus(platform, ram_gib, ...)` accepting both
    `aarch64-qualcomm` and `aarch64`, requiring both a matching device-tree
    compatible token and a live `msm` or `msm_dpu` DRM render node, and capping
    `memory_gib` and `max_memory_gib` at `round(ram_gib * 0.75, 2)`.
  - Wire `qualcomm_gpus()` into `machine_profile()` and reject `kfd` in
    `validate_runtime()` for Qualcomm runtimes.
- `tests/engine-test.sh`:
  - Add unit tests for non-UEFI SM8550/QCS8550 (`aarch64`, 16 GB class, 75%
    Turnip heap), UEFI Snapdragon X2 Elite (`aarch64-qualcomm`, 48 GB class),
    unknown SoCs, missing DRM render nodes, non-ARM64 hosts, and runtime device
    validation.

## Verification, 2026-12-07

- Luddite Scout pre-flight passed on `omacom/omarchy-local-ai` at
  `7e11ee3ef3b551a5d0369d75d3150327906f3d25` (MIT, zero high or critical
  findings).
- `./omarchy-local-ai validate .` passed (37 recipes, 24 runtimes).
- `./tests/engine-test.sh` passed completely (675 of 675 engine checks and
  20 of 20 `test_mirror_*.py` unit tests, exit 0).
- Running the patched `machine_profile()` read-only on the live Portal returned:
  `platform = "aarch64"`, `ram_gib = 15.14`, `ram_class = 16`,
  `vendor = "qualcomm"`, `family = "qualcomm-adreno-740"`,
  `render_node = "/dev/dri/renderD128"`, `unified = true`,
  `memory_gib = 11.36` (matching Mesa 26.3.1 Turnip's reported 11.36 GiB Vulkan
  device-local heap to 0.01 GiB).

## Container runtime caveat before adding a Turnip image

Shipping a containerized Turnip `llamacpp` image (`images/llamacpp-turnip`) for
Adreno 740 carries the mixed-Mesa hang risk documented in
[C036](036-mesa-a740-mixed-version-hang.md) (Mesa issue 16976): sharing an
Adreno 740 (`0x43050a01`) across a host and container whose Mesa releases cross
commit `3283fdb9bf2` (`SP_DBG_ECO_CNTL` in 26.3.1) triggered 11 of 11 GPU hang
recoveries. Any containerized Turnip runtime on Adreno 740 should either pin a
host-matched Mesa release or wait until Mesa issue 16976 is resolved.

## Next steps before submission

- Wait for upstream review direction on PR #203, or comment on PR #203 with the
  non-UEFI `aarch64` finding, the 75% Turnip Vulkan heap share, and the 16 GB
  RAM class once the maintainer reviews this card.
- Follow up separately with ARM64 Turnip + KleidiAI runtime/recipe measurements
  (`LFM2.5-8B-A1B-Q4_0`, `gemma-4-E4B-it-Q4_K_M`, `Qwen3.5-4B-Q4_0`) once
  `podman` is evaluated on the Portal and the C036 Mesa container interaction is
  resolved.
