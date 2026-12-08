# Portal native local inference (`odin-llama-router`)

This directory installs a native `llama-server` OpenAI-compatible router as a
`systemd --user` service (`odin-llama-router.service`) on the AYN Odin 2 Portal.

See [docs/inference.md](../../docs/inference.md) for the full SM8550 benchmark
ledger, hardware capability notes, and why the packaged ARM64 runtimes
(LM Studio, Ollama, and `omarchy-local-ai`) do not accelerate on Qualcomm Adreno
Turnip today.

## Build prerequisites on the Portal

Install the non-protected build packages if not already present (never run
`pacman -Sy` or `pacman -Syu` on the Portal; install only against the synced
package database after checking dependencies against the protected package
list in `native/portal-update/README.md`):

- `cmake`
- `vulkan-headers`
- `spirv-headers`

Build `ggml-org/llama.cpp` natively on the Portal with Turnip Vulkan and Arm
KleidiAI enabled:

```sh
git clone https://github.com/ggml-org/llama.cpp ~/Projects/llama.cpp
cd ~/Projects/llama.cpp
git checkout bfc7585f888b552474a0e9a5a5be441ed2b378e4
cmake -B build-vk-kleidi \
  -DCMAKE_BUILD_TYPE=Release \
  -DGGML_VULKAN=ON \
  -DGGML_CPU_KLEIDIAI=ON \
  -DGGML_NATIVE=OFF \
  -DGGML_CPU_ARM_ARCH=armv8.2-a+fp16+fp16fml+dotprod+i8mm
cmake --build build-vk-kleidi -j5 --target llama-server llama-bench llama-cli
```

`-DGGML_NATIVE=OFF` with an explicit `-DGGML_CPU_ARM_ARCH` is required on
SM8550 because GCC 16 leaves `-mcpu=native` unexpanded on heterogeneous cores
and fails feature probes for `dotprod`, `i8mm`, and FP16 vector arithmetic.

## Installing the user router service

Run as the desktop user on the Portal:

```sh
python3 native/inference/install-llama-router.py install
```

What it installs:

- `~/.config/systemd/user/odin-llama-router.service`
- `~/.config/odin-inference/models.ini` (generated from local GGUF models on
  first install and preserved on later runs unless `--refresh-preset` is passed;
  skips `mmproj*`, `dspark-*`, and secondary multi-shard files)
- `odin-local` provider entry in `~/.pi/agent/models.json` when `~/.pi/agent`
  exists (preserving existing providers; pass `--no-sync-pi` to skip)

Key runtime settings:

- `CPUAffinity=3-7`: pins the router and all worker processes to the five
  performance cores (Cortex-X3, 2x A715, 2x A710) and excludes the three A510
  efficiency cores (`cpu0-2`), which otherwise cause barrier stalls.
- `Nice=10`: keeps Hyprland, audio, and input responsive under load.
- `--host 127.0.0.1 --port 8088`: leaves port `1234` free for LM Studio and
  port `11434` free for Ollama.
- `--models-max 1 --sleep-idle-seconds 300`: keeps at most one model resident
  in the 15 GiB unified RAM budget and unloads idle models after 5 minutes.
- `--offline --no-webui`: disables outbound downloads and the bundled web UI.

## Using the endpoint

Point any OpenAI-compatible client at `http://127.0.0.1:8088/v1`:

```sh
curl -s http://127.0.0.1:8088/v1/models
```

Check service health or remove the unit:

```sh
python3 native/inference/install-llama-router.py status
python3 native/inference/install-llama-router.py remove
```

## Compressed zram swap (`odin-zram-swap.service`)

`odin-zram-swap.sh` and `odin-zram-swap.service` configure an 8 GiB `zstd`
zram swap device (`/dev/zram0`, priority 100, `vm.swappiness=100`,
`vm.page-cluster=0`) so cold desktop memory compresses in RAM rather than
evicting model weights or pressing pinned DMA-BUF NPU buffers on the 15.1 GiB
handheld, with zero UFS flash writes. Install as root:

```sh
install -Dm755 native/inference/odin-zram-swap.sh /usr/local/bin/odin-zram-swap
install -Dm644 native/inference/odin-zram-swap.service /etc/systemd/system/odin-zram-swap.service
systemctl daemon-reload
systemctl enable --now odin-zram-swap.service
```

## Live telemetry HUD (`portal-metrics-hud.py`)

`portal-metrics-hud.py` prints a live 1.5 s terminal dashboard for CPU core
utilization and clocks (`A510` vs `Big 3-7`), Adreno 740 Turnip frequency and
thermal sensors, Hexagon v73 CDSP readiness/thermals/CMA, RAM and `zram0`
compression, PWM fan RPM, `wlp1s0` throughput, and `odin-llama-router` loaded
model state:

```sh
python3 native/inference/portal-metrics-hud.py
```
