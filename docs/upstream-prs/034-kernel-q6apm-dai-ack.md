# C034: q6apm-dai playback DSP wedge after a stream stop

Target: Linux ASoC Qualcomm (`sound/soc/qcom/qdsp6/q6apm-dai.c`).
Status: Draft. Not yet submitted upstream. Fork `TechLuddite/linux` branch
`portal/v7.4-rc1-q6apm-ack`, head `529a84ea8da99535a191157d8987591d67affbd3`,
base Linux v7.4-rc1 `6628e7d4c6b2`, drafted 2026-11-09. Author Perry Dale. The
same commit is the head of `portal/v7.4-rc1-clean`, so Portal kernel builds carry
it.

## Patch

"ASoC: qcom: q6apm-dai: do not queue playback buffers outside a running graph",
`Fixes: cab45ab95ce7`, Cc stable. One file, `sound/soc/qcom/qdsp6/q6apm-dai.c`.

## Problem

`q6apm_dai_ack` queues buffers to the DSP with no stream state check.
TRIGGER_STOP resets `queue_ptr`, but ALSA keeps `appl_ptr` until the next
prepare. After a drop, one more `appl_ptr` update makes the driver write the
whole gap to the DSP. glink returns -EBUSY and the DSP stops answering, so all
audio on the device stays silent until reboot. Games running under Proton that
pause and restart streams trigger it.

## Fix

Queue only while the graph is running, cap one ack at `runtime->periods` writes,
and reset `queue_ptr` in prepare.

## Checks

A direct ioctl reproducer wedged the unpatched module and did not wedge the
patched one. The patched module was installed on the Portal on 2026-11-09. A
game session with repeated pauses and restarts kept sound working, confirmed on
the device.

## Open

- Search the mailing list archives for an existing fix.
- Whether to drop the reset in trigger stop now that prepare resets `queue_ptr`.
