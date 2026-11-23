# C034: q6apm-dai playback DSP wedge after a stream stop

Target: Linux ASoC Qualcomm (`sound/soc/qcom/qdsp6/q6apm-dai.c`).
Status: Submitted 2026-11-20 as a two-patch series with a cover letter, awaiting
review (see "Submission, 2026-11-20" below). The posted commits are fork
`TechLuddite/linux` branch `upstream/q6apm-dai-ack-v8-signed`, head `a4bcae0a3`,
the same tree as `upstream/q6apm-dai-ack-v8` (`75de3b25f`) with the maintainer's
Signed-off-by, two patches on Linux v7.4-rc1 (see "Full fix" below). Earlier single-patch
candidates: v4 `056875d1d` (same code as v3, tested changelog), and v3, `upstream/q6apm-dai-ack-v3`, head
`e50f5b39f60c5c9e9333d759f30511a49536b7ca`, one commit on Linux v7.4-rc1
`6628e7d4c6b2`, prepared 2026-11-12 and run on the Portal on 2026-11-15 (see the Portal test
below). v3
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

- Done 2026-11-15: retest on the Portal with `q6apm-dai.ko` built from v3. The
  v4 changelog reports it.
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

## Full fix, 2026-11-15

Agent-written with the maintainer's go-ahead to finish the reset case before
sending. Not human reviewed. The maintainer has not yet run a game session on
this build.

Candidate: `upstream/q6apm-dai-ack-v8`, two patches on v7.4-rc1 `6628e7d4c6b2`.

1. `0c42d1f61` "queue playback buffers only while the graph runs", with both
   Fixes tags and Cc stable. `.ack` queues only while the graph runs and the
   PCM state is PREPARED, RUNNING, PAUSED or DRAINING. Prepare marks the
   stream stopped under the stream lock. The pending count is taken modulo
   the boundary and nothing is queued when it exceeds what ALSA holds for
   playback.
2. `75de3b25f` "keep a playback stream running across a PCM reset". The driver
   counts the buffers the DSP holds, queues from `.ack` and from the
   write-done event through one helper, aligns `queue_ptr` in an ioctl
   callback for the PCM reset, and stops the stream with an xrun when a send
   fails.

How it got there:

- Confirmed: a first hook-only version (local v5) and a counter-only version
  (local v6) were each reviewed by an Opus 5.5 agent and v6 also by Codex.
  The reviews found, and source traces confirmed, an over-queue window between
  the reset hook and ALSA's `appl_ptr` reset, wrong arithmetic for a paused
  reset, data left unqueued when a completion raced a write, a permanent stall
  after a reset with an empty queue past the first lap, queueing after a drop
  before start, and an unbounded total in patch 1 alone. v8 addresses each. A
  third review of v7 confirmed that and found the dropped send error, fixed in
  v8.
- Confirmed: the reproducer in `patches/034-q6apm-ack-*.c` now has ten cases:
  plain playback, drop then `appl_ptr` updates, five resets on a running
  stream, reset before start, underrun, drain, drop before start, full ring
  queued before start then reset, 30 drained streams, reset with the queue
  played out in the second lap, and 40 resets and prepares while a second
  thread moves `appl_ptr`.

Portal results, module built in the Portal's native tree:

- Confirmed: patches 1 and 2 passed all ten cases in every run, with a stopped
  stream counted as a failure and no GPR command timeout. The loaded module is
  sha256 `f2e0a5da90e29026...`, which differs from the pushed code by one
  comment.
- Confirmed: patch 1 alone showed no GPR command timeout. A reset on a running
  stream past the first ring stops that stream until its next prepare, as its
  changelog says.
- Confirmed: the unpatched v7.4-rc1 driver fails the first drop round of the
  same program with `Error queuing playback buffer -16`, GPR command timeouts
  and a prepare that returns -ETIMEDOUT.
- Confirmed: a debug build that failed two sends during PipeWire playback
  stopped the stream each time and PipeWire restarted it.
- Confirmed by a debug log: on this device the DSP does not consume queued
  buffers before the stream starts.
- Not exercised: the boundary wrap, a paused stream, and which samples the DSP
  plays for buffers it held at a reset.

Known and left alone, named in the patch 2 changelog: the graph keeps playing
while the stream is paused, and a write-done event the core drops leaves the
buffer count one too high until the next prepare. Also pre-existing and not
addressed: a final partial period is never queued on drain, and prepare ignores
the result of the graph stop.

State left on the Portal: build tree `~/Projects/linux-clean` is on branch
`test/q6apm-ack-v7` with test commits, the module files and the logs from the
wedged boot are in `~/.local/state/q6apm-ack-v3/20261116T015505Z/`, and the test
program is in `~/Scratchpad/claude/2026-11-15-q6apm/`.

Open: the maintainer's game session, review, Signed-off-by, and a cover letter
for the two patches. Stable trees before the push-pull change will need
backports of patch 1.

## Game session, reported 2026-11-18

The maintainer reported on 2026-11-18 that play sessions on the v8 module
(sha256 `f2e0a5da90e2`) had no audio loss. This is the maintainer's physical
observation. Read from the device the same day: the module was still installed
and loaded, and the kernel logs of the last four boots hold no
`Error queuing playback buffer`, no `Failed to set media format` and no GPR
command timeout other than the single boot-time `1001021` line that every boot
shows before the module loads. Agent-written, not human reviewed.

Open: the maintainer's review of both patches and of the cover letter draft,
the Signed-off-by, and a working `git send-email` setup.

## Submission, 2026-11-20

The maintainer sent the series on 2026-11-20 at 19:47 UTC with
`git send-email` 2.56.0: "[PATCH 0/2] ASoC: qcom: q6apm-dai: stop the playback
queue from wedging the DSP", patch 1 "queue playback buffers only while the
graph runs" (Cc stable) and patch 2 "keep a playback stream running across a
PCM reset". It went to the ASoC and Qualcomm audio maintainers, linux-sound,
linux-arm-msm and linux-kernel. The thread is on lore with both patches under
the cover letter:
<https://lore.kernel.org/all/LV5PR84MB40268B01B9F458296BE453ACA7782@LV5PR84MB4026.NAMPRD84.PROD.OUTLOOK.COM/T/>

The subjects carry no version number because v1 to v8 were never posted. A
self-addressed send made the same day matched the signed patch files line for
line.

The sender's mail provider replaces the Message-ID of outgoing mail.
`git send-email` reads the replacement back and threads on it. b4 0.15.2 does
not, so a b4 send through this provider arrives unthreaded and its patatt
signature no longer covers the delivered headers. The kernel.org web
submission endpoint was not usable because its verification mail did not
arrive at this provider.

Open: review replies. Stable trees before the push-pull change will need
backports of patch 1. Agent-written, not human reviewed.

## Evaluation of the sashiko-bot review, 2026-11-23

Agent-written and not human reviewed. Each finding was checked by reading
`upstream/q6apm-dai-ack-v8` and `sound/core/pcm_native.c` at v7.4-rc1. Nothing
was run. All three concern patch 2/2. Patch 1/2 drew no finding. The Portal
runs the v8 module (sha256 `f2e0a5da90e2`), so both patches are in use there.

| Finding | Bot rating | Reading | Result |
| --- | --- | --- | --- |
| F1a: reset on a prepared or paused stream after its queued periods have played | High | Likely valid | `in_flight` is 0, yet `q6apm_dai_align_queue()` keeps a ring offset of k periods because the stream is not running. `queue_ptr` is then k periods ahead of an `appl_ptr` that the reset set to `hw_ptr`. If the application writes k periods or fewer and starts, nothing is queued and no write-done event arrives, so the stream does not advance until more than k periods are written. |
| F1b: full ring queued, reset before start, fewer periods rewritten | High | Likely not a defect | The rewritten periods are not queued again, but the DSP already holds those buffers and reads the rewritten memory. `hw_ptr` then reaches `appl_ptr` and the stream ends in an ordinary underrun. |
| F2: `snd_pcm_stop(XRUN)` after a failed send while prepared or paused | Medium | Likely valid for the paused case | `snd_pcm_do_stop()` calls the stop trigger only on a running stream, and the playback hardware advertises `SNDRV_PCM_INFO_PAUSE`. From PAUSED the state becomes XRUN without a stop or pause-release trigger, and the next `snd_pcm_prepare()` skips `snd_pcm_pause(substream, false)`. From PREPARED the effect is limited to `prtd->state` staying RUNNING until the next prepare, which already handles that. It needs a failed `q6apm_write_async()` to occur at all. |
| F3: write-done event between the lock sections of a reset | Medium | Valid, narrow | The reset takes the stream lock in four separate sections. An event after the alignment and before `snd_pcm_post_reset()` sees the old `appl_ptr`. By the arithmetic of `snd_pcm_playback_hw_avail()` that queues stale periods only when the stream was empty in its second ring lap. In other cases the result is negative and nothing is queued. The gap between `snd_pcm_lib_ioctl_reset()` and `hw_ptr_base = 0` exists for every driver that reports periods from an interrupt. |

Not checked: whether F1a can be reached by PipeWire or by any game on the
Portal, and how often a send fails in practice.

Open question for the maintainer: answer the bot on the list, and whether a
second revision of patch 2/2 treats a non-running stream with `in_flight == 0`
as an empty queue. That choice trades the stall in F1a for a DSP buffer index
that no longer matches the ring offset the application writes to, which the
changelog already lists as not handled for paused streams.
