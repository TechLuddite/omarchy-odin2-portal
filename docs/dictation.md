# Dictation and onboard microphone on the AYN Odin 2 Portal

This page covers Omarchy's Voxtype dictation on the Portal and the onboard
microphone route it records from. Current state: Voxtype 1.1.0 ARM64 CPU runs
as a user service with local Whisper base.en, and the onboard microphone
captures through codec **DMIC3/SWR_MIC7** using the V3 boot image and UCM.
The onboard microphone was accepted for normal use on the device on
2026-10-16. The 3.5 mm headset microphone, cold boot, suspend and
sustained reliability remain open. Controls and the on-screen display are in
[direct-dictation.md](direct-dictation.md).

## Installed components

| Component | Detail |
|---|---|
| Voxtype | 1.1.0, upstream `voxtype-1.1.0-linux-aarch64-cpu`, at `/usr/local/bin/voxtype`. Omarchy's stock installer expects `voxtype-bin`, which the ARM repositories lack. |
| Binary SHA256 | `2fcf0945d424a116c1947ea738da1afa9f83abbae66cebb53f06189111a6f392` |
| Signature | Detached release signature verified against upstream CI key `9CCF7915B750CAE8B095ED1AA3FC9F33FD209279` in a throwaway keyring. |
| Model | Whisper base.en, local. No remote speech endpoint. |
| Service | Voxtype user service, enabled. `voxtype setup check` passes in the Wayland session. Output uses `wtype` and `wl-copy`. |
| Microphone Check | `/usr/local/bin/odin-microphone-check`, app drawer entry **Microphone Check**. |
| Onboard route | V3 `/boot/KERNEL` plus installed HiFi UCM (hashes below). |

## Install and configure

1. As root on the Portal:
   `install-dictation.sh /path/to/voxtype-1.1.0-linux-aarch64-cpu /path/to/native`
   ([native/install-dictation.sh](../native/install-dictation.sh)). It refuses a
   binary whose SHA256 differs from the pinned value, then installs Voxtype,
   `odin-microphone-check`, `controls/ui_bridge.py` and the launcher.
   Microphone Check also needs the Omarchy UI plugin from
   `install-odin-controls.py`.
2. As the desktop user in its session:
   [native/configure-dictation.sh](../native/configure-dictation.sh). It backs
   up the existing config, keeps Omarchy's stock binding approach, downloads the
   model and enables the Voxtype user service.
3. Install the direct controls with
   [native/install-direct-dictation.py](../native/install-direct-dictation.py).
   See [direct-dictation.md](direct-dictation.md) for the current display and a
   caution about rerunning it.

Prerequisites: PipeWire tools, Python/PyGObject/GTK4, wtype and wl-clipboard.

`configure-dictation.sh` enables recording start/stop notifications. The direct
dictation installer later turns those two notifications off because an on-screen
display replaces them. Transcript notifications stay disabled.

## Microphone Check

Opening the app does not record. Start opens the default PipeWire input, shows
a red recording message, countdown and live peak/RMS meter, and stops after 20
seconds. Stop ends capture early and shows the Voxtype transcript. Play/Stop
replays the last sample manually. A new recording or closing the window stops
playback. Recordings are mode 0600 in the desktop user's state directory.

Diagnostic options: `--transcribe WAV` tests a saved file without opening a
microphone. `--record-once` and `--alsa-device hw:0,2` exist for explicit
controlled diagnostics. The app-drawer launch always waits for Start.

Microphone tests need the operator present with visible recording feedback.
Do not record unattended.

## Onboard microphone route

The working path is codec DMIC3 into `TX SWR_INPUT7` (SWR_MIC7), powered by
MIC BIAS3. ALSA capture is `hw:0,2`, 48 kHz, S16_LE, stereo. Channel 0 carries
the microphone and channel 1 is zero. The UCM keeps the stereo frontend
declaration because mono declarations removed the whole HiFi profile.

V3 adds only `DMIC3 ← MIC BIAS3` and `TX SWR_INPUT7 ← DMIC3_OUTPUT` to the
proven DTB. Its UCM enables the DMIC3 port/mixer and DEC0/SWR_MIC7, disables
DEC1/DEC2 and the earlier analog ADC switches, and keeps playback and the
jack-gated headset devices.

| Artifact | SHA256 |
|---|---|
| V3 image (`/boot/KERNEL`) | `3c6b2569a964ec8c04b5bc96950df3921d58b016b77d40fd72fa597c10986763` |
| V3 DTB | `89582150c9c9e1047e02d15c304b9a3cc3aa890563276064674f5bf47036d61e` |
| UCM fragment | `56052faa39b2255c5a4f2e2301efe8f98003cea7ec91bf7e71f2980e2d77aab3` |
| Installed full HiFi UCM | `501d382a7d91853ff421dc6111792e63d2ed7b78dbb31c3e5238ee424b5125f8` |

The microphone candidate builder and installer used during bring-up are no
longer in this repository. [native/odin-capture.conf](../native/odin-capture.conf) is the first, failed
DMIC1/DEC2 UCM probe and is not the working route.

EasyEffects 8.3.0-1 with lsp-plugins-lv2 1.2.35-1 is installed but is not part
of the accepted route. Stop EasyEffects and wait for it to exit before
restarting audio services, or it aborts with `No connection to PipeWire. Aborting!`.

## Accepted

| Date | Result |
|---|---|
| 2026-10-12 | Voxtype ARM64 binary, model and transcript path: upstream fixture transcribes **Hello world!** in the CLI and Microphone Check. |
| 2026-10-13 | Controlled external speech captured acoustically through DMIC3/SWR_MIC7 and transcribed after a V3 warm reboot (20.24 seconds, normal PipeWire). |
| 2026-10-13 to 2026-10-14 | Spoken counting: direct ALSA 100 to 113 transcribed correctly. Normal PipeWire 20.22-second sample a near match, and speech on playback clear throughout. |
| 2026-10-15 | Direct-toggle dictation flow confirmed on the device (see [direct-dictation.md](direct-dictation.md)). |
| 2026-10-16 | Onboard microphone confirmed on the device for normal use. |
| 2026-11-07 | Mainline 7.4-rc1 candidate B: 10 s of counting heard clearly on playback ([mainline-kernel.md](mainline-kernel.md)). |

## Open

- 3.5 mm headset microphone: jack detection, automatic source selection,
  recognizable speech, headphone playback and source return after unplugging.
  No physical headset test has passed. The older source labelled
  **Internal microphone** used the headphone-jack ADC2 sequence and does not
  establish onboard wiring.
- Cold boot and suspend/resume with the V3 route. Only warm reboots have passed
  on V3.
- Sustained reliability. Intermittent static and capture cutoff were observed
  on 2026-10-13 and 2026-10-14. The 2026-10-16 acceptance does not include a
  new test of that behavior.

## Rollback

[boot-recovery.md](boot-recovery.md) holds the full procedure. For a complete
pre-WCD baseline, verify and restore `/boot/KERNEL.bak` (proven image) and
`/root/odin-hifi-before-wcd-v2-test.conf` (SHA256
`7f1e20c3ef62b3351c301138da87cbe441ccc19a9b4cb1433057944816f84777`), then sync
and reboot. `/root/odin-hifi-before-wcd-v3-test.conf` is the temporary slot7
diagnostic probe, not the baseline. A UCM-only rollback needs the desktop
user's audio services restarted.

## Upstream

[Candidate 008](upstream-prs/008-portal-microphone.md) was merged on 2026-11-09 as
[ROCKNIX PR #3514](https://github.com/ROCKNIX/distribution/pull/3514).

## Credits

- Peter Jackson's [Voxtype](https://github.com/peteonrails/voxtype)
  ([ARM64 installation](https://github.com/peteonrails/voxtype/blob/dev/docs/INSTALL.md)),
  MIT notice in [licenses/voxtype-MIT.txt](../licenses/voxtype-MIT.txt).
- Luke Johnson's Pocknix
  [Thor UCM](https://github.com/shuuri-labs/pocknix-os/blob/ba1de097fb0e0df07bcb32f05dc8e957d62090bc/devices/sm8550/packages/pocknix-bsp-sm8550/HiFi-Thor.conf)
  and [WCD938x DMIC DAPM inputs patch](https://github.com/shuuri-labs/pocknix-os/blob/ba1de097fb0e0df07bcb32f05dc8e957d62090bc/kernel/sm8550/patches/30-sm8550/0200-ASoC-wcd938x-add-DMIC-DAPM-inputs.patch)
  supplied the working DMIC3/SWR_MIC7 lead. The same board route is in Basit's
  SteamOS ARM port.
- [AYN UCM](https://github.com/AYNTechnologies/alsa-ucm-conf/blob/52b6ae98b7cd01e35ab6d193f953394dcefe5c0e/ucm2/AYN/SM8550/HiFi.conf)
  supplied the base profile and headset route.
- DougDoug's video
  [We built 3 deranged Ai and had them play D&D](https://www.youtube.com/watch?v=TpYVyJBmH0g)
  (editor CyVoltage, assistant editor Tolekk, thumbnail/video artist
  Wafferscotch) was the controlled speech source for the 2026-10-13 acceptance.
  The media and transcripts are not in the repository.

The mapper fork is recorded in [repositories.md](repositories.md), with
upstream credits in [the project ledger](../CREDITS.md).
