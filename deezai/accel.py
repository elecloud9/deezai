"""AI chips: how busy the GPU / NPU is, and which programs use it (read-only).

Local AI models make the GPU or NPU work hard, even when nothing goes online.
  NVIDIA (any OS)  nvidia-smi: utilisation, memory, and which processes use the GPU
  Windows          GPU Engine performance counters (3D/Compute engines; NPUs on Copilot+ PCs appear here too)
  Linux AMD        /sys/class/drm/*/device/gpu_busy_percent
  macOS            ioreg IOAccelerator "Device Utilization %" (no admin rights needed)
The Apple Neural Engine has no public counter, so it cannot be measured.
"""
import glob
import platform
import re
import shutil
import subprocess
import time
from collections import deque

from .core import psutil
from .core import add
from .signatures import match_signature

HISTORY = deque(maxlen=120)          # (time, max utilisation %) for the sparkline; bounded


def _run(cmd, timeout=8):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, check=False)
        return r.stdout[:500_000].decode("utf-8", "replace") if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def _proc(pid):
    try:
        p = psutil.Process(pid)
        name, text = p.name(), f"{p.name()} {p.exe() or ''} {' '.join(p.cmdline()[:6])}".lower()
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return f"PID {pid}", None
    hits = match_signature(text)
    return name, hits[0][0] if hits else None


def _nvidia():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    out = _run([exe, "--query-gpu=name,utilization.gpu,memory.used,memory.total", "--format=csv,noheader,nounits"])
    if out is None:
        return None
    devices = []
    for line in out.strip().splitlines():
        parts = [x.strip() for x in line.split(",")]
        if len(parts) == 4:
            devices.append({"name": parts[0], "util": _num(parts[1]), "mem_used_mb": _num(parts[2]), "mem_total_mb": _num(parts[3])})
    procs = []
    pout = _run([exe, "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"]) or ""
    for line in pout.strip().splitlines():
        parts = [x.strip() for x in line.split(",")]
        if len(parts) == 2 and parts[0].isdigit():
            name, ai = _proc(int(parts[0]))
            procs.append({"pid": int(parts[0]), "name": name, "ai": ai, "mem_mb": _num(parts[1]), "util": None})
    return {"source": "NVIDIA", "devices": devices, "processes": procs}


def _windows():
    ps = ("Get-Counter '\\GPU Engine(*)\\Utilization Percentage' -ErrorAction SilentlyContinue | "
          "Select-Object -ExpandProperty CounterSamples | ForEach-Object { $_.InstanceName + '|' + [math]::Round($_.CookedValue,1) }")
    out = _run(["powershell", "-NoProfile", "-Command", ps], timeout=15)
    if out is None:
        return None
    per_pid, per_engine = {}, {}
    for line in out.splitlines():
        if "|" not in line:
            continue
        inst, val = line.rsplit("|", 1)
        v = _num(val) or 0
        m = re.search(r"pid_(\d+)", inst)
        eng = re.search(r"engtype_(\w+)", inst)
        if m:
            per_pid[int(m.group(1))] = per_pid.get(int(m.group(1)), 0) + v
        if eng:
            per_engine[eng.group(1)] = per_engine.get(eng.group(1), 0) + v
    procs = []
    for pid, v in sorted(per_pid.items(), key=lambda kv: -kv[1])[:10]:
        if v >= 1:
            name, ai = _proc(pid)
            procs.append({"pid": pid, "name": name, "ai": ai, "util": round(min(v, 100), 1), "mem_mb": None})
    devices = [{"name": f"GPU/NPU engine: {k}", "util": round(min(v, 100), 1)} for k, v in sorted(per_engine.items(), key=lambda kv: -kv[1])[:4]]
    return {"source": "Windows GPU counters", "devices": devices, "processes": procs}


def _linux_amd():
    devices = []
    for f in glob.glob("/sys/class/drm/card*/device/gpu_busy_percent"):
        try:
            devices.append({"name": f.split("/")[4], "util": _num(open(f).read())})
        except OSError:
            pass
    return {"source": "Linux DRM", "devices": devices, "processes": []} if devices else None


def _mac():
    out = _run(["ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"])
    if not out:
        return None
    devices = [{"name": "GPU", "util": _num(m)} for m in re.findall(r'"Device Utilization %"=(\d+)', out)]
    return {"source": "macOS IOAccelerator", "devices": devices, "processes": [],
            "note": "The Apple Neural Engine has no public counter."} if devices else None


def _num(s):
    try:
        return float(str(s).strip())
    except ValueError:
        return None


def accelerators(log=False):
    sysname = platform.system()
    r = _nvidia() or (_windows() if sysname == "Windows" else _linux_amd() if sysname == "Linux" else _mac() if sysname == "Darwin" else None)
    if not r:
        return {"supported": False, "devices": [], "processes": [], "history": list(HISTORY),
                "note": "No GPU/NPU counters available on this computer (or no GPU)."}
    peak = max([d.get("util") or 0 for d in r["devices"]] + [0])
    HISTORY.append((int(time.time()), peak))
    r.update({"supported": True, "history": list(HISTORY), "peak": peak})
    if log:
        for p in r["processes"]:
            if p["ai"]:
                add("processes", "MEDIUM", f"{p['ai']} is using the GPU/NPU",
                    f"{p['name']} PID {p['pid']}" + (f"; {p['util']}% busy" if p["util"] else "") + (f"; {p['mem_mb']} MB" if p["mem_mb"] else ""))
        if peak >= 60 and not any(p["ai"] for p in r["processes"]):
            add("processes", "LOW", f"GPU/NPU is {peak:.0f}% busy", "no known AI program is using it: could be a game or video, or an AI model DeezAI does not know yet")
    return r
