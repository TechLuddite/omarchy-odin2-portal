# C037: Detect Qualcomm SM8550/Adreno 740 Turnip GPUs in `omarchy-local-ai`

Target: [omacom/omarchy-local-ai](https://github.com/omacom/omarchy-local-ai).
Status: `submitted` (draft) on 2026-12-08 as
[omacom/omarchy-local-ai Draft PR #233](https://github.com/omacom/omarchy-local-ai/pull/233),
branch `TechLuddite/omarchy-local-ai:feat/qualcomm-turnip-runtime` (`e59bee7`
linearly on `master` `7026cdfbdb21`, companion to Stage 1
[PR #232](https://github.com/omacom/omarchy-local-ai/pull/232) / [C040](040-omarchy-local-ai-llamacpp-turnip-image.md)).
Also merged into fork `portal-integration` via
[fork PR #1](https://github.com/TechLuddite/omarchy-local-ai/pull/1).
Overlaps with held upstream [PR #203](https://github.com/omacom/omarchy-local-ai/pull/203)
on `agent_local.py` without riding it.

## Problem

On 2026-12-08, `omacom/omarchy-local-ai` (`master` `7026cdfbdb21`, packaged as
`0.24.0-1` on edge) has no Qualcomm GPU detection in `agent_local.py` and no
ARM64 Mesa Turnip `llamacpp` runtime or 15 GiB RAM recipes.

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
4. **Missing DRM render-node guard.** PR #203 still returns a GPU when
   `_qualcomm_render_node` returns `""`, which would emit an empty `AddDevice=`
   line for `devices = ["render"]`.

## Upstream check, 2026-12-08

- Upstream `master` advanced to `7026cdfbdb21` (merged PR #221).
- On 2026-12-08, `omarchybot` posted **Recommend: Hold** on PR #203 for three
  reasons: adding `48` to `RAM_CLASSES` broke video recommendations on 48 GB
  Strix Point machines because `best.toml` has no `48` entry, returning a GPU
  with an empty render node risks an empty `AddDevice=` line, and GPU detection
  without a runtime/recipe fits better alongside the first runtime that uses it
  (citing Apple Silicon PR #49 and newly opened PR #230).
- In response to that review, `portal/qualcomm-sm8550-turnip` was rebased onto
  `7026cdfbdb21` as `c1603cc` and **reverted the `RAM_CLASSES` addition** so
  existing `best.toml` selections on 16 GB and 48 GB machines remain intact.
  The live `msm`/`msm_dpu` DRM render-node check was already in place.

## Fork branch change (`TechLuddite/omarchy-local-ai`, `portal/qualcomm-sm8550-turnip`, `6492b8e`)

Two files in `omarchy-local-ai`:

- `agent_local.py`:
  - Add `"qualcomm"` to `VENDORS`, `QUALCOMM_MEMORY_SHARE = 0.75` (estimated
    Turnip default heuristic above 4 GiB), and `QUALCOMM_SOC_FAMILIES`
    (`qcom,glymur`, `qcom,sm8550`, `qcom,qcs8550`).
  - Add `qualcomm_gpus(platform, ram_gib, ...)` accepting both
    `aarch64-qualcomm` and `aarch64`, requiring both a matching device-tree
    compatible token and a verified `/dev/dri/renderD*` character device
    (`stat.S_ISCHR`) bound to `msm` or `msm_dpu`, and capping `memory_gib` and
    `max_memory_gib` at `round(ram_gib * 0.75, 2)`.
  - Wire `qualcomm_gpus()` into `machine_profile()` and reject `kfd` in
    `validate_runtime()` for Qualcomm runtimes.
  - Keep `RAM_CLASSES = (32, 64, 96, 128, 192, 256, 512)` unchanged until
    `best.toml` gains matching entries.
- `tests/engine-test.sh`:
  - Add unit tests for non-UEFI SM8550/QCS8550 (`aarch64`, 75% Turnip heap),
    UEFI Snapdragon X2 Elite (`aarch64-qualcomm`, synthetic fixture only,
    untested on X2 Elite hardware), unknown SoCs, missing DRM sysfs, absent
    `/dev/dri` character nodes, non-ARM64 hosts, and runtime device validation.

## Verification, 2026-12-07 and 2026-12-08

- Luddite Scout pre-flight passed on `omacom/omarchy-local-ai` at
  `7e11ee3ef3b551a5d0369d75d3150327906f3d25` (MIT, zero high or critical
  findings).
- On `6492b8e` (merged into `TechLuddite/omarchy-local-ai` `portal-integration`
  via PR #1 on 2026-12-08):
  - `./omarchy-local-ai validate .` passed (37 recipes, 24 runtimes).
  - `./tests/engine-test.sh` passed completely (691 of 691 engine checks and
    20 of 20 `test_mirror_*.py` unit tests, exit 0).
- Running the patched `machine_profile()` read-only on the live Portal on
  2026-12-07 returned `platform = "aarch64"`, `ram_gib = 15.14`,
  `vendor = "qualcomm"`, `family = "qualcomm-adreno-740"`,
  `render_node = "/dev/dri/renderD128"`, `unified = true`, and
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

## Next steps before marking ready

- Stage 1 image PR [omacom/omarchy-local-ai#232](https://github.com/omacom/omarchy-local-ai/pull/232)
  ([C040](040-omarchy-local-ai-llamacpp-turnip-image.md)) is open (`a10556d`,
  Greptile `5/5`, `MERGEABLE`, zero overlap with PR `#203`) and cross-links
  Draft PR `#233`.
- Stage 2 Draft PR [omacom/omarchy-local-ai#233](https://github.com/omacom/omarchy-local-ai/pull/233)
  (`TechLuddite/omarchy-local-ai:feat/qualcomm-turnip-runtime`, `9fbecbf` +
  `e59bee7`) pairs `qualcomm_gpus()` with `runtimes/llamacpp-turnip.toml`,
  `recipes/gemma-4-e4b-llamacpp-turnip.toml` (fits 16 GB devices within
  `RESERVE_GIB = 8`, selected by `use best text` on the live Portal),
  `recipes/qwen4-35b-a3b-llamacpp-turnip.toml` (24+ GB Qualcomm devices),
  `best.toml`, and `docs/engine.md`, passing `validate .`, `691` engine checks,
  `20` unit tests, and real Podman Quadlet `--dryrun` on the Portal.
- Once PR `#232` merges and publishes `ghcr.io/omacom/omarchy-local-ai/llamacpp-turnip@sha256:...`,
  re-pin that digest, replace the WIP review file, re-run full `tools/bench`
  on the Portal, verify `validate . --online`, and mark PR `#233` ready for
  review.

## Upstream check, 2026-12-23

Confirmed on `omacom/omarchy-local-ai` `master` (`44cb429c088c`):

- **Closed unmerged by `dhh` on `2026-12-24T05:22:27Z`:** `dhh` closed [Draft PR #233](https://github.com/omacom/omarchy-local-ai/pull/233) (`077e21e`, also conflicting after 49 upstream commits) along with [PR #232](https://github.com/omacom/omarchy-local-ai/pull/232) ([C040](040-omarchy-local-ai-llamacpp-turnip-image.md)).
- Feedback: measurements came from one gaming handheld with ~50-token prompts, the runtime image was unpublished, and the PR was marked WIP, making it too early to carry in the catalog. `dhh` noted that Snapdragon X2 Elite detection is a good starting point and that a new PR with `tools/bench` results from a Snapdragon X2 Elite laptop would be welcome.
- Keep Qualcomm Turnip integration on fork `TechLuddite/omarchy-local-ai` (`portal-integration`) for Portal use; reopen upstream only if Snapdragon X2 Elite laptop `tools/bench` measurements become available (paired with a pinned-Mesa image per `#232`).
