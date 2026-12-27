#!/usr/bin/env python3
"""Install or roll back the Portal Omavoice Hexagon STT proxy (Stage V1 + Option O1).

Moves voice-lite behind a Podman Quadlet drop-in on 127.0.0.1:11438, starts
odin-voice-stt-proxy on 127.0.0.1:11436, ensures VOXTYPE_RUNTIME=legacy is set
in voxtype.service.d/hexagon.conf, and enables Voxtype's loopback [api] on
127.0.0.1:8573 so both dictation and Omavoice share the single resident 40x
Hexagon HTP0 Parakeet worker.
"""
from __future__ import annotations

import argparse
import ast
import datetime
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import time

QUADLET_UNIT = "omarchy-agent-local-model-parakeet-kokoro-voice"
PROXY_UNIT = "odin-voice-stt-proxy.service"
KOKORO_UNIT = "odin-kokoro-hexagon.service"
VOXTYPE_UNIT = "voxtype.service"
VOXTYPE_API_PORT = 8573


def run(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, check=check, capture_output=True, text=True, timeout=30)


def ensure_legacy_runtime_line(content: str) -> str:
    if 'VOXTYPE_RUNTIME=' in content:
        return content
    lines = content.rstrip("\n").splitlines()
    if not any(line.strip() == "[Service]" for line in lines):
        lines.insert(0, "[Service]")
    lines.append('Environment="VOXTYPE_RUNTIME=legacy"')
    return "\n".join(lines) + "\n"


def render_quadlet_dropin(*, mask_cpu_stt: bool, mask_cpu_tts: bool = False) -> str:
    lines = [
        "# Portal Option O1: move voice-lite behind odin-voice-stt-proxy on 127.0.0.1:11438.",
        "[Container]",
        "PublishPort=",
        "PublishPort=127.0.0.1:11438:8086",
    ]
    if mask_cpu_stt:
        # Bind an empty read-only dir over /models/voice/stt so voice-lite skips CPU Parakeet (~1 GiB RAM saved).
        lines.append("Volume=%h/.local/share/odin-voice-stt-proxy/empty:/models/voice/stt:ro")
    if mask_cpu_tts:
        # Bind an empty read-only dir over /models/voice/tts when odin-kokoro-hexagon serves TTS on HTP0.
        lines.append("Volume=%h/.local/share/odin-voice-stt-proxy/empty:/models/voice/tts:ro")
    return "\n".join(lines) + "\n"


def atomic_write(dest: Path, data: bytes | str, mode: int) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".odin-install-tmp")
    tmp.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
    tmp.chmod(mode)
    tmp.replace(dest)


def install(*, mask_cpu_stt: bool, mask_cpu_tts: bool = False, enable_hexagon_tts: bool = False) -> int:
    if os.geteuid() == 0:
        raise SystemExit("Run as the desktop user")
    home = Path.home()
    source = Path(__file__).resolve().parent
    use_kokoro = enable_hexagon_tts or mask_cpu_tts

    quadlet_base = home / f".config/containers/systemd/{QUADLET_UNIT}.container"
    if not quadlet_base.is_file():
        raise SystemExit(f"Omavoice Quadlet not found ({quadlet_base}); run `omarchy voice setup` first")
    key_file = home / ".config/omarchy/agent-local/key"
    if not key_file.is_file():
        raise SystemExit(f"Omarchy local-ai key missing ({key_file})")
    hexagon_dropin = home / ".config/systemd/user/voxtype.service.d/hexagon.conf"
    if not hexagon_dropin.is_file():
        raise SystemExit(f"Voxtype Hexagon drop-in missing ({hexagon_dropin})")

    kokoro_bin = home / ".local/lib/odin-kokoro-hexagon/llama-server"
    kokoro_model = home / ".local/share/odin-kokoro-hexagon/models/Kokoro-82M-F32.gguf"
    kokoro_mmproj = home / ".local/share/odin-kokoro-hexagon/models/mmproj-Kokoro-82M-F16.gguf"
    if use_kokoro:
        for required in (kokoro_bin, kokoro_model, kokoro_mmproj):
            if not required.is_file():
                raise SystemExit(f"Hexagon Kokoro TTS file missing ({required})")

    # Validate proxy script syntax before changing anything.
    proxy_src = source / "odin-voice-stt-proxy"
    unit_src = source / PROXY_UNIT
    kokoro_unit_src = source / KOKORO_UNIT
    ast.parse(proxy_src.read_text(encoding="utf-8"), filename=str(proxy_src))

    runtime_dir = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
    state_file = runtime_dir / "voxtype/state"
    if state_file.is_file() and state_file.read_text(encoding="utf-8").strip() != "idle":
        raise SystemExit("Voxtype is busy; retry while dictation is idle")

    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = home / ".local/state/odin-voice-stt-proxy" / stamp
    backup.mkdir(parents=True, mode=0o700)

    voxtype_cfg = home / ".config/voxtype/config.toml"
    voxtype_key = home / ".config/voxtype/api-key"
    quadlet_dropin = home / f".config/containers/systemd/{QUADLET_UNIT}.container.d/10-portal-stt-proxy.conf"
    proxy_bin = home / ".local/bin/odin-voice-stt-proxy"
    proxy_unit_dest = home / f".config/systemd/user/{PROXY_UNIT}"
    kokoro_unit_dest = home / f".config/systemd/user/{KOKORO_UNIT}"

    tracked = [voxtype_cfg, voxtype_key, hexagon_dropin, quadlet_dropin, proxy_bin, proxy_unit_dest, kokoro_unit_dest]
    records = []
    for path in tracked:
        rel = str(path.relative_to(home))
        saved = backup / "files" / rel
        existed = path.exists() or path.is_symlink()
        if existed:
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, saved, follow_symlinks=False)
        records.append({"path": rel, "existed": existed})
    atomic_write(backup / "paths.json", json.dumps(records, indent=2) + "\n", 0o600)

    try:
        if not voxtype_key.exists():
            atomic_write(voxtype_key, secrets.token_hex(32) + "\n", 0o600)
        else:
            voxtype_key.chmod(0o600)

        atomic_write(hexagon_dropin, ensure_legacy_runtime_line(hexagon_dropin.read_text(encoding="utf-8")), 0o644)
        atomic_write(proxy_bin, proxy_src.read_bytes(), 0o755)
        atomic_write(proxy_unit_dest, unit_src.read_bytes(), 0o644)
        if use_kokoro:
            atomic_write(kokoro_unit_dest, kokoro_unit_src.read_bytes(), 0o644)
        if mask_cpu_stt or mask_cpu_tts:
            empty_dir = home / ".local/share/odin-voice-stt-proxy/empty"
            empty_dir.mkdir(parents=True, exist_ok=True, mode=0o755)
        atomic_write(quadlet_dropin, render_quadlet_dropin(mask_cpu_stt=mask_cpu_stt, mask_cpu_tts=mask_cpu_tts), 0o644)

        for key, value in (
            ("api.enabled", "true"),
            ("api.host", "127.0.0.1"),
            ("api.port", str(VOXTYPE_API_PORT)),
            ("api.api_key_file", str(voxtype_key)),
        ):
            run("voxtype", "config", "set", key, value)

        run("systemctl", "--user", "daemon-reload")
        run("systemctl", "--user", "restart", VOXTYPE_UNIT)
        if use_kokoro:
            run("systemctl", "--user", "enable", KOKORO_UNIT)
            run("systemctl", "--user", "restart", KOKORO_UNIT)
        run("systemctl", "--user", "restart", f"{QUADLET_UNIT}.service")
        run("systemctl", "--user", "enable", PROXY_UNIT)
        run("systemctl", "--user", "restart", PROXY_UNIT)

        deadline = time.monotonic() + 25.0
        while time.monotonic() < deadline:
            probe = run(str(proxy_bin), "--health-check", "http://127.0.0.1:11436/health", "--api-key-file", str(key_file), check=False)
            if probe.returncode == 0:
                if not use_kokoro:
                    break
                tts_probe = run(str(proxy_bin), "--health-check", "http://127.0.0.1:8574/health", "--api-key-file", str(key_file), check=False)
                if tts_probe.returncode == 0:
                    break
            time.sleep(0.5)
        else:
            raise RuntimeError("odin-voice-stt-proxy (or odin-kokoro-hexagon) did not become healthy")
    except BaseException:
        rollback(backup)
        raise

    print(f"Installed odin-voice-stt-proxy (mask_cpu_stt={mask_cpu_stt}, mask_cpu_tts={mask_cpu_tts}, hexagon_tts={use_kokoro}). Backup: {backup}")
    return 0


def rollback(backup: Path) -> int:
    home = Path.home()
    records = json.loads((backup / "paths.json").read_text(encoding="utf-8"))
    run("systemctl", "--user", "disable", "--now", PROXY_UNIT, check=False)
    run("systemctl", "--user", "disable", "--now", KOKORO_UNIT, check=False)
    for item in reversed(records):
        target = home / item["path"]
        saved = backup / "files" / item["path"]
        target.unlink(missing_ok=True)
        if item["existed"] and (saved.exists() or saved.is_symlink()):
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(saved, target, follow_symlinks=False)
    run("systemctl", "--user", "daemon-reload", check=False)
    run("systemctl", "--user", "restart", VOXTYPE_UNIT, check=False)
    run("systemctl", "--user", "restart", f"{QUADLET_UNIT}.service", check=False)
    print(f"Rolled back odin-voice-stt-proxy from {backup}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mask-cpu-stt", action="store_true", help="Mask duplicate CPU Parakeet in voice-lite to save ~1 GiB RAM")
    parser.add_argument("--mask-cpu-tts", action="store_true", help="Mask duplicate CPU Kokoro in voice-lite and enable Hexagon HTP0 Kokoro TTS")
    parser.add_argument("--enable-hexagon-tts", action="store_true", help="Enable Hexagon HTP0 Kokoro TTS while keeping voice-lite CPU Kokoro as fallback")
    parser.add_argument("--rollback", type=Path, help="Restore a previous backup directory")
    args = parser.parse_args(argv)
    if args.rollback:
        return rollback(args.rollback)
    return install(mask_cpu_stt=args.mask_cpu_stt, mask_cpu_tts=args.mask_cpu_tts, enable_hexagon_tts=args.enable_hexagon_tts)


if __name__ == "__main__":
    raise SystemExit(main())
