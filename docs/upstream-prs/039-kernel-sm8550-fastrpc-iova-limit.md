# C039: SM8550 FastRPC 32-bit CDSP IOVA limit and abort-path map leak

Target: Linux Qualcomm FastRPC driver (`drivers/misc/fastrpc.c`).
Status: `research_only`, observed live on the reference Portal running mainline
`7.4.0-rc4-npu-ll-portal-clean+` (2026-12-07). No patch drafted yet.

## Problem

During Hexagon v73 CDSP `HTP0` bring-up (`ggml-hexagon` with `qualcomm/fastrpc`
`cee3789f0dad` and `Qwen3.5-4B-Q4_0.gguf`), two limits in mainline
`drivers/misc/fastrpc.c` appeared:

1. **32-bit CDSP IOVA window on SM8550:** Mainline `drivers/misc/fastrpc.c`
   matches SM8550 through `default_soc_data` (`dma_addr_bits_cdsp = 32`),
   capping each `compute-cb@N` IOMMU context bank at a 4 GiB IOVA window.
   Models above roughly 3.5 to 4 GiB of total FastRPC buffer allocation
   (`LFM2.5-8B-A1B`, `gemma-4-E4B`) hit `-ENOMEM` on `fastrpc_mmap` during full
   model offload.
2. **Abort-path IOVA leak on `compute-cb@N`:** When a FastRPC client overflows
   the 4 GiB IOVA window and terminates via `SIGABRT` mid-session (with
   `-ERESTARTSYS` / `-512` during invoke teardown), the affected `compute-cb@N`
   context bank retains leaked IOVA mappings until reboot (suspected
   `fastrpc_device_release()` teardown path, pending a minimal reproducer).
   Clean exits release all IOVA mappings cleanly.

## Evidence, 2026-12-07

- Confirmed on the reference Portal (`7.4.0-rc4-npu-ll-portal-clean+`,
  `CONFIG_DMABUF_HEAPS=y`, `CONFIG_DMABUF_HEAPS_SYSTEM=y`,
  `CONFIG_DMABUF_HEAPS_CMA=y`, `CONFIG_CMA_SIZE_MBYTES=128`):
  - After a first `SIGABRT` on `compute-cb@1`, a `cbdiag` probe confirmed
    `compute-cb@1` had roughly 3.5 GiB of its 4 GiB IOVA space leaked, while an
    untouched `compute-cb@2` mapped 512 MiB cleanly.
  - After a clean reboot, running `Qwen3.5-4B-Q4_0` with `GGML_HEXAGON_HOSTBUF=0`
    and `-b 512 -ub 256` (and `-b 2048 -ub 512`) exited cleanly (`0`) and
    immediately reused `compute-cb@1` across back-to-back `llama-bench` and
    `llama-cli` runs with zero IOVA leak.

## Upstream check, 2026-12-23

Confirmed on `torvalds/linux` `v7.4` final and `master` (`86d355d34e65`):

- **Abort-path leak (`-ERESTARTSYS`) resolved upstream in Linux `v7.4`:** Commit `28b1f55cba43` ("misc: fastrpc: fix context leak and hang on signal-interrupted invoke", `2026-11-27`, `Cc: stable@kernel.org`, co-developed by Srinivas Kandagatla and Anandu Krishnan E, merged by Greg Kroah-Hartman) along with companion fixes `f116b72023`, `5cb8f2410b`, `e8ac43ce9e`, and `d2aa638ce2` landed in `v7.4` final after the Portal's `v7.4-rc4` kernel build (`2026-11-23`). `fastrpc_device_release()` now drains `fl->interrupted` and frees parked contexts cleanly when DSP teardown succeeds. Re-verify on the Portal when the kernel rebases to `v7.4` final or `v7.5`.
- **32-bit CDSP IOVA limit still open:** `drivers/misc/fastrpc.c` still matches SM8550 through `default_soc_data` (`dma_addr_bits_cdsp = 32`, while `kaanapali_soc_data` uses `34`).

## Next steps

1. Verify `28b1f55cba43` resolves the `SIGABRT` / `-ERESTARTSYS` `compute-cb@1` leak once the Portal moves from `v7.4-rc4` to `v7.4` final or newer.
2. Check whether SM8550 CDSP firmware (`CDSP.HT.2.8-00906-KAILUA-1`) supports wider `dma_addr_bits_cdsp` (>32 bits) in `soc_data` on mainline Linux.
