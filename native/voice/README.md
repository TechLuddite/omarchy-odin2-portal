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
