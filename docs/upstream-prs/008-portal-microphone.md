# C008: Enable the Portal onboard microphone through DMIC3/SWR_MIC7

Target: [ROCKNIX/distribution](https://github.com/ROCKNIX/distribution).
Status: merged upstream as [PR #3514](https://github.com/ROCKNIX/distribution/pull/3514) on 2026-11-09.
Priority: 2. Initial evidence October 13, refreshed October 16, 2026.

## Problem

The Portal's onboard microphone needs a different digital codec route from the
earlier candidates. ROCKNIX already owns the AYN/Thor UCM patches, so the DT
audio-route addition and the board-specific UCM selection go there together.

## Change

Branch `fix/portal-internal-microphone` on the fork, based on upstream `next`
at `c790c23d7b7df3e9048374e1b9d2698d2b1b5000`. Three source files are committed
as [`0933683`](https://github.com/TechLuddite/distribution/commit/09336831c5dc375b0062f2982e307bddfbb13b22).
The Portal DTS gains the two verified route pairs. The shared Odin 2 HiFi
profile includes a separate Portal microphone fragment only for the exact
device-tree model. Card identity, topology, playback devices and other board
definitions are retained. All 26 capture enable/disable mixer actions match the
fragment tested on the Portal. No new codec driver or untested headset
configuration is included. Existing notices are unchanged.

The committed [source patch](patches/008-portal-microphone.patch) is kept here.
Its SHA256 and the three file hashes are in [sources.json](../../sources.json).

## Validation

- Confirmed on the device: controlled external speech through direct ALSA,
  PipeWire and a warm reboot. A direct-ALSA dictation test transcribed a spoken
  count correctly, and a 20.22-second PipeWire capture without EasyEffects or
  speaker playback was clear on replay.
- All 14 SM8550 DTS files compile with Linux 7.2 includes and the applicable
  DT/binding patches. Decompilation confirms the Portal DTB changes only the two
  route pairs.
- Native ALSA imports with synthetic controls confirm the Portal gains the
  two-channel capture PCM at device 2. The original Odin 2, Mini, RP6 and an
  unknown-model fixture keep their baseline profile dumps. The UCM fixture ran in
  bubblewrap with `/dev` replaced, so `/dev/snd` was hidden and only UCM
  configuration was dumped.
- The UCM patch applies with zero fuzz after all existing SM8550 patches.

Not tested: cold boot, suspend, physical 3.5 mm headset detection, capture,
playback and unplug, sustained speech, a reproduction of the static and cutoff
seen in early October 13 and 14 captures, and a boot of the fresh ROCKNIX image.
The PR discloses these limits.

## Build artifacts

ROCKNIX `AGENTS.md` asks for linked `.img.gz` and `.tar` build artifacts. Both
are published with SHA256 sidecars and the audit report in the
[test release](https://github.com/TechLuddite/distribution/releases/tag/portal-microphone-0933683).
The image was compiled on a clean GitHub runner from public sources and caches
in run 38880728576 and audited with build-only auditor commit `3084386`. The
[audit report](artifacts/008-portal-microphone-audit.json) covers 8,952
archive/system files, eight FAT files and the fresh storage marker. No private
user data was found. Public GnuTLS known-answer vectors and an unchanged public
rclone example are identified by exact hashes. Account entries match the public
baseline, and the documented root default password is verified independently of
its generated salt. The UCM installed on the Portal equals the committed source,
and the image and update SYSTEM/KERNEL hashes match.

* Image SHA256: `b634a390a9c1c36cf39c3b3b8b5923d21728392653fe48504c3039ea3b5c6f9c`.
* Update SHA256: `35307e754550bfd0416745fec3b98745237e9e9700ee9fa798ee4efbf21e4433`.

Audit iterations, in order:

1. Run 38870124589 compiled the image, but the upload audit stopped on a PEM key
   pattern in `usr/lib/libgnutls.so.30.42.0`. The verified GnuTLS 3.8.13 source
   archive (SHA256 `ffed8ec1bf09c2426d4f14aae377de4753b53e537d685e604e99a8b16ca9c97e`)
   contains fixed public keys in `lib/crypto-selftests-pk.c`. The auditor now
   accepts only their exact eight match checksums at the GnuTLS library path, and
   unknown keys still fail. Credential-URL examples must match the same file in
   ROCKNIX's public baseline image byte for byte.
2. Run 38875681302 (build-only commit `a7cf2ba`, upstream compiler cache settings
   restored) compiled, but the audit could not read the mode-restricted system
   account file `usr/cache/shadow`.
3. Run 38880728576 (build-only commit `c27ba2b`) runs the auditor as root,
   requires account databases to equal the public baseline and tests the
   auditor against that baseline before compiling. Outputs are recoverable in
   encrypted form after an audit failure. Its audit stopped on account-file byte
   differences: identical entries in a different order, plus a newly salted hash
   of the documented default root password. The revised auditor `3084386`
   compares sorted entries, verifies the default password hash and passed the
   complete file scan. GitHub release asset digests match the audited hashes.

Build-only CI changes are not part of the PR. No device image, recording,
transcript, account, bond or backup was a build input.

## PR state

[PR #3514](https://github.com/ROCKNIX/distribution/pull/3514), one commit and three
source files against `next`, was merged on 2026-11-09.

## Credits

Luke Johnson's Pocknix Thor route supplied the working lead. The source and
commit credit Luke Johnson/Pocknix, Teguh Sobirin/AYN and ROCKNIX's existing WCD
support. AYN ALSA UCM authors keep their notices. SteamOS ARM prior art is
credited in [sources.json](../../sources.json). See also
[credits](../../CREDITS.md), [dictation](../dictation.md) and
[boot recovery](../boot-recovery.md).
