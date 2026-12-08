#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Install and manage the Odin 2 Portal native llama-server OpenAI router.

Runs as the desktop user on the AYN Odin 2 Portal:

    install-llama-router.py install [--port 8088] [--refresh-preset] [--dry-run]
    install-llama-router.py status  [--port 8088]
    install-llama-router.py remove  [--port 8088]

Installs:
- ~/.config/systemd/user/odin-llama-router.service (pinned to SM8550 big cores 3-7)
- ~/.config/odin-inference/models.ini (generated from local GGUF files on first install)

Backs up replaced files under ~/.local/state/odin-inference/<UTC stamp>/ before
writing atomically, reloads systemd --user, and reads back /v1/models.
"""
import argparse
import datetime
import hashlib
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

SERVICE_NAME = "odin-llama-router.service"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8088
DEFAULT_BINARY_CANDIDATES = (
    Path.home() / "Projects/llama.cpp/build-vk-kleidi/bin/llama-server",
    Path.home() / ".local/bin/llama-server",
    Path("/usr/local/bin/llama-server"),
)
DEFAULT_MODEL_ROOTS = (
    Path.home() / "Models",
    Path.home() / ".lmstudio/models",
    Path.home() / ".cache/portal-ai-bench/models",
    Path.home() / ".local/share/odin-inference/models",
)

# Filenames to skip when auto-discovering standalone chat/completion GGUFs.
SKIP_PREFIXES = ("mmproj", "dspark-")
SHARD_RE = re.compile(r"-(\d{5})-of-(\d{5})\.gguf$", re.IGNORECASE)

# Human-readable metadata for pi (~/.pi/agent/models.json) provider sync.
PI_MODEL_META = {
    "lfm2.5-8b-a1b": ("LFM2.5 8B-A1B MoE (CPU 30t/s)", False, 8192, 4096),
    "lfm2.5-8b-a1b-vk": ("LFM2.5 8B-A1B MoE (Turnip Vulkan)", False, 8192, 4096),
    "qwen4-35b-a3b": ("Qwen4 35B-A3B UD-IQ1_S (Hybrid lazy-mode)", True, 16384, 8192),
    "qwen4-35b-a3b-cpu": ("Qwen4 35B-A3B UD-IQ1_S (CPU lazy-mode)", True, 16384, 8192),
    "inkling-2-mini": ("Inkling 2 Mini IQ2_S (Hybrid)", True, 16384, 8192),
    "inkling-2-mini-cpu": ("Inkling 2 Mini IQ2_S (CPU)", True, 16384, 8192),
    "gemma-4-e4b": ("Gemma 4 E4B Q4_K_M (Hybrid)", True, 8192, 4096),
    "gemma-4-e4b-vk": ("Gemma 4 E4B Q4_K_M (Turnip Vulkan)", True, 8192, 4096),
    "qwen3.5-4b": ("Qwen3.5 4B Q4_0 (CPU KleidiAI)", True, 8192, 4096),
    "qwen3.5-4b-vk": ("Qwen3.5 4B Q4_0 (Turnip Vulkan)", True, 8192, 4096),
    "qwen3.5-4b-q4km": ("Qwen3.5 4B Q4_K_M (Hybrid)", True, 8192, 4096),
    "granite-4.0-h-tiny": ("Granite 4.0 H-Tiny Q4_0 (CPU 27t/s)", False, 8192, 4096),
    "granite-4.0-h-tiny-vk": ("Granite 4.0 H-Tiny Q4_0 (Turnip Vulkan)", False, 8192, 4096),
    "nemotron-3.5-bolt-e4b": ("Nemotron 3.5 Bolt E4B (Hybrid)", True, 8192, 4096),
    "nemotron-3.5-bolt-e4b-vk": ("Nemotron 3.5 Bolt E4B (Turnip Vulkan)", True, 8192, 4096),
    "bonsai-27b": ("Bonsai 27B Q1_0 (Turnip Vulkan)", False, 4096, 2048),
}

# Curated SM8550 Portal presets keyed by exact GGUF basename.
# Each entry maps to one or more (section_name, extra_options) definitions.
CURATED_PRESETS = {
    "Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf": [
        (
            "qwen4-35b-a3b",
            {
                "n-gpu-layers": "0",
                "lazy-mode": "on",
                "cache-type-k": "q8_0",
                "cache-type-v": "q8_0",
                "ctx-size": "16384",
                "temp": "1.0",
                "top-p": "0.95",
                "top-k": "20",
            },
        ),
        (
            "qwen4-35b-a3b-cpu",
            {
                "device": "none",
                "n-gpu-layers": "0",
                "lazy-mode": "on",
                "cache-type-k": "q8_0",
                "cache-type-v": "q8_0",
                "ctx-size": "16384",
                "temp": "1.0",
                "top-p": "0.95",
                "top-k": "20",
            },
        ),
    ],
    "Inkling-2-Mini-GSQ-RCO-IQ2_S.gguf": [
        (
            "inkling-2-mini",
            {
                "n-gpu-layers": "0",
                "cache-type-k": "q8_0",
                "cache-type-v": "q8_0",
                "ctx-size": "16384",
                "temp": "1.0",
                "top-p": "1.0",
                "top-k": "0",
            },
        ),
        (
            "inkling-2-mini-cpu",
            {
                "device": "none",
                "n-gpu-layers": "0",
                "cache-type-k": "q8_0",
                "cache-type-v": "q8_0",
                "ctx-size": "16384",
                "temp": "1.0",
                "top-p": "1.0",
                "top-k": "0",
            },
        ),
    ],
    "LFM2.5-8B-A1B-Q4_0.gguf": [
        (
            "lfm2.5-8b-a1b",
            {
                "device": "none",
                "n-gpu-layers": "0",
                "ctx-size": "8192",
            },
        ),
        (
            "lfm2.5-8b-a1b-vk",
            {
                "n-gpu-layers": "99",
                "ctx-size": "8192",
            },
        ),
    ],
    "granite-4.0-h-tiny-Q4_0.gguf": [
        (
            "granite-4.0-h-tiny",
            {
                "device": "none",
                "n-gpu-layers": "0",
                "ctx-size": "8192",
            },
        ),
        (
            "granite-4.0-h-tiny-vk",
            {
                "n-gpu-layers": "99",
                "ctx-size": "8192",
            },
        ),
    ],
    "Qwen3.5-4B-Q4_0.gguf": [
        (
            "qwen3.5-4b",
            {
                "device": "none",
                "n-gpu-layers": "0",
                "ctx-size": "8192",
            },
        ),
        (
            "qwen3.5-4b-vk",
            {
                "n-gpu-layers": "99",
                "ctx-size": "8192",
            },
        ),
    ],
    "Qwen3.5-4B-Q4_K_M.gguf": [
        (
            "qwen3.5-4b-q4km",
            {
                "n-gpu-layers": "0",
                "ctx-size": "8192",
            },
        ),
    ],
    "gemma-4-E4B-it-Q4_K_M.gguf": [
        (
            "gemma-4-e4b",
            {
                "n-gpu-layers": "0",
                "ctx-size": "8192",
            },
        ),
        (
            "gemma-4-e4b-vk",
            {
                "n-gpu-layers": "99",
                "ctx-size": "8192",
            },
        ),
    ],
    "Nemotron-3.5-Bolt-E4B-Q4_K_M.gguf": [
        (
            "nemotron-3.5-bolt-e4b",
            {
                "n-gpu-layers": "0",
                "ctx-size": "8192",
            },
        ),
        (
            "nemotron-3.5-bolt-e4b-vk",
            {
                "n-gpu-layers": "99",
                "ctx-size": "8192",
            },
        ),
    ],
    "Bonsai-27B-Q1_0.gguf": [
        (
            "bonsai-27b",
            {
                "n-gpu-layers": "99",
                "ctx-size": "4096",
            },
        ),
    ],
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    return sha256_bytes(path.read_bytes())


def find_llama_server(explicit: str | None) -> Path:
    if explicit:
        candidate = Path(explicit).expanduser().resolve()
        if not candidate.is_file() or not os.access(candidate, os.X_OK):
            raise SystemExit(f"llama-server binary not executable: {candidate}")
        return candidate
    for candidate in DEFAULT_BINARY_CANDIDATES:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate.resolve()
    on_path = shutil.which("llama-server")
    if on_path:
        return Path(on_path).resolve()
    raise SystemExit(
        "No llama-server binary found. Build llama.cpp per native/inference/README.md "
        "or pass --llama-server PATH."
    )


def discover_ggufs(roots: list[Path]) -> list[Path]:
    found: dict[str, Path] = {}
    for root in roots:
        if not root.is_dir():
            continue
        for gguf in sorted(root.rglob("*.gguf")):
            name = gguf.name
            lower = name.lower()
            if any(lower.startswith(prefix) for prefix in SKIP_PREFIXES):
                continue
            shard = SHARD_RE.search(name)
            if shard and int(shard.group(1)) > 1:
                continue
            # Preserve first match by root priority.
            found.setdefault(name, gguf.resolve())
    return list(found.values())


def slugify_model(filename: str) -> str:
    stem = filename[:-5] if filename.lower().endswith(".gguf") else filename
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", stem).strip("-").lower()
    return slug or "model"


def render_preset_ini(ggufs: list[Path]) -> str:
    lines = [
        "# Generated by native/inference/install-llama-router.py for AYN Odin 2 Portal.",
        "# Edit freely; re-running install preserves this file unless --refresh-preset is passed.",
        "version = 1",
        "",
        "[*]",
        "threads = 5",
        "ctx-size = 8192",
        "parallel = 1",
        "flash-attn = on",
        "jinja = true",
        "",
    ]
    used_sections: set[str] = set()
    by_name = {path.name: path for path in ggufs}

    # Emit curated presets in deterministic order first.
    for basename, definitions in CURATED_PRESETS.items():
        model_path = by_name.get(basename)
        if not model_path:
            continue
        for section, opts in definitions:
            if section in used_sections:
                continue
            used_sections.add(section)
            lines.append(f"[{section}]")
            lines.append(f"model = {model_path}")
            for key, value in opts.items():
                lines.append(f"{key} = {value}")
            lines.append("")

    # Emit any remaining standalone GGUFs with safe hybrid defaults.
    for model_path in sorted(ggufs, key=lambda p: p.name.lower()):
        if model_path.name in CURATED_PRESETS:
            continue
        section = slugify_model(model_path.name)
        if section in used_sections:
            continue
        used_sections.add(section)
        lines.append(f"[{section}]")
        lines.append(f"model = {model_path}")
        lines.append("n-gpu-layers = 0")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def validate_bind(host: str, port: int) -> None:
    if not (1 <= port <= 65535):
        raise SystemExit(f"Invalid --port {port}: expected 1..65535.")
    if host == "localhost":
        return
    try:
        if ipaddress.ip_address(host).is_loopback:
            return
    except ValueError:
        pass
    raise SystemExit(
        f"Refusing non-loopback --host {host!r}: odin-llama-router has no server-side authentication."
    )


def systemd_quote(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$")
    return f'"{escaped}"'


def render_service(template_path: Path, llama_server: Path, host: str, port: int, preset_path: Path) -> str:
    template = template_path.read_text(encoding="utf-8")
    return (
        template.replace("@LLAMA_SERVER@", systemd_quote(str(llama_server)))
        .replace("@HOST@", host)
        .replace("@PORT@", str(port))
        .replace("@PRESET_PATH@", systemd_quote(str(preset_path)))
    )


def backup_file(path: Path, backup_dir: Path) -> None:
    if not path.is_file():
        return
    backup_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, backup_dir / path.name)


def restore_file(path: Path, backup_dir: Path, existed_before: bool) -> None:
    backup = backup_dir / path.name
    if existed_before and backup.is_file():
        shutil.copy2(backup, path)
    elif not existed_before and path.is_file():
        path.unlink()


def atomic_write(path: Path, content: str, mode: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp = Path(tmp_name)
    try:
        if mode is not None:
            os.fchmod(fd, mode)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(content)
        tmp.replace(path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def sync_pi_models(host: str, port: int, model_ids: list[str], backup_dir: Path, dry_run: bool) -> None:
    pi_dir = Path(os.environ.get("PI_CODING_AGENT_DIR", str(Path.home() / ".pi/agent"))).expanduser()
    if not pi_dir.is_dir():
        return
    models_json = pi_dir / "models.json"
    if models_json.is_file():
        try:
            data = json.loads(models_json.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"Warning: skipping pi sync because {models_json} is not valid JSON ({exc})", file=sys.stderr)
            return
        if not isinstance(data, dict):
            print(f"Warning: skipping pi sync because {models_json} root is not a JSON object", file=sys.stderr)
            return
        orig_mode = os.stat(models_json).st_mode & 0o777
    else:
        data = {"providers": {}}
        orig_mode = 0o600
    providers = data.setdefault("providers", {})

    # Order preferred daily drivers first, then any remaining discovered presets.
    preferred_order = list(PI_MODEL_META.keys())
    ordered_ids = [mid for mid in preferred_order if mid in model_ids] + [
        mid for mid in sorted(model_ids) if mid not in preferred_order
    ]
    entries = []
    for mid in ordered_ids:
        display, reasoning, ctx_win, max_tok = PI_MODEL_META.get(mid, (mid, False, 8192, 4096))
        entries.append(
            {
                "id": mid,
                "name": display,
                "reasoning": reasoning,
                "input": ["text"],
                "contextWindow": ctx_win,
                "maxTokens": max_tok,
                "cost": {"input": 0, "output": 0, "cacheRead": 0, "cacheWrite": 0},
            }
        )

    providers["odin-local"] = {
        "baseUrl": f"http://{host}:{port}/v1",
        "api": "openai-completions",
        "apiKey": "odin-local",
        "models": entries,
        "compat": {
            "supportsDeveloperRole": False,
            "supportsReasoningEffort": False,
            "supportsStore": False,
            "supportsUsageInStreaming": True,
        },
    }

    rendered = json.dumps(data, indent=2) + "\n"
    changed = sha256_file(models_json) != sha256_bytes(rendered.encode("utf-8"))
    print(f"pi_models:    {models_json} (provider=odin-local, {len(entries)} models, {'update' if changed else 'unchanged'})")
    if dry_run or not changed:
        return
    backup_file(models_json, backup_dir)
    atomic_write(models_json, rendered, mode=orig_mode)


def run_systemctl(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["systemctl", "--user", *args],
        capture_output=True,
        text=True,
        check=check,
    )


def query_models(host: str, port: int, timeout_s: float = 15.0) -> list[str] | None:
    url = f"http://{host}:{port}/v1/models"
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2.0) as resp:
                if resp.status == 200:
                    payload = json.loads(resp.read().decode("utf-8"))
                    return [item.get("id", "") for item in payload.get("data", [])]
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
            time.sleep(0.5)
    return None


def cmd_install(args: argparse.Namespace) -> int:
    if os.geteuid() == 0:
        raise SystemExit("Run install-llama-router.py as the desktop user, not root.")
    validate_bind(args.host, args.port)

    script_dir = Path(__file__).resolve().parent
    template_path = script_dir / "odin-llama-router.service.in"
    if not template_path.is_file():
        raise SystemExit(f"Missing service template: {template_path}")

    llama_server = find_llama_server(args.llama_server)
    roots = [Path(p).expanduser() for p in args.models_dir] if args.models_dir else list(DEFAULT_MODEL_ROOTS)
    ggufs = discover_ggufs(roots)
    config_dir = Path.home() / ".config/odin-inference"
    preset_path = config_dir / "models.ini"
    service_path = Path.home() / ".config/systemd/user" / SERVICE_NAME

    if not ggufs:
        if args.refresh_preset and preset_path.is_file():
            raise SystemExit("Refusing --refresh-preset: no standalone GGUF models discovered under search roots.")
        print("Warning: no standalone GGUF models discovered under search roots.", file=sys.stderr)

    service_content = render_service(template_path, llama_server, args.host, args.port, preset_path)
    preset_content = render_preset_ini(ggufs)

    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_dir = Path.home() / ".local/state/odin-inference" / stamp

    service_existed = service_path.is_file()
    preset_existed = preset_path.is_file()
    service_changed = sha256_file(service_path) != sha256_bytes(service_content.encode("utf-8"))
    write_preset = (not preset_existed) or args.refresh_preset
    preset_changed = write_preset and (sha256_file(preset_path) != sha256_bytes(preset_content.encode("utf-8")))

    print(f"llama-server: {llama_server}")
    print(f"discovered_ggufs: {len(ggufs)}")
    print(f"service_path: {service_path} ({'update' if service_changed else 'unchanged'})")
    if write_preset:
        print(f"preset_path:  {preset_path} ({'update' if preset_changed else 'unchanged'})")
    else:
        print(f"preset_path:  {preset_path} (preserved; pass --refresh-preset to regenerate)")

    if args.dry_run:
        return 0

    def rollback_changes() -> None:
        if service_changed:
            restore_file(service_path, backup_dir, service_existed)
        if preset_changed:
            restore_file(preset_path, backup_dir, preset_existed)
        run_systemctl("daemon-reload", check=False)
        if service_existed:
            run_systemctl("restart", SERVICE_NAME, check=False)
        else:
            run_systemctl("stop", SERVICE_NAME, check=False)

    if service_changed:
        backup_file(service_path, backup_dir)
        atomic_write(service_path, service_content, mode=0o644)
    if preset_changed:
        backup_file(preset_path, backup_dir)
        atomic_write(preset_path, preset_content, mode=0o644)

    try:
        run_systemctl("daemon-reload")
        if service_changed or preset_changed:
            run_systemctl("enable", SERVICE_NAME)
            run_systemctl("restart", SERVICE_NAME)
        else:
            run_systemctl("enable", "--now", SERVICE_NAME)
    except subprocess.CalledProcessError as exc:
        print(exc.stderr or str(exc), file=sys.stderr)
        rollback_changes()
        return 1

    active = run_systemctl("is-active", SERVICE_NAME, check=False).stdout.strip()
    print(f"service_state: {active}")
    models = query_models(args.host, args.port) if active == "active" else None
    if active != "active" or models is None:
        journal = subprocess.run(
            ["journalctl", "--user", "-u", SERVICE_NAME, "-n", "20", "--no-pager"],
            capture_output=True,
            text=True,
        )
        print(journal.stdout, file=sys.stderr)
        if models is None:
            print(f"Router did not respond on http://{args.host}:{args.port}/v1/models", file=sys.stderr)
        rollback_changes()
        return 1

    print(f"endpoint: http://{args.host}:{args.port}/v1")
    print(f"router_models ({len(models)}): {', '.join(models)}")
    if not args.no_sync_pi:
        sync_pi_models(args.host, args.port, models, backup_dir, dry_run=False)
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    service_path = Path.home() / ".config/systemd/user" / SERVICE_NAME
    preset_path = Path.home() / ".config/odin-inference/models.ini"
    active = run_systemctl("is-active", SERVICE_NAME, check=False).stdout.strip() or "inactive"
    enabled = run_systemctl("is-enabled", SERVICE_NAME, check=False).stdout.strip() or "disabled"
    print(f"service_unit: {service_path} (exists={service_path.is_file()}, enabled={enabled}, active={active})")
    print(f"preset_file:  {preset_path} (exists={preset_path.is_file()})")
    if active == "active":
        models = query_models(args.host, args.port, timeout_s=3.0)
        if models is None:
            print(f"endpoint: http://{args.host}:{args.port}/v1 (unreachable)")
            return 1
        print(f"endpoint: http://{args.host}:{args.port}/v1")
        print(f"router_models ({len(models)}): {', '.join(models)}")
        return 0
    return 1


def cmd_remove(args: argparse.Namespace) -> int:
    service_path = Path.home() / ".config/systemd/user" / SERVICE_NAME
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_dir = Path.home() / ".local/state/odin-inference" / stamp
    run_systemctl("disable", "--now", SERVICE_NAME, check=False)
    if service_path.is_file():
        backup_file(service_path, backup_dir)
        service_path.unlink()
        print(f"removed {service_path} (backup in {backup_dir})")
    run_systemctl("daemon-reload", check=False)
    print("Preserved ~/.config/odin-inference/models.ini.")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Install or manage odin-llama-router.service.")
    sub = parser.add_subparsers(dest="command", required=True)

    for name in ("install", "status", "remove"):
        sp = sub.add_parser(name)
        sp.add_argument("--host", default=DEFAULT_HOST, help=f"Bind address (default: {DEFAULT_HOST})")
        sp.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"TCP port (default: {DEFAULT_PORT})")
        if name == "install":
            sp.add_argument("--llama-server", help="Explicit path to llama-server binary")
            sp.add_argument(
                "--models-dir",
                action="append",
                help="Model root directory to scan (repeatable; defaults to ~/Models, ~/.lmstudio/models, ~/.cache/portal-ai-bench/models)",
            )
            sp.add_argument(
                "--refresh-preset",
                action="store_true",
                help="Regenerate ~/.config/odin-inference/models.ini even if it already exists",
            )
            sp.add_argument(
                "--no-sync-pi",
                action="store_true",
                help="Do not register the odin-local provider in ~/.pi/agent/models.json",
            )
            sp.add_argument("--dry-run", action="store_true", help="Report planned actions without writing")

    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.command == "install":
        return cmd_install(args)
    if args.command == "status":
        return cmd_status(args)
    if args.command == "remove":
        return cmd_remove(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
