# Portal Omavoice Hexagon STT proxy (Stage V1 + Option O1)

Routes Omavoice's speech-to-text requests (`/v1/audio/transcriptions`) through
the Portal's resident **Voxtype `v1.4.1+` `[api]`** backed by our 40x RT
Qualcomm Hexagon v73 `HTP0` Parakeet worker, while keeping Omarchy's stock
`voice-lite` container responsible for Kokoro-82M TTS, Silero VAD v5, and
Smart Turn v3.2.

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
  - `POST /v1/audio/speech`, `/v1/audio/vad`, `/v1/audio/turn`, `GET /health`,
    `GET /props`, `GET /v1/models` -> pass through to `voice-lite`.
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

Runs our custom LoRA fine-tuned [`TechLuddite/Luddite-Voice-Router-Granite-350M`](https://huggingface.co/TechLuddite/Luddite-Voice-Router-Granite-350M) (`ibm-granite/granite-4.0-350m` `Q8_0`, 361 MB) on the Adreno 740 GPU via Turnip Vulkan (`-ngl 99 -fa on`), completing the Portal's 3-processor voice stack:

- **Hexagon v73 NPU (`HTP0`):** Parakeet STT (`voxtype.service` on `127.0.0.1:8573`, 40x RT) + Kokoro-82M TTS (`odin-kokoro-hexagon.service` on `127.0.0.1:8574`, 0 splits, 2.57x RT).
- **Adreno 740 GPU (`Vulkan0`):** `odin-voice-router.service` on `127.0.0.1:8575` (**584.7 ms p50**, **228 MiB RSS**, **95.14% exact accuracy** & **0.00% false-positive side effects** across 247 held-out unseen prompts). `odin-voice-router-warmup` runs via `ExecStartPost` to prime the shared ~1,480-token KV cache at startup so even the first voice turn after boot runs sub-second (~678 ms).
- **Escalation Agent (Warm Session Claude Code):** Registered via `~/.local/state/omarchy/voice-router.json` with `"brain": "local"` in `~/.config/omarchy/voice.json`, escalating knowledge/coding/repo turns to a pre-warmed session-scoped Claude Code CLI (`TechLuddite/omarchy` branch `feat/voice-warm-claude-session`).

```sh
# Install model & systemd unit on the Portal
mkdir -p ~/.local/share/odin-voice-router/models ~/.local/bin ~/.config/systemd/user ~/.local/state/omarchy
# Place luddite-voice-router-granite-350m-Q8_0.gguf in ~/.local/share/odin-voice-router/models/
install -m 755 native/voice/odin-voice-router-warmup ~/.local/bin/odin-voice-router-warmup
install -m 644 native/voice/odin-voice-router.service ~/.config/systemd/user/odin-voice-router.service
systemctl --user daemon-reload && systemctl --user enable --now odin-voice-router.service
```
