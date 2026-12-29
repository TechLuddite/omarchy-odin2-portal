# Portal Omi 3-Processor Voice Stack

Routes Omi's voice pipeline across all three Snapdragon 8 Gen 2 compute
engines on the AYN Odin 2 Portal without duplicating multi-gigabyte CPU models:

- **Hexagon v73 NPU (`HTP0`) — STT (and optional Kokoro TTS):**
  - Speech-to-text (`/v1/audio/transcriptions`) routes to the resident
    **Voxtype `v1.4.1+` `[api]`** (`127.0.0.1:8573`, 40x RT Parakeet TDT).
  - Optional `odin-kokoro-hexagon.service` (`127.0.0.1:8574`, Kokoro-82M with
    **0 graph splits**, ~4.0-4.3x RT, 0.18-0.28 host CPU cores) is kept on disk
    as an optional fallback and disabled by default to reclaim ~529 MiB RAM now
    that Omi's in-process `omarchy-omi-voice` (`gradium/phonon-31m-en`, 62 MB)
    runs isolated on a single Prime core (`cpu7`, 20-26 ms TTFA, 7.1x RT, 0 MiB
    idle) alongside real-time PipeWire (`SCHED_FIFO` 88; see
    `native/audio/README.md`).
- **Adreno 740 GPU (`Vulkan0`) — Tier-1 Action Router:**
  - `odin-voice-router.service` (`127.0.0.1:8575`) serves our custom LoRA
    [`TechLuddite/Luddite-Voice-Router-Granite-350M`](https://huggingface.co/TechLuddite/Luddite-Voice-Router-Granite-350M)
    (`Q8_0`, 361 MB, ~231 MiB RSS, `-ngl 99 -fa on`) for sub-second casual
    desktop commands.
- **CPU (`voice-lite` container + isolated Omi Pocket-TTS) — VAD/Turn & Streaming TTS:**
  - With `--mask-cpu-stt`, `voice-lite` (`127.0.0.1:11438`) skips loading its
    duplicate ~1 GiB CPU Parakeet model and stays around ~150 MiB RSS.
  - Omi's `omarchy-omi-voice` (`libptts.so`, 62 MB `model.q8.gguf`) runs on
    Prime core `cpu7` (`RAYON_NUM_THREADS=1`, `nice +10`), delivering 20-26 ms
    time-to-first-audio at 7.1x RT without preempting PipeWire.
- **Escalation Agent — Pre-Warmed Claude Code:**
  - Complex coding, terminal, background-app, and general-knowledge turns
    escalate to a session-scoped warm Claude Code process (`TechLuddite/omarchy`
    branch `portal/omi-voice-stack` on top of Omi `004bdadef` + PR `#24949`).

## Architecture

- A user-owned Podman Quadlet drop-in
  (`~/.config/containers/systemd/omarchy-agent-local-model-parakeet-kokoro-voice.container.d/10-portal-stt-proxy.conf`)
  moves `voice-lite` from `127.0.0.1:11436` to `127.0.0.1:11438` (survives
  `omarchy-local-ai` image upgrades; zero changes to `/usr/share/omarchy/`).
- `odin-voice-stt-proxy.service` binds `127.0.0.1:11436` with the same Bearer
  key (`~/.config/omarchy/agent-local/key`):
  - `POST /v1/audio/transcriptions` -> wraps raw 16 kHz s16le PCM as WAV
    multipart and posts to Voxtype `[api]` (`127.0.0.1:8573`, Bearer key in
    `~/.config/voxtype/api-key`). If Voxtype returns `503` (hotkey dictation
    active) or is unreachable, falls back to `voice-lite` CPU STT when unmasked
    (or returns `503 {"error": "server busy"}` when masked).
  - `POST /v1/audio/speech` -> forwards to `odin-kokoro-hexagon.service`
    (`127.0.0.1:8574`, falling back to `voice-lite` if unavailable).
  - `/v1/audio/vad`, `/v1/audio/turn`, `GET /health`, `GET /props`,
    `GET /v1/models` -> pass through to `voice-lite`.
- Passing `--mask-cpu-stt` to `install-voice-stt-proxy.py` bind-mounts an empty
  read-only directory (`~/.local/share/odin-voice-stt-proxy/empty`) over
  `/models/voice/stt` in the Quadlet drop-in so `voice-lite` skips loading its
  duplicate ~1 GiB CPU Parakeet model.

## Prerequisites

- Voxtype `v1.4.1+` installed with `Environment="VOXTYPE_RUNTIME=legacy"` in
  `~/.config/systemd/user/voxtype.service.d/hexagon.conf` (preserves the
  `voxtype-gguf-worker` Hexagon `HTP0` worker).
- `omarchy voice setup` already completed (`parakeet-kokoro-voice` Quadlet
  present).

## Install, test, and rollback

```sh
# Pure loopback unit & integration tests (safe on any host; no microphone)
python3 -B -m unittest -v native/voice/test_voice_stt_proxy.py

# Install on the Portal (keep CPU fallback first, or pass --mask-cpu-stt to save ~1 GiB RAM)
python3 native/voice/install-voice-stt-proxy.py

# Roll back from the printed backup directory
python3 native/voice/install-voice-stt-proxy.py --rollback ~/.local/state/odin-voice-stt-proxy/<UTC stamp>
```

## Tier-1 Local Voice Action Router (`odin-voice-router.service`)

Runs our custom LoRA fine-tuned [`TechLuddite/Luddite-Voice-Router-Granite-350M`](https://huggingface.co/TechLuddite/Luddite-Voice-Router-Granite-350M) (`ibm-granite/granite-4.0-350m` `Q8_0`, 361 MB; source & evals in [`TechLuddite/Luddite-Voice-Router`](https://github.com/TechLuddite/Luddite-Voice-Router)) on the Adreno 740 GPU via Turnip Vulkan (`-ngl 99 -fa on`):

- **Accuracy (v3 `Q8_0`, `llama-server`):** **96.36% exact** (`95.55%` Omavoice E2E pass, **0.00%** false-positive side effects) on 247 strictly held-out unseen prompts, and **95.83% exact** on the 72-case anti-sticky multi-turn & out-of-scope stress suite (up from 22.22% in v2 and 29.15% zero-shot base).
- **Portal performance:** **584.7 ms p50** (`609.3 ms` mean, `~231 MiB RSS`), with `odin-voice-router-warmup` running via `ExecStartPost` to prime the shared ~1,480-token KV cache at startup so even the first voice turn after boot runs sub-second (~678 ms).
- **Wiring:** Registered via `~/.local/state/omarchy/voice-router.json` with `"brain": "agent claude"` in `~/.config/omarchy/voice.json`, escalating knowledge, coding, terminal, and named-app-close turns to the pre-warmed Claude Code session.

```sh
# Install model & systemd unit on the Portal
mkdir -p ~/.local/share/odin-voice-router/models ~/.local/bin ~/.config/systemd/user ~/.local/state/omarchy
# Place luddite-voice-router-granite-350m-Q8_0.gguf in ~/.local/share/odin-voice-router/models/
install -m 755 native/voice/odin-voice-router-warmup ~/.local/bin/odin-voice-router-warmup
install -m 644 native/voice/odin-voice-router.service ~/.config/systemd/user/odin-voice-router.service
systemctl --user daemon-reload && systemctl --user enable --now odin-voice-router.service
```
