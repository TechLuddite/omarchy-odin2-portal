# C044: Allow Omavoice to route STT to a local OpenAI-compatible endpoint

Target: [omacom/omarchy](https://github.com/omacom/omarchy) (`quattro`)
Status: Submitted 2026-12-26 as [omacom/omarchy#24949](https://github.com/omacom/omarchy/pull/24949) (`OPEN`, `MERGEABLE`) from `TechLuddite/omarchy` branch `feat/voice-stt-endpoint` (rebased onto Omi `quattro` `004bdadef` on 2026-12-29, head `a2dcec0a9` addressing Greptile's post-rebase `hearing.ENDPOINT` doctor check).

## Problem

Users running both Omarchy's official Voxtype `1.4.0+` dictation backend (which ships a loopback OpenAI-compatible `[api]` server on `/v1/audio/transcriptions` backed by its resident model on CUDA, ROCm, Vulkan, OpenVINO, Hexagon NPU, or CPU) and Omavoice (`voice-lite`) currently have to load and run two separate STT models, costing ~1.7 GB of duplicate RAM and preventing Omavoice from reusing Voxtype's hardware-accelerated STT.

## Scope and changes

- `default/voice/omarchy_voice/client.py`:
  - Add `ExternalSTTEndpoint`, `discover_external_stt()`, and `describe_external_stt()` reading optional `stt_endpoint`, `stt_api_key_file`, and `stt_model` from `~/.config/omarchy/voice.json` (or `OMARCHY_VOICE_STT_URL`, `OMARCHY_VOICE_STT_API_KEY_FILE`, `OMARCHY_VOICE_STT_MODEL`).
  - Enforce loopback-only `http://` endpoints (`_is_safe_local_endpoint`), normalize bare `http://127.0.0.1:<port>` URLs to `/v1`, and reject symlink, non-regular, or unowned key files.
  - Add an optional dedicated keep-alive channel on `VoiceAPIClient` (torn down on `abort_all()` and `close()`) that wraps 16 kHz s16le PCM as a 44-byte RIFF/WAVE `multipart/form-data` upload to `POST /v1/audio/transcriptions`.
  - Surface `401`/`403` auth errors and `4xx` errors directly, skip fallback after client abort/close, and fall back automatically to the primary `voice-lite` STT only on busy/transient (`429`/`5xx`/transport) errors.
- `default/voice/omarchy_voice/engine.py` and `default/voice/omarchy_voice/__main__.py`:
  - Pass `external_stt` in `run_live_session()` for local sessions only (skipping local override on paired remote voice servers).
  - Report `stt_override` metadata (never the key text) in `omarchy voice doctor` (text and `--json`).
- `test/shell.d/voice-test.sh`:
  - Regression coverage for non-loopback rejection, symlink key refusal, bare URL normalization, WAV multipart + Bearer auth forwarding, `401` raise, `503` fallback, and aborted-client non-fallback.

## Overlap check, 2026-12-26

Checked open PRs and issues on `omacom/omarchy` against `quattro` `ee07af0d3`: no competing PR or issue adds an external local OpenAI STT override to Omavoice.

## Verification, 2026-12-26

- `bash test/shell.d/voice-test.sh`: passed (`exit=0`) at `fae12514e`.
- Live hardware verification on the reference Portal (`odin2`, temporary `PYTHONPATH`, zero edits to `/usr/share/omarchy/`):
  - `omarchy-voice doctor` reported `STT override: http://127.0.0.1:8573/v1 (model=whisper-1, auth=key)`.
  - `VoiceAPIClient` synthesized speech via masked `voice-lite` (`127.0.0.1:11438`, `models.stt == []`) and transcribed it directly through Voxtype `1.4.1` Hexagon `HTP0` `[api]` (`127.0.0.1:8573`) with no proxy in between.
- Portal interim adapter until upstream merges: `native/voice/odin-voice-stt-proxy` (merged in `TechLuddite/omarchy-odin2-portal#30`).
