# C034: q6apm-dai playback DSP wedge after a stream stop

Target: Linux ASoC Qualcomm (`sound/soc/qcom/qdsp6/q6apm-dai.c`).
Status: Draft. Not yet submitted upstream. The candidate is fork
`TechLuddite/linux` branch `upstream/q6apm-dai-ack-v4`, head `056875d1d`
(same code as v3, tested changelog). v3 is `upstream/q6apm-dai-ack-v3`, head
`e50f5b39f60c5c9e9333d759f30511a49536b7ca`, one commit on Linux v7.4-rc1
`6628e7d4c6b2`, prepared 2026-11-12. It has not been run on hardware. v3
computes the pending frames as a signed value, queues nothing when `queue_ptr`
is ahead of `appl_ptr`, and queues at most one ring of periods per call. It
follows a second-model review of v2 (`upstream/q6apm-dai-ack-v2`, `fd8314867`),
which found that prepare sets the running state before ALSA resets `appl_ptr`
and without the stream lock. Known and left out of this fix: a re-prepare frees
the fragments while the state stays running, which predates the patch. The
first revision is `529a84ea8da99535a191157d8987591d67affbd3` on
`portal/v7.4-rc1-q6apm-ack`, drafted 2026-11-09. That commit is also the head
of `portal/v7.4-rc1-clean`, so it is what the Portal runs. Author Perry Dale.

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

Queue only while the graph is running, and reset `queue_ptr` in prepare. The
first revision also capped one ack at `runtime->periods` writes. v2 removes
that cap. See the readiness audit below.

## Checks

These results are for the first revision, `529a84ea8`. A direct ioctl
reproducer wedged the unpatched module and did not wedge the patched one. The
patched module was installed on the Portal on 2026-11-09. A game session with
repeated pauses and restarts kept sound working, confirmed on the device. v2
has not been built into a module or run on the device.

## Readiness audit, 2026-11-12

This audit is agent-written and has not received human review. The Linux clone is shallow, so the fixed commit,
mainline master and the stable branches were read through GitHub mirrors. The
lore, patchwork and kernel.org Git web pages refused automated access.

- Confirmed by reading the code: the cap in the first revision compares the
  signed `avail_periods` with the unsigned `runtime->periods`. When `queue_ptr`
  is ahead of `appl_ptr`, a negative value converts to a large unsigned one
  and the cap sets it to `periods`, so each ack queues `periods` buffers. The
  audit names `SNDRV_PCM_IOCTL_RESET` as one way to reach that state. The
  reported wedge is blocked by the state guard without the cap.
- Confirmed: the state guard and the prepare reset are correct. Ack runs under
  the stream lock on a nonatomic front end, the pre-start fill still works,
  and capture, push-pull and compress paths are unaffected.
- Confirmed: the first revision placed the disclosure paragraph after the
  `Fixes:` and `Cc: stable` tags and did not say how the fix was tested.
- Confirmed: v2 removes the cap, moves the disclosure above the tags, states
  what was and was not tested, and adds a Cc for the address Srinivas
  Kandagatla used on `cab45ab95ce7`. `checkpatch --strict` reports only the
  missing Signed-off-by, which the maintainer adds, and unknown commit id
  warnings caused by the shallow clone.
- Confirmed: the change applies to v7.4-rc1 and next-20261105. The audit also
  reports that it applies to mainline master of 2026-11-12, 7.2.y and 7.3.y,
  and fails on 7.1.y and older stable branches that carry `cab45ab95ce7`.
  Those need hand backports.
- Likely: no competing fix has been posted. The search covered list subjects
  through archive mirrors, not mail bodies.
- Confirmed: `get_maintainer.pl` output matches the planned recipients.

## Lore check, 2026-11-12

Read by hand through the maintainer's browser on lore.kernel.org. Agent-read, not human reviewed.

- Confirmed: no posted fix for the post-stop wedge. A search for q6apm-dai
  with queue_ptr, ack or appl_ptr since 2026-09-01 returned the "wrap the
  position of a full ring to 0" series and its stable backports, and one RFC.
- Confirmed: Zhang Jiaxi's "[RFC PATCH 0/4] ASoC: qcom: q6apm: correct PCM
  formats and error handling" (2026-10-08, no replies) changes `q6apm_dai_ack`
  to observe a DSP error latch. It addresses failed data receipts, not this
  bug. If it is revised and applied first, this patch needs a textual rebase.

## Open

- Retest on the Portal with `q6apm-dai.ko` built from v3, then update the
  changelog sentence that says this revision has not been run on hardware.
- Check lore by hand for an existing fix, including mail bodies.
- Whether to drop the reset in trigger stop now that prepare resets
  `queue_ptr`. The audit recommends keeping it in this patch for a minimal
  stable diff and asking the q6apm maintainer below the `---` line.

## Refresh, 2026-11-15

Agent-written, not human reviewed.

- Confirmed: `e50f5b39f` cherry-picks cleanly onto v7.4-rc3, `next-20261113`
  and the ASoC tree `for-next` `4e019254b80b`. `q6apm_dai_ack`,
  `q6apm_dai_prepare` and the `queue_ptr` handling are unchanged in all three.
- Confirmed: between v7.4-rc1 and rc3 the sibling driver `q6asm-dai.c` gained
  `prtd->queue_ptr = 0;` in `q6asm_dai_prepare`, with a comment that ALSA
  resets `appl_ptr` on every prepare. This is the same reset this patch adds
  to q6apm and can be cited as precedent.
- Confirmed: no message on lore since 2026-10-09 mentions `q6apm_dai_ack` or
  `queue_ptr` in a q6apm patch. Zhang Jiaxi's RFC has one reply, from Mark
  Brown on 2026-10-09, about threading only.
- Likely, from subjects only: Julius Bairaktaris posted "q6apm-dai: reject
  compress rings larger than the DMA buffer" on 2026-11-11 and Srinivas
  Kandagatla replied on 2026-11-15. If applied it may need a textual rebase
  here.
- Confirmed: checkpatch `--strict` reports only the missing Signed-off-by and
  unknown commit ids caused by the shallow clone.

## Portal test, 2026-11-15

Agent-run with the maintainer's go-ahead, not human reviewed. The maintainer
has not yet repeated the game session on this build.

- Confirmed: `q6apm-dai.ko` was built from the v3 source in the Portal's
  native tree (branch `test/q6apm-ack-v3`), installed with sha256
  `11d7259a783d6fe9...` and loaded after a reboot. The earlier module is kept
  on the Portal under `~/.local/state/q6apm-ack-v3/20261116T015505Z/files/`.
- Confirmed: the reproducer is now in `patches/034-q6apm-ack-repro.c` and
  `patches/034-q6apm-ack-ioctl.c`. The original test program was not kept.
- Confirmed: four runs against v3 passed plain playback, ten rounds of drop
  followed by an `appl_ptr` update, underrun recovery and drain. The kernel
  log shows no GPR command timeout after boot, and `pw-play` worked afterwards.
- Confirmed: after `SNDRV_PCM_IOCTL_RESET` on a running stream, v3 stalls that
  stream until its next prepare. The DSP keeps answering and the next prepare
  plays normally.
- Confirmed: the same reset step against the 2026-11-09 module (`529a84ea8`,
  unsigned cap) left the DSP unresponsive (`CMD timeout`, `failed to stop APM
  port (-110)`) until reboot. All Portal audio was silent in that state, a
  game then failed and Hyprland aborted. The logs are in the state directory
  above.
- Confirmed: `upstream/q6apm-dai-ack-v4`, head `056875d1d`, has the same code
  as v3 and a changelog that reports this test and the reset behaviour.

Open: a game session on this build, and whether to carry a running stream
across a reset in this patch or leave it for a later change.
