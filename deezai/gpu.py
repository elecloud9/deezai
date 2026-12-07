# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""AI hardware gauge: is the GPU/NPU working, and which programs are using it? (read-only)

Sources, best first:
  NVIDIA   nvidia-smi (utilisation, memory, power, temperature, and the processes using the GPU)
  AMD      rocm-smi (Linux)
  Windows  GPU Engine performance counters (per process and engine type, incl. Compute; NPUs where Windows exposes them)
  Linux    /sys/class/drm/*/device/gpu_busy_percent (AMD/Intel, no tools needed)
  macOS    ioreg IOAccelerator "Device Utilization %" (no admin rights); the Apple Neural Engine has no public counter
A local AI model makes the GPU/NPU busy even when nothing goes online, so this catches offline AI.
"""
import csv
import glob
import io
import platform
import re
import shutil
import subprocess
import time
from collections import deque

from .core import psutil
from .core import add, header
from .signatures import match_signature

HISTORY = deque(maxlen=120)   # (time, busiest %) for the sparkline; bounded


def _run(cmd, timeout=10):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout[:1_000_000].decode("utf-8", "replace") if r.returncode == 0 else None


def _num(x):
    try:
        return float(str(x).strip())
    except ValueError:
        return None


def _proc_label(pid, fallback=""):
    try:
        p = psutil.Process(int(pid))
        text = f"{p.name()} {p.exe() or ''} {' '.join(p.cmdline())}".lower()
        name = p.name()
    except (psutil.NoSuchProcess, psutil.AccessDenied, ValueError):
        text, name = fallback.lower(), fallback
    hits = match_signature(text)
    return name or fallback, (hits[0][0] if hits else None)


def nvidia():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    out = _run([exe, "--query-gpu=index,name,utilization.gpu,memory.used,memory.total,power.draw,temperature.gpu",
                "--format=csv,noheader,nounits"])
    if out is None:
        return {"vendor": "NVIDIA", "error": "nvidia-smi is installed but did not answer"}
    gpus = []
    for row in csv.reader(io.StringIO(out)):
        if len(row) >= 7:
            gpus.append({"index": row[0].strip(), "name": row[1].strip(), "util": _num(row[2]), "mem_used_mb": _num(row[3]),
                         "mem_total_mb": _num(row[4]), "power_w": _num(row[5]), "temp_c": _num(row[6])})
    procs = []
    apps = _run([exe, "--query-compute-apps=pid,process_name,used_memory", "--format=csv,noheader,nounits"]) or ""
    for row in csv.reader(io.StringIO(apps)):
        if len(row) >= 3 and row[0].strip().isdigit():
            name, ai = _proc_label(row[0].strip(), row[1].strip())
            procs.append({"pid": int(row[0]), "program": name, "ai": ai, "mem_mb": _num(row[2]), "engine": "Compute"})
    return {"vendor": "NVIDIA", "gpus": gpus, "processes": procs}


def amd():
    exe = shutil.which("rocm-smi")
    if not exe:
        return None
    out = _run([exe, "--showuse", "--showmemuse", "--json"])
    if not out:
        return {"vendor": "AMD", "error": "rocm-smi did not answer"}
    import json
    try:
        data = json.loads(out)
    except ValueError:
        return {"vendor": "AMD", "error": "could not read rocm-smi output"}
    gpus = [{"index": k, "name": k, "util": _num(v.get("GPU use (%)", "")), "mem_used_mb": None, "mem_total_mb": None,
             "power_w": None, "temp_c": None} for k, v in data.items() if isinstance(v, dict)]
    return {"vendor": "AMD", "gpus": gpus, "processes": []}


def windows_counters():
    if platform.system() != "Windows":
        return None
    ps = ("(Get-Counter '\\GPU Engine(*)\\Utilization Percentage' -ErrorAction SilentlyContinue).CounterSamples | "
          "Where-Object {$_.CookedValue -gt 1} | ForEach-Object {\"$($_.InstanceName)|$([math]::Round($_.CookedValue,1))\"}")
    out = _run(["powershell", "-NoProfile", "-Command", ps], timeout=20)
    if out is None:
        return {"vendor": "Windows", "error": "GPU counters are not available"}
    per = {}
    for line in out.splitlines():
        m = re.match(r"pid_(\d+)_.*engtype_([A-Za-z0-9]+)\|([\d.]+)", line.strip())
        if m:
            key = (int(m.group(1)), m.group(2))
            per[key] = per.get(key, 0) + float(m.group(3))
    procs = []
    for (pid, engine_type), util in sorted(per.items(), key=lambda kv: -kv[1])[:30]:
        name, ai = _proc_label(pid)
        procs.append({"pid": pid, "program": name, "ai": ai, "util": round(util, 1), "engine": engine_type})
    return {"vendor": "Windows GPU/NPU", "gpus": [], "processes": procs}


def linux_sysfs():
    if platform.system() != "Linux":
        return None
    gpus = []
    for f in sorted(glob.glob("/sys/class/drm/card*/device/gpu_busy_percent"))[:8]:
        try:
            with open(f, encoding="utf-8", errors="replace") as fh:
                gpus.append({"index": f.split("/")[4], "name": f.split("/")[4], "util": _num(fh.read(64)),
                             "mem_used_mb": None, "mem_total_mb": None, "power_w": None, "temp_c": None})
        except OSError:
            pass
    return {"vendor": "Linux GPU", "gpus": gpus, "processes": []} if gpus else None


def mac_ioreg():
    if platform.system() != "Darwin":
        return None
    out = _run(["ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"])
    if not out:
        return None
    gpus = [{"index": str(i), "name": "GPU", "util": _num(m), "mem_used_mb": None, "mem_total_mb": None, "power_w": None, "temp_c": None}
            for i, m in enumerate(re.findall(r'"Device Utilization %"=(\d+)', out))]
    return {"vendor": "macOS GPU", "gpus": gpus, "processes": [], "note": "The Apple Neural Engine has no public counter."} if gpus else None


def gauge():
    """Everything readable about AI hardware right now."""
    sources = [s for s in (nvidia(), amd(), windows_counters()) if s]
    if not sources:
        sources = [s for s in (linux_sysfs(), mac_ioreg()) if s]
    if not sources:
        return {"available": False, "note": "No GPU/NPU counters on this computer (no GPU, or install the NVIDIA driver's nvidia-smi / AMD rocm-smi).",
                "sources": [], "history": list(HISTORY)}
    peak = max([g["util"] or 0 for s in sources for g in s.get("gpus", [])] + [p.get("util") or 0 for s in sources for p in s.get("processes", [])] + [0])
    HISTORY.append((int(time.time()), peak))
    return {"available": True, "sources": sources, "peak": peak, "history": list(HISTORY)}


def check_gpu(quiet=False):
    if not quiet:
        header("11. AI hardware (GPU / NPU)")
    g = gauge()
    if not g["available"]:
        if not quiet:
            print("  " + g["note"])
        return g
    for s in g["sources"]:
        for gpu in s.get("gpus", []):
            if gpu["util"] is not None and gpu["util"] >= 50:
                add("gpu", "LOW", f"{s['vendor']} GPU {gpu['name']} is {gpu['util']:.0f}% busy",
                    f"memory {gpu['mem_used_mb'] or '?'} / {gpu['mem_total_mb'] or '?'} MB; power {gpu['power_w'] or '?'} W; {gpu['temp_c'] or '?'} °C")
        for p in s.get("processes", []):
            if p["ai"]:
                add("gpu", "MEDIUM", f"{p['ai']} is using the {p.get('engine', 'GPU')} engine",
                    f"program {p['program']} PID {p['pid']}" + (f"; {p['mem_mb']:.0f} MB GPU memory" if p.get("mem_mb") else "")
                    + (f"; {p['util']}% busy" if p.get("util") else "") + " - a local AI model is probably running")
    return g


def ai_on_gpu():
    """Names of AI programs using the GPU/NPU right now (for the usage meter)."""
    g = gauge()
    return sorted({p["ai"] for s in g.get("sources", []) for p in s.get("processes", []) if p.get("ai")})
