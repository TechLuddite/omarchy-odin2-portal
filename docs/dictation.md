# Dictation and onboard microphone on the AYN Odin 2 Portal

This page covers Omarchy's Voxtype dictation on the Portal and the onboard
microphone route it records from. Current state since 2026-11-22: the
`voxtype-bin 1.3.1-1` package runs as a user service with the local Parakeet
TDT 0.6B v3 `int8` model on CPU, and the onboard microphone
captures through codec **DMIC3/SWR_MIC7** using the V3 boot image and UCM.
The onboard microphone was accepted for normal use on the device on
2026-10-16. The 3.5 mm headset microphone, cold boot, suspend and
sustained reliability remain open. Controls and the on-screen display are in
[direct-dictation.md](direct-dictation.md).

## Installed components

| Component | Detail |
|---|---|
| Voxtype | Package `voxtype-bin 1.3.1-1` from the `omarchy` repository. `/usr/bin/voxtype` links to `/usr/lib/voxtype/voxtype-onnx`, and `/usr/local/bin/voxtype` links to `/usr/bin/voxtype` so older callers keep working. |
| Engine and model | `engine = "parakeet"`, `[parakeet] model = "parakeet-tdt-0.6b-v3-int8"` in `~/.config/voxtype/config.toml`. Local, CPU. No remote speech endpoint. |
| Replacements | `[text] replacements` in the same file corrects names the model mishears. The daemon logs `Word replacements configured: N rules` at start. |
| Service | Voxtype user service, enabled. `voxtype setup check` passes in the Wayland session. Output uses `wtype` and `wl-copy`. |
| Microphone Check | `/usr/local/bin/odin-microphone-check`, app drawer entry **Microphone Check**. |
| Onboard route | V3 `/boot/KERNEL` plus installed HiFi UCM (hashes below). |

## Install and configure

The steps below installed Voxtype 1.1.0 with Whisper `base.en` on 2026-10-12
and are kept as the record of that install. `install-dictation.sh` still pins
the 1.1.0 binary hash and has not been updated for the package. The current
state was reached as described under "Record, 2026-11-22".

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

## Record, 2026-11-22

- Superwhisper 1.3.1 (the Omarchy default backend from `4.0.0.r8160`) was
  tried offline-only and removed the same day. It is proprietary, and it does
  not type into layer-shell panels: with the Bugs composer focused it logged
  `Paste fell back to the clipboard: panel_has_keyboard`.
- Voxtype 1.1.0 was the upstream CPU build and had no ONNX engine. The
  `omarchy` repository gained `voxtype-bin 1.3.0-1` for aarch64, which
  includes `voxtype-onnx`. The package was installed, `/usr/bin/voxtype` was
  pointed at `voxtype-onnx`, and the model was selected with
  `voxtype config select-model parakeet parakeet-tdt-0.6b-v3-int8`.
- File test, cold start, same clip: 4.7 s of audio took 2.4 s with Parakeet
  and 4.6 s with Whisper `base.en`. From the daemon journal during the
  operator's dictation: 6.9 s of audio in 0.46 s, 41.9 s in 2.5 s.
- The operator reported fast and accurate dictation into the Bugs composer
  with the rear right paddle. After the replacements table was added, a
  dictated prompt contained "Omarchy" spelled correctly three times.
- Removed: the 1.1.0 binary, the Whisper `base.en` model, Superwhisper and
  EasyEffects, which was installed but not running.
- 2026-11-23: `voxtype-bin` updated from 1.3.0-1 to 1.3.1-1 with the device
  owner's go-ahead. The archive matched the repository's SHA256 and carried a
  good Omarchy signature. After the update `/usr/bin/voxtype` still links to
  `voxtype-onnx`, `~/.config/voxtype` is unchanged, and the daemon logs
  `Parakeet Tdt model loaded`. Dictation history, new in 1.3.1, is off. A
  dictation with the rear right paddle was reported working on the device the
  same day, on the 7.4-rc4 kernel. The config before the update is
  in `~/.local/state/voxtype-update/20261123T182319Z/`. No 1.3.0 package was
  kept for rollback.
- The direct dictation controls and the Luddite Voice OSD plugin 0.1.1 were
  not changed.

## Record, 2026-12-10

- `voxtype-bin 1.3.2` is installed as `/usr/bin/voxtype -> /usr/lib/voxtype/voxtype-onnx`
  with `parakeet-tdt-0.6b-v3-int8` on CPU. Added `"glyph" = "Gliff"` to
  `[text].replacements` in `~/.config/voxtype/config.toml` and restarted
  `voxtype.service`.
- Superwhisper `1:1.4.1-1` was benchmarked head-to-head against stock Voxtype on
  a 16.174 s 16 kHz mono WAV and removed the same day: Adreno 740 Turnip Vulkan
  failed self-check and emitted repeated corrupted `"tamb "` output in `1.87 s`,
  while 1-thread CPU fallback took `5.63 s` vs `0.77 s` (`21.0x` RT) for stock
  Voxtype ONNX CPU. Recorded in [C041](upstream-prs/041-superwhisper-adreno740-turnip-asr.md).
- **Qualcomm Hexagon v73 CDSP NPU (`HTP0`) ASR benchmark:** Unmodified
  `handy-computer/transcribe.cpp 0.6.0` (`ggml 1.1.0`, `-DGGML_HEXAGON=ON`,
  `libggml-htp-v73.so`) cross-compiled cleanly for `aarch64` Linux with
  `ghcr.io/snapdragon-toolchain/arm64-linux:v0.8` and ran on `odin2` with
  `LD_LIBRARY_PATH=$HOME/.local/fastrpc/lib`, `ADSP_LIBRARY_PATH` pointing to
  `libggml-htp-v73.so`, and `GGML_HEXAGON_HOSTBUF=0` on a `14.889 s` 16 kHz mono
  speech WAV captured acoustically from room playback:

  | Engine / Model | Backend | Load | Encode | Decode | Total | Speed |
  | --- | --- | ---: | ---: | ---: | ---: | ---: |
  | `voxtype 1.3.2` ONNX (`parakeet-tdt-0.6b-v3-int8`) | CPU | `2,300 ms` | n/a | n/a | `750 ms` | `19.9x` RT |
  | `transcribe-cli 0.6.0` (`parakeet-ultra-Q8_0.gguf`) | **Hexagon `HTP0`** | **`262.6 ms`** | **`251.8 ms`** | `120.6 ms` | **`382.1 ms`** | **`39x` RT** |
  | `transcribe-cli 0.6.0` (`parakeet-ultra-Q4_K_M.gguf`) | **Hexagon `HTP0`** | **`148.9 ms`** | **`252.5 ms`** | `125.6 ms` | **`387.8 ms`** | **`38x` RT** |
  | `transcribe-cli 0.6.0` (`parakeet-ultra-Q8_0.gguf`) | CPU (`-t 5`) | `98.2 ms` | `1,886.6 ms` | `125.8 ms` | `2,023.5 ms` | `7x` RT |
  | `transcribe-cli 0.6.0` (`parakeet-ultra-Q4_K_M.gguf`) | CPU (`-t 5`) | `89.7 ms` | `1,880.2 ms` | `126.0 ms` | `2,015.7 ms` | `7x` RT |

  `HTP0` (`threads 6, hvx 4, hmx 1, vtcm 8 MB`, `vmem 3137380352`) accelerated
  the FastConformer encoder `7.5x` over 5 ARM cores and offloaded `705.8 MiB` of
  weights plus `64.3 MB` of compute buffers (`2.3 MB` left on CPU) with clean
  exits across 12 back-to-back runs.
- **Sustained battery power draw and thermals (`qcom-battmgr-bat` `|I * V|` at
  4 Hz, `Discharging`, `Performance` `2,956 MHz`, `14.89 s` speech clip
  `dots-15s.wav`):**

  | Workload | Runs | Steady Avg | Delta vs Idle | Clip Time | Total Energy / Clip | CPU7 / CDSP Temp |
  | --- | ---: | ---: | ---: | ---: | ---: | --- |
  | Idle baseline (pre `3.89 W` / post `3.83 W`) | n/a | `3.86 W` | `0.00 W` | n/a | n/a | `40.8°C` / `39.2°C` |
  | **Hexagon `HTP0` (`parakeet-ultra-Q8_0.gguf`)** | `55` | **`9.90 W`** | **`+6.04 W`** | **`367.3 ms` (`41x` RT)** | **`3.64 J` (`2.22 J` delta)** | **`56.3°C` / `46.3°C`** |
  | Stock `voxtype 1.3.2` ONNX CPU (`parakeet-tdt-0.6b-v3-int8`) | `8` | `9.64 W` | `+5.78 W` | `750 ms` (`19.9x` RT) | `7.23 J` (`4.34 J` delta) | `62.6°C` / `50.3°C` |
  | GGUF CPU 5 cores (`parakeet-ultra-Q8_0.gguf`) | `12` | `12.74 W` | `+8.88 W` | `2,178 ms` (`7x` RT) | `27.75 J` (`19.34 J` delta) | `74.1°C` / `53.1°C` |

  Hexagon `HTP0` used `7.6x` less total energy (`8.7x` less compute energy above
  idle) and ran `17.8°C` cooler on CPU than GGUF CPU, and used `~2.0x` less
  energy than stock ONNX CPU.
- **Live `voxtype.service` Hexagon `HTP0` deployment:** Installed the
  cross-compiled `aarch64` `voxtype-gguf-worker` (`transcribe.cpp 0.5.2`,
  `--features hexagon`, SHA-256
  `f3963c348063cacc7c6f74d5aeccf4c3ab1c22e5f63c20a303d7a5c8053421b6`) and
  `libggml-htp-v73.so` (SHA-256
  `d176aff111ae6b52beb441b7f00f93c0178a39b1bd688b9b32a85804fcd634ec`) under
  `~/.local/lib/voxtype-hexagon/`, downloaded `parakeet-ultra-Q8_0.gguf`
  (SHA-256 `007a59761e9258779f189df396b50d12b83bb5b79e66df4b955c230d2f2a0a59`)
  into `~/.local/share/voxtype/models/`, added user drop-in
  `~/.config/systemd/user/voxtype.service.d/hexagon.conf`
  (`VOXTYPE_GGUF_WORKER`, `LD_LIBRARY_PATH`, `ADSP_LIBRARY_PATH`,
  `GGML_HEXAGON_HOSTBUF=0`), and switched `[parakeet]` in
  `~/.config/voxtype/config.toml` to `parakeet-ultra-Q8_0.gguf`
  (`gguf_backend = "auto"`, `threads = 5`; backup at
  `~/.local/state/voxtype-hexagon-deploy/20261210T113932Z/config.toml`).
  Verified `voxtype.service` loads resident on `HTP0` in `0.20 s` with all 8
  word replacement rules active. Upstream worker and graceful-EOF shutdown fixes
  are tracked on `TechLuddite/voxtype#1` (`feat/hexagon-npu`, `4a0acd36`,
  [C042](upstream-prs/042-voxtype-aarch64-vulkan-and-hexagon.md)).

## Record, 2026-12-26

- Upgraded the Portal to PGP-verified `voxtype-bin 1.4.1-1` (`VOXTYPE_VARIANTS=onnx`
  built from AUR `voxtype-bin 1.4.1-1`, pre-upgrade Snapper root snapshot `#4`,
  config backup `~/.local/state/voxtype-1.4.1-upgrade/20261226T200938Z/`).
  `/usr/bin/voxtype` remains linked to `/usr/lib/voxtype/voxtype-onnx`.
- Added `Environment="VOXTYPE_RUNTIME=legacy"` to
  `~/.config/systemd/user/voxtype.service.d/hexagon.conf` so `voxtype 1.4.1`
  retains the resident 40x Hexagon `HTP0` `voxtype-gguf-worker`
  (`parakeet-ultra-Q8_0.gguf`, `705.8 MiB` in `HTP0`, loads in `0.20 s`).
- Switched from the retired `io.github.techluddite.voice-osd` plugin (disabled
  in `~/.config/omarchy/shell.json`) to Voxtype `1.4.1`'s built-in Quickshell
  `luddite` OSD (`[osd] enabled = true, frontend = "quickshell", style = "luddite"`).
- Deployed `native/voice/install-voice-stt-proxy.py --mask-cpu-stt` (backup
  `~/.local/state/odin-voice-stt-proxy/20261226T201100Z/`): enabled Voxtype's
  loopback `[api]` (`127.0.0.1:8573`, `0600` Bearer key), moved `voice-lite` to
  `127.0.0.1:11438` with an empty read-only bind mount over `/models/voice/stt`,
  and started `odin-voice-stt-proxy.service` on `127.0.0.1:11436`.
- Verified live on `odin2` (synthetic round-trip, no microphone opened):
  `voice-lite` container RAM dropped from `2.155 GB` to `447.9 MB` (`~1.71 GB`
  saved, `0.787 s` load), `omarchy-voice doctor` reports `READY`, and a `3.30 s`
  Kokoro-synthesized WAV (`"Hello from the Odin Portal Hexagon NPU."`) routed
  through `127.0.0.1:11436/v1/audio/transcriptions` -> Voxtype `[api]` ->
  Hexagon `HTP0` transcribed verbatim in `0.25 s` (`271.32 ms` end-to-end HTTP,
  `"stt_backend": "voxtype-hexagon"`).
