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

## Next steps

1. Build a minimal standalone `fastrpc_mmap` + `SIGABRT` reproducer against
   mainline `drivers/misc/fastrpc.c` and inspect `fastrpc_device_release()` and
   `fastrpc_free_map()` teardown under `-ERESTARTSYS` before drafting a kernel
   patch.
2. Check whether SM8550 CDSP firmware (`CDSP.HT.2.8-00906-KAILUA-1`) supports
   wider `dma_addr_bits_cdsp` (>32 bits) in `soc_data` on mainline Linux.
