#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Live terminal telemetry HUD for the AYN Odin 2 Portal.

Displays CPU utilization/clocks/thermals (A510 vs Big 3-7), Adreno 740 Turnip
GPU clocks and sensors, Hexagon v73 CDSP NPU readiness/thermals/CMA, RAM and
zram swap usage, PWM fan speed, Wi-Fi throughput, and odin-llama-router status.
"""

import glob
import json
import os
import sys
import time
import urllib.request


def read_txt(path, default=""):
    try:
        with open(path) as fh:
            return fh.read().strip()
    except OSError:
        return default


def cpu_stat():
    vals = {}
    with open("/proc/stat") as fh:
        for line in fh:
            if line.startswith("cpu"):
                parts = line.split()
                nums = [int(x) for x in parts[1:8]]
                total = sum(nums)
                idle = nums[3] + nums[4]
                vals[parts[0]] = (total, idle)
    return vals


def bar(pct, width=22):
    pct = max(0.0, min(100.0, pct))
    filled = int(round(pct / 100.0 * width))
    return "#" * filled + "-" * (width - filled)


def temp_color(temp_c):
    if temp_c >= 90.0:
        return "\033[1;31m"
    if temp_c >= 75.0:
        return "\033[1;33m"
    return "\033[1;32m"


def get_thermals():
    cpu, gpu, cdsp = {}, {}, {}
    for z in glob.glob("/sys/class/thermal/thermal_zone*"):
        t = read_txt(os.path.join(z, "type"))
        v = read_txt(os.path.join(z, "temp"))
        if not v.lstrip("-").isdigit():
            continue
        c = int(v) / 1000.0
        if t.startswith("cpu"):
            cpu[t] = c
        elif t.startswith("gpu"):
            gpu[t] = c
        elif t.startswith("cdsp") or "nsp" in t:
            cdsp[t] = c
    return cpu, gpu, cdsp


def get_fan():
    for h in glob.glob("/sys/class/hwmon/hwmon*"):
        if read_txt(os.path.join(h, "name")) == "pwmfan":
            rpm = read_txt(os.path.join(h, "fan1_input"), "?")
            pwm = read_txt(os.path.join(h, "pwm1"), "0")
            pwm_pct = int(round(int(pwm) / 255.0 * 100)) if pwm.isdigit() else 0
            return rpm, pwm, pwm_pct
    return "?", "?", 0


def get_mem():
    m = {}
    with open("/proc/meminfo") as fh:
        for line in fh:
            k, v = line.split(":", 1)
            p = v.strip().split()
            if p and p[0].isdigit():
                m[k] = int(p[0]) / 1024.0  # MiB
    tot = m.get("MemTotal", 1.0)
    avail = m.get("MemAvailable", 0.0)
    cma_tot = m.get("CmaTotal", 0.0)
    cma_free = m.get("CmaFree", 0.0)
    swap_tot = m.get("SwapTotal", 0.0)
    swap_free = m.get("SwapFree", 0.0)
    return tot - avail, avail, tot, cma_free, cma_tot, swap_tot - swap_free, swap_tot


def get_zram():
    raw = read_txt("/sys/block/zram0/mm_stat")
    if not raw:
        return None
    parts = raw.split()
    if len(parts) < 3:
        return None
    orig = int(parts[0])
    compr = int(parts[1])
    mem_used = int(parts[2])
    disk = int(read_txt("/sys/block/zram0/disksize", "0") or 0)
    ratio = (orig / compr) if compr > 0 else 0.0
    return orig, compr, mem_used, disk, ratio


def get_freqs():
    out = []
    for p in sorted(glob.glob("/sys/devices/system/cpu/cpufreq/policy*")):
        name = os.path.basename(p)
        cur = read_txt(os.path.join(p, "scaling_cur_freq"), "0")
        mx = read_txt(os.path.join(p, "scaling_max_freq"), "0")
        gov = read_txt(os.path.join(p, "scaling_governor"), "?")
        cur_ghz = int(cur) / 1e6 if cur.isdigit() else 0.0
        mx_ghz = int(mx) / 1e6 if mx.isdigit() else 0.0
        out.append((name, cur_ghz, mx_ghz, gov))
    return out


def get_gpu():
    base = "/sys/class/devfreq/3d00000.gpu"
    cur = read_txt(os.path.join(base, "cur_freq"), "0")
    mx = read_txt(os.path.join(base, "max_freq"), "680000000")
    gov = read_txt(os.path.join(base, "governor"), "?")
    cur_mhz = int(cur) / 1e6 if cur.isdigit() else 0.0
    mx_mhz = int(mx) / 1e6 if mx.isdigit() else 680.0
    return cur_mhz, mx_mhz, gov


def get_npu():
    state = "unknown"
    for rp in sorted(glob.glob("/sys/class/remoteproc/remoteproc*")):
        name = read_txt(os.path.join(rp, "name"), "")
        if "cdsp" in name.lower():
            state = read_txt(os.path.join(rp, "state"), "unknown")
            break
    if state == "unknown":
        state = read_txt("/sys/class/remoteproc/remoteproc1/state", "unknown")
    cdsp_rw = os.access("/dev/fastrpc-cdsp", os.R_OK | os.W_OK)
    heap_rw = os.access("/dev/dma_heap/system", os.R_OK | os.W_OK)
    return state, cdsp_rw, heap_rw


def get_net(iface="wlp1s0"):
    base = f"/sys/class/net/{iface}"
    state = read_txt(os.path.join(base, "operstate"), "down")
    rx = int(read_txt(os.path.join(base, "statistics/rx_bytes"), "0") or 0)
    tx = int(read_txt(os.path.join(base, "statistics/tx_bytes"), "0") or 0)
    return state, rx, tx


def get_power():
    cap = read_txt("/sys/class/power_supply/qcom-battmgr-bat/capacity", "?")
    st = read_txt("/sys/class/power_supply/qcom-battmgr-bat/status", "?")
    cur = read_txt("/sys/class/power_supply/qcom-battmgr-bat/current_now", "")
    volt = read_txt("/sys/class/power_supply/qcom-battmgr-bat/voltage_now", "")
    watts = ""
    if cur.lstrip("-").isdigit() and volt.isdigit():
        w = (int(cur) * int(volt)) / 1e12
        watts = f" ({w:+.1f} W)"
    return f"{cap}% {st}{watts}"


def get_router_status():
    try:
        with urllib.request.urlopen("http://127.0.0.1:8088/models", timeout=0.35) as r:
            data = json.loads(r.read().decode())
        items = data.get("data", [])
        loaded = [m.get("id") for m in items if m.get("status", {}).get("value") == "loaded"]
        loading = [m.get("id") for m in items if m.get("status", {}).get("value") == "loading"]
        return len(items), loaded, loading
    except Exception:
        return None, [], []


def get_lmstudio_loaded():
    try:
        with urllib.request.urlopen("http://127.0.0.1:1234/api/v0/models", timeout=0.25) as r:
            data = json.loads(r.read().decode())
        return [m.get("id") for m in data.get("data", []) if m.get("state") == "loaded"]
    except Exception:
        return []


def get_active_llama_jobs():
    jobs = []
    for p in glob.glob("/proc/[0-9]*/cmdline"):
        try:
            raw = open(p, "rb").read()
        except OSError:
            continue
        if not raw:
            continue
        parts = [x.decode("utf-8", "ignore") for x in raw.split(b"\x00") if x]
        if not parts:
            continue
        exe = os.path.basename(parts[0])
        if exe not in ("llama-bench", "llama-cli"):
            continue
        model = "?"
        backend = "Vulkan/Hybrid"
        for i, arg in enumerate(parts):
            if arg in ("-m", "--model") and i + 1 < len(parts):
                model = os.path.basename(parts[i + 1])
            elif arg in ("-dev", "--device") and i + 1 < len(parts):
                dev = parts[i + 1]
                if "HTP" in dev:
                    backend = f"NPU ({dev})"
                elif dev == "none":
                    backend = "CPU"
        jobs.append(f"{exe}: {model} [{backend}]")
    return jobs


def main():
    prev_cpu = cpu_stat()
    _, prev_rx, prev_tx = get_net("wlp1s0")
    prev_t = time.monotonic()

    peak_cpu = 0.0
    peak_gpu = 0.0
    peak_npu = 0.0
    peak_rpm = 0
    peak_rx_mbs = 0.0

    while True:
        time.sleep(1.5)
        now_t = time.monotonic()
        dt_sec = max(0.1, now_t - prev_t)
        prev_t = now_t

        curr_cpu = cpu_stat()
        pcts = {}
        for k, (t2, i2) in curr_cpu.items():
            t1, i1 = prev_cpu.get(k, (t2, i2))
            dt = max(1, t2 - t1)
            di = max(0, i2 - i1)
            pcts[k] = 100.0 * (dt - di) / dt
        prev_cpu = curr_cpu

        cpu_t, gpu_t, cdsp_t = get_thermals()
        cmax = max(cpu_t.values()) if cpu_t else 0.0
        c7 = cpu_t.get("cpu7-top-thermal", 0.0)
        gmax = max(gpu_t.values()) if gpu_t else 0.0
        nmax = max(cdsp_t.values()) if cdsp_t else 0.0
        peak_cpu = max(peak_cpu, cmax)
        peak_gpu = max(peak_gpu, gmax)
        peak_npu = max(peak_npu, nmax)

        rpm, pwm, pwm_pct = get_fan()
        if rpm.isdigit():
            peak_rpm = max(peak_rpm, int(rpm))

        used, avail, tot, cma_free, cma_tot, swap_used, swap_tot = get_mem()
        zram = get_zram()
        freqs = get_freqs()
        gpu_mhz, gpu_max_mhz, gpu_gov = get_gpu()
        npu_state, cdsp_rw, heap_rw = get_npu()

        net_state, rx, tx = get_net("wlp1s0")
        rx_mbs = max(0.0, (rx - prev_rx) / dt_sec / (1024.0 * 1024.0))
        tx_mbs = max(0.0, (tx - prev_tx) / dt_sec / (1024.0 * 1024.0))
        prev_rx, prev_tx = rx, tx
        peak_rx_mbs = max(peak_rx_mbs, rx_mbs)

        router_cnt, router_loaded, router_loading = get_router_status()
        lms_loaded = get_lmstudio_loaded()
        active_jobs = get_active_llama_jobs()

        pwr = get_power()
        kernel = os.uname().release
        now_str = time.strftime("%H:%M:%S")

        lines = []
        lines.append("\033[1;36m=== AYN ODIN 2 PORTAL | LIVE SYSTEM & AI TELEMETRY ===\033[0m")
        lines.append(f"Time: {now_str}   Kernel: {kernel}   Power: {pwr}")
        lines.append("")

        tot_cpu = pcts.get("cpu", 0.0)
        lines.append(f"\033[1mCPU:\033[0m     [{bar(tot_cpu)}] {tot_cpu:5.1f}%  (max {temp_color(cmax)}{cmax:4.1f}C\033[0m pk {peak_cpu:4.1f}C | c7 {c7:4.1f}C)")
        little = " ".join(f"c{i}:{pcts.get(f'cpu{i}', 0):3.0f}%" for i in range(3))
        big = " ".join(f"c{i}:{pcts.get(f'cpu{i}', 0):3.0f}%" for i in range(3, 8))
        lines.append(f"  A510: {little}  |  Big(3-7): {big}")
        clk_row = "  ".join(f"{n}:{cg:4.2f}/{mg:4.2f}G({gv[:4]})" for n, cg, mg, gv in freqs)
        lines.append(f"  {clk_row}")
        lines.append("")

        gpu_pct = 100.0 * gpu_mhz / max(1.0, gpu_max_mhz)
        gpu_sensors = " ".join(f"{k.replace('-thermal','').replace('gpuss-','g')}:{v:4.1f}C" for k, v in sorted(gpu_t.items()))
        lines.append(f"\033[1mGPU:\033[0m     [{bar(gpu_pct)}] {gpu_mhz:5.0f}/{gpu_max_mhz:3.0f} MHz ({gpu_gov})  max {temp_color(gmax)}{gmax:4.1f}C\033[0m pk {peak_gpu:4.1f}C")
        if gpu_sensors:
            lines.append(f"  Adreno 740 Turnip: {gpu_sensors}")

        cdsp_sensors = " ".join(f"{k.replace('-thermal','')}:{v:4.1f}C" for k, v in sorted(cdsp_t.items()))
        npu_ready = "cdsp+heap ok" if (npu_state == "running" and cdsp_rw and heap_rw) else f"state={npu_state}"
        lines.append(f"\033[1mNPU:\033[0m     Hexagon v73 CDSP ({npu_ready})  max {temp_color(nmax)}{nmax:4.1f}C\033[0m pk {peak_npu:4.1f}C  CMA {cma_free:5.1f}/{cma_tot:5.1f} MiB")
        if cdsp_sensors:
            lines.append(f"  CDSP sensors: {cdsp_sensors}")
        lines.append("")

        mem_pct = 100.0 * used / tot
        lines.append(f"\033[1mRAM:\033[0m     [{bar(mem_pct)}] {used/1024:4.2f}/{tot/1024:4.2f} GiB  (avail {avail/1024:4.2f} GiB)")
        if zram:
            orig, compr, mem_used, disk, ratio = zram
            z_pct = 100.0 * orig / max(1, disk)
            lines.append(f"\033[1mZRAM:\033[0m    [{bar(z_pct)}] {orig/2**30:4.2f}/{disk/2**30:4.2f} GiB  (compr {compr/2**20:5.1f} MiB, {ratio:4.1f}x zstd)")
        else:
            lines.append(f"\033[1mSwap:\033[0m    {swap_used/1024:4.2f}/{swap_tot/1024:4.2f} GiB")

        lines.append(f"\033[1mFan:\033[0m     [{bar(pwm_pct)}] {rpm} RPM  (PWM {pwm}/255, {pwm_pct}%, pk {peak_rpm} RPM)")
        lines.append(f"\033[1mWi-Fi:\033[0m   wlp1s0 ({net_state})  RX {rx_mbs:6.2f} MB/s (pk {peak_rx_mbs:5.1f}) | TX {tx_mbs:5.2f} MB/s | tot {rx/2**30:4.2f}G/{tx/2**30:4.2f}G")
        lines.append("")

        lines.append("\033[1;35modin-llama-router (127.0.0.1:8088):\033[0m")
        if router_cnt is None:
            lines.append("  router unreachable")
        else:
            if router_loaded:
                lines.append(f"  LOADED ({router_cnt} presets): {', '.join(router_loaded)}")
            elif router_loading:
                lines.append(f"  LOADING ({router_cnt} presets): {', '.join(router_loading)}")
            else:
                lines.append(f"  idle ({router_cnt} presets ready on demand)")
        for job in active_jobs:
            lines.append(f"  ACTIVE JOB: {job}")
        if lms_loaded:
            lines.append(f"  LM Studio (:1234): {', '.join(lms_loaded)}")

        sys.stdout.write("\033[2J\033[H" + "\n".join(lines) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
