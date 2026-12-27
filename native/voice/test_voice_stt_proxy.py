"""Mocked loopback integration and security tests for odin-voice-stt-proxy."""
from __future__ import annotations

import importlib.machinery
import http.server
import io
import json
from pathlib import Path
import struct
import tempfile
import threading
import unittest
import wave

PROXY_PATH = Path(__file__).resolve().parent / "odin-voice-stt-proxy"
proxy = importlib.machinery.SourceFileLoader("odin_voice_stt_proxy", str(PROXY_PATH)).load_module()

INSTALLER_PATH = Path(__file__).resolve().parent / "install-voice-stt-proxy.py"
installer = importlib.machinery.SourceFileLoader("install_voice_stt_proxy", str(INSTALLER_PATH)).load_module()


def sample_pcm(seconds: float = 0.25, rate: int = 16000) -> bytes:
    n = int(seconds * rate)
    return struct.pack(f"<{n}h", *([1000, -1000] * (n // 2)))


class _FakeVoiceLite:
    def __init__(self, key: str, *, stt_masked: bool = False, tts_masked: bool = False) -> None:
        self.key = key
        self.stt_masked = stt_masked
        self.tts_masked = tts_masked
        self.requests: list[tuple[str, str, bytes]] = []
        parent = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, fmt, *args):
                pass

            def _send_json(self, code: int, payload: dict, extra: dict[str, str] | None = None):
                body = json.dumps(payload).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                if self.headers.get("Authorization") != f"Bearer {parent.key}":
                    return self._send_json(401, {"error": "unauthorized"})
                parent.requests.append(("GET", self.path, b""))
                if self.path == "/health":
                    return self._send_json(200, {"status": "ok"})
                if self.path == "/props":
                    models = {
                        "stt": [] if parent.stt_masked else ["stt/encoder.int8.onnx"],
                        "tts": [] if parent.tts_masked else ["tts/model.onnx"],
                        "vad": ["silero.onnx"],
                        "turn": ["turn.onnx"],
                    }
                    payload = {
                        "models": models,
                        "backend": "lite",
                        "sample_rate": 24000,
                        "tts_languages": [] if parent.tts_masked else ["en"],
                        "voice_presets": [] if parent.tts_masked else ["woman", "man"],
                    }
                    if not parent.tts_masked:
                        payload["voices"] = ["af_heart", "am_michael"]
                    return self._send_json(200, payload)
                return self._send_json(404, {"error": "not found"})

            def do_POST(self):
                if self.headers.get("Authorization") != f"Bearer {parent.key}":
                    return self._send_json(401, {"error": "unauthorized"})
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                parent.requests.append(("POST", self.path, body))
                if self.path.startswith("/v1/audio/transcriptions"):
                    if parent.stt_masked:
                        return self._send_json(503, {"error": "stt model not loaded"})
                    return self._send_json(200, {"text": "cpu fallback transcript", "elapsed_ms": 120.0})
                if self.path == "/v1/audio/speech":
                    if parent.tts_masked:
                        return self._send_json(503, {"error": "tts model not loaded"})
                    pcm = b"\x01\x02\x03\x04"
                    self.send_response(200)
                    self.send_header("Content-Type", "audio/pcm; rate=24000; channels=1")
                    self.send_header("Content-Length", str(len(pcm)))
                    self.send_header("X-Sample-Rate", "24000")
                    self.send_header("X-Elapsed-Ms", "12.5")
                    self.end_headers()
                    self.wfile.write(pcm)
                    return
                if self.path.startswith("/v1/audio/vad"):
                    return self._send_json(200, {"prob": 0.91, "speech": True, "pending": False})
                if self.path.startswith("/v1/audio/turn"):
                    return self._send_json(200, {"complete": True, "probability": 0.88, "elapsed_ms": 4.0})
                return self._send_json(404, {"error": "not found"})

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class _FakeVoxtypeApi:
    def __init__(self, key: str, *, status_code: int = 200, text: str = "hexagon transcript") -> None:
        self.key = key
        self.status_code = status_code
        self.text = text
        self.received_wavs: list[bytes] = []
        self.received_bodies: list[bytes] = []
        parent = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, fmt, *args):
                pass

            def do_POST(self):
                if parent.key and self.headers.get("Authorization") != f"Bearer {parent.key}":
                    body = json.dumps({"error": {"message": "unauthorized"}}).encode("utf-8")
                    self.send_response(401)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b""
                parent.received_bodies.append(raw)
                wav_data = proxy.extract_multipart_file(raw, self.headers.get("Content-Type", ""))
                if wav_data is not None:
                    parent.received_wavs.append(wav_data)
                if parent.status_code != 200:
                    body = json.dumps({"error": {"message": "busy"}}).encode("utf-8")
                    self.send_response(parent.status_code)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                body = json.dumps({"text": parent.text}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class _FakeKokoroServer:
    def __init__(self, key: str, *, status_code: int = 200, pcm: bytes = b"\x10\x20\x30\x40") -> None:
        self.key = key
        self.status_code = status_code
        self.pcm = pcm
        self.requests: list[dict] = []
        parent = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, fmt, *args):
                pass

            def do_GET(self):
                if parent.key and self.headers.get("Authorization") != f"Bearer {parent.key}":
                    body = json.dumps({"error": "unauthorized"}).encode("utf-8")
                    self.send_response(401)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if self.path == "/props":
                    body = json.dumps({"voices": ["af_heart", "am_michael", "bf_emma"]}).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                self.send_response(404)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def do_POST(self):
                if parent.key and self.headers.get("Authorization") != f"Bearer {parent.key}":
                    body = json.dumps({"error": "unauthorized"}).encode("utf-8")
                    self.send_response(401)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length) if length else b""
                payload = json.loads(raw.decode("utf-8"))
                parent.requests.append(payload)
                if parent.status_code != 200:
                    body = json.dumps({"error": {"message": "tts busy"}}).encode("utf-8")
                    self.send_response(parent.status_code)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                ctype = "audio/wav" if payload.get("response_format") == "wav" else "audio/pcm;rate=24000;encoding=signed-int;bits=16"
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(parent.pcm)))
                self.end_headers()
                self.wfile.write(parent.pcm)

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class LoopbackGuardsTests(unittest.TestCase):
    def test_rejects_non_loopback_endpoints(self):
        self.assertTrue(proxy.is_loopback_host("127.0.0.1"))
        self.assertTrue(proxy.is_loopback_host("localhost"))
        self.assertTrue(proxy.is_loopback_host("::1"))
        self.assertFalse(proxy.is_loopback_host("0.0.0.0"))
        self.assertFalse(proxy.is_loopback_host("192.168.1.5"))
        with self.assertRaises(ValueError):
            proxy.parse_loopback_url("http://192.168.1.5:8573", "--voxtype-api")
        with self.assertRaises(ValueError):
            proxy.parse_loopback_url("https://127.0.0.1:8573", "--voxtype-api")

    def test_installer_helpers(self):
        base = '[Service]\nEnvironment="VOXTYPE_GGUF_WORKER=%h/.local/lib/voxtype-hexagon/voxtype-gguf-worker"\n'
        updated = installer.ensure_legacy_runtime_line(base)
        self.assertIn('Environment="VOXTYPE_RUNTIME=legacy"', updated)
        self.assertEqual(installer.ensure_legacy_runtime_line(updated), updated)

        dropin_fallback = installer.render_quadlet_dropin(mask_cpu_stt=False)
        self.assertIn("PublishPort=127.0.0.1:11438:8086", dropin_fallback)
        self.assertNotIn("/models/voice/stt", dropin_fallback)

        dropin_masked = installer.render_quadlet_dropin(mask_cpu_stt=True)
        self.assertIn("Volume=%h/.local/share/odin-voice-stt-proxy/empty:/models/voice/stt:ro", dropin_masked)
        self.assertNotIn("/models/voice/tts", dropin_masked)

        dropin_both = installer.render_quadlet_dropin(mask_cpu_stt=True, mask_cpu_tts=True)
        self.assertIn("Volume=%h/.local/share/odin-voice-stt-proxy/empty:/models/voice/tts:ro", dropin_both)

        self.assertEqual(proxy.resolve_kokoro_voice("woman"), "af_heart")
        self.assertEqual(proxy.resolve_kokoro_voice("man"), "am_michael")
        self.assertEqual(proxy.resolve_kokoro_voice("alloy"), "af_heart")
        self.assertEqual(proxy.resolve_kokoro_voice("onyx"), "am_michael")
        self.assertEqual(proxy.resolve_kokoro_voice("bf_emma"), "bf_emma")
        self.assertEqual(proxy.resolve_kokoro_voice(""), "af_heart")


class ProxyIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.voice_key = "test-voice-key-123"
        self.voxtype_key = "test-voxtype-key-456"
        self.voice_lite = _FakeVoiceLite(self.voice_key)
        self.voxtype = _FakeVoxtypeApi(self.voxtype_key)
        cfg = proxy.ProxyConfig(
            voice_lite=("127.0.0.1", self.voice_lite.port, ""),
            voxtype_api=("127.0.0.1", self.voxtype.port, ""),
            voice_key=self.voice_key,
            voxtype_key=self.voxtype_key,
        )
        self.server = proxy.ProxyHTTPServer(("127.0.0.1", 0), proxy.make_handler(cfg))
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.voxtype.close()
        self.voice_lite.close()

    def _auth(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.voice_key}"}

    def test_requires_valid_bearer_key(self):
        status, _, _ = proxy.http_request("127.0.0.1", self.port, "GET", "/health")
        self.assertEqual(status, 401)
        status, _, _ = proxy.http_request("127.0.0.1", self.port, "GET", "/health", headers={"Authorization": "Bearer wrong"})
        self.assertEqual(status, 401)

    def test_pcm_transcriptions_route_to_voxtype_as_valid_wav(self):
        pcm = sample_pcm(0.25, 16000)
        status, _, data = proxy.http_request(
            "127.0.0.1",
            self.port,
            "POST",
            "/v1/audio/transcriptions?sample_rate=16000&language=en",
            body=pcm,
            headers={**self._auth(), "Content-Type": "application/octet-stream"},
        )
        self.assertEqual(status, 200)
        payload = json.loads(data)
        self.assertEqual(payload["text"], "hexagon transcript")
        self.assertEqual(payload["stt_backend"], "voxtype-hexagon")
        self.assertEqual(len(self.voxtype.received_wavs), 1)
        with wave.open(io.BytesIO(self.voxtype.received_wavs[0]), "rb") as wf:
            self.assertEqual(wf.getnchannels(), 1)
            self.assertEqual(wf.getsampwidth(), 2)
            self.assertEqual(wf.getframerate(), 16000)
            self.assertEqual(wf.readframes(wf.getnframes()), pcm)
        self.assertIn(b'name="language"\r\n\r\nen\r\n', self.voxtype.received_bodies[0])
        self.assertEqual(self.voice_lite.requests, [])

    def test_busy_voxtype_falls_back_to_voice_lite_cpu_stt(self):
        self.voxtype.status_code = 503
        status, _, data = proxy.http_request(
            "127.0.0.1",
            self.port,
            "POST",
            "/v1/audio/transcriptions?sample_rate=16000",
            body=sample_pcm(),
            headers={**self._auth(), "Content-Type": "application/octet-stream"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data)["text"], "cpu fallback transcript")

    def test_busy_voxtype_with_masked_cpu_stt_returns_server_busy(self):
        self.voxtype.status_code = 503
        self.voice_lite.stt_masked = True
        status, _, data = proxy.http_request(
            "127.0.0.1",
            self.port,
            "POST",
            "/v1/audio/transcriptions?sample_rate=16000",
            body=sample_pcm(),
            headers={**self._auth(), "Content-Type": "application/octet-stream"},
        )
        self.assertEqual(status, 503)
        self.assertEqual(json.loads(data), {"error": "server busy"})

    def test_props_and_speech_vad_turn_pass_through(self):
        self.voice_lite.stt_masked = True
        status, _, data = proxy.http_request("127.0.0.1", self.port, "GET", "/props", headers=self._auth())
        self.assertEqual(status, 200)
        props = json.loads(data)
        self.assertEqual(props["stt_proxy"], "voxtype-api")
        self.assertEqual(props["models"]["stt"], ["voxtype-hexagon-api"])

        status, headers, pcm = proxy.http_request(
            "127.0.0.1",
            self.port,
            "POST",
            "/v1/audio/speech",
            body=json.dumps({"input": "hello", "voice": "woman", "response_format": "pcm"}).encode("utf-8"),
            headers={**self._auth(), "Content-Type": "application/json"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(headers["x-sample-rate"], "24000")
        self.assertEqual(pcm, b"\x01\x02\x03\x04")

        status, _, vad = proxy.http_request(
            "127.0.0.1",
            self.port,
            "POST",
            "/v1/audio/vad",
            body=sample_pcm(0.032),
            headers={**self._auth(), "Content-Type": "application/octet-stream", "X-Voice-Session": "s1"},
        )
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(vad)["speech"])

    def test_health_check_cli_helper(self):
        with tempfile.TemporaryDirectory() as tmp:
            key_path = Path(tmp) / "key"
            key_path.write_text(self.voice_key, encoding="utf-8")
            self.assertEqual(proxy.run_health_check(f"http://127.0.0.1:{self.port}/health", str(key_path)), 0)
            key_path.write_text("bad-key", encoding="utf-8")
            self.assertEqual(proxy.run_health_check(f"http://127.0.0.1:{self.port}/health", str(key_path)), 1)


class HexagonTtsProxyTests(unittest.TestCase):
    def setUp(self):
        self.voice_key = "test-voice-key-123"
        self.voxtype_key = "test-voxtype-key-456"
        self.voice_lite = _FakeVoiceLite(self.voice_key, stt_masked=True, tts_masked=True)
        self.voxtype = _FakeVoxtypeApi(self.voxtype_key)
        self.kokoro = _FakeKokoroServer(self.voice_key)
        cfg = proxy.ProxyConfig(
            voice_lite=("127.0.0.1", self.voice_lite.port, ""),
            voxtype_api=("127.0.0.1", self.voxtype.port, ""),
            voice_key=self.voice_key,
            voxtype_key=self.voxtype_key,
            tts_upstream=("127.0.0.1", self.kokoro.port, ""),
            tts_key=self.voice_key,
        )
        self.server = proxy.ProxyHTTPServer(("127.0.0.1", 0), proxy.make_handler(cfg))
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.kokoro.close()
        self.voxtype.close()
        self.voice_lite.close()

    def _auth(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.voice_key}"}

    def test_speech_routes_to_hexagon_kokoro_with_pcm16_and_preset_mapping(self):
        status, headers, data = proxy.http_request(
            "127.0.0.1",
            self.port,
            "POST",
            "/v1/audio/speech",
            body=json.dumps({"input": "Hello Portal", "voice": "woman", "speed": 1.08, "response_format": "pcm"}).encode("utf-8"),
            headers={**self._auth(), "Content-Type": "application/json"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(data, b"\x10\x20\x30\x40")
        self.assertEqual(headers["x-sample-rate"], "24000")
        self.assertEqual(headers["x-tts-backend"], "kokoro-hexagon")
        self.assertEqual(headers["content-type"], "audio/pcm; rate=24000; channels=1")
        self.assertEqual(len(self.kokoro.requests), 1)
        self.assertEqual(
            self.kokoro.requests[0],
            {"input": "Hello Portal", "voice": "af_heart", "response_format": "pcm", "speed": 1.08},
        )
        self.assertEqual(self.voice_lite.requests, [])

    def test_props_advertises_hexagon_tts_and_voices_when_cpu_tts_masked(self):
        status, _, data = proxy.http_request("127.0.0.1", self.port, "GET", "/props", headers=self._auth())
        self.assertEqual(status, 200)
        props = json.loads(data)
        self.assertEqual(props["models"]["tts"], ["kokoro-82m-hexagon"])
        self.assertEqual(props["tts_proxy"], "kokoro-hexagon")
        self.assertEqual(props["tts_languages"], ["en"])
        self.assertEqual(props["voice_presets"], ["woman", "man"])
        self.assertEqual(props["voices"], ["af_heart", "am_michael", "bf_emma"])

    def test_tts_503_falls_back_to_voice_lite_when_cpu_tts_unmasked(self):
        self.kokoro.status_code = 503
        self.voice_lite.tts_masked = False
        status, headers, data = proxy.http_request(
            "127.0.0.1",
            self.port,
            "POST",
            "/v1/audio/speech",
            body=json.dumps({"input": "Fallback check", "voice": "man", "response_format": "pcm"}).encode("utf-8"),
            headers={**self._auth(), "Content-Type": "application/json"},
        )
        self.assertEqual(status, 200)
        self.assertEqual(data, b"\x01\x02\x03\x04")
        self.assertEqual(headers["x-sample-rate"], "24000")


if __name__ == "__main__":
    unittest.main()
