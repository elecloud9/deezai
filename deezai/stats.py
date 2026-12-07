# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Computer statistics: CPU, GPU, memory, drives and temperatures, with an hour of history (read-only).

A small sampler runs every few seconds while the dashboard is open and keeps a bounded history in memory.
Nothing is written to disk and nothing leaves this computer.
"""
import os
import platform
import subprocess
import threading
import time
from collections import deque

from .core import psutil

INTERVAL = 5                         # seconds between samples
HISTORY = deque(maxlen=720)          # one hour at 5 s
_last_io = {}
_gcache = {}
_lock = threading.Lock()


def _temps():
    """Temperatures in °C where the system exposes them. Linux: psutil; Windows: ACPI thermal zones (often needs admin)."""
    out = []
    try:
        for chip, rows in (psutil.sensors_temperatures() or {}).items():
            for r in rows:
                if r.current and 0 < r.current < 150:
                    out.append({"sensor": chip, "label": r.label or chip, "c": round(r.current, 1),
                                "high": r.high if r.high and r.high < 150 else None,
                                "critical": r.critical if r.critical and r.critical < 150 else None})
    except (AttributeError, OSError):
        pass
    if not out and platform.system() == "Windows":
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-Command",
                                "Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction Stop | "
                                "ForEach-Object { '{0}|{1}' -f $_.InstanceName, $_.CurrentTemperature }"],
                               capture_output=True, timeout=8, check=False)
            for line in r.stdout.decode("utf-8", "replace").splitlines():
                name, _, raw = line.partition("|")
                try:
                    c = int(raw) / 10 - 273.15
                except ValueError:
                    continue
                if 0 < c < 150:
                    out.append({"sensor": "ACPI", "label": name.split("\\")[-1] or "Thermal zone", "c": round(c, 1), "high": None, "critical": None})
        except (OSError, subprocess.TimeoutExpired):
            pass
    return out


def _cpu_temp(temps):
    pick = [t for t in temps if t["sensor"] in ("coretemp", "k10temp", "zenpower", "cpu_thermal", "acpitz", "ACPI")
            and (t["label"].lower().startswith(("package", "tctl", "tdie", "cpu")) or t["sensor"] in ("cpu_thermal", "acpitz", "ACPI"))]
    return max((t["c"] for t in pick), default=None)


def _disks():
    rows = []
    seen = set()
    for p in psutil.disk_partitions(all=False):
        if p.fstype in ("squashfs", "tmpfs", "devtmpfs", "overlay") or "loop" in p.device or p.mountpoint.startswith(("/snap", "/boot/efi")):
            continue
        if p.device in seen:
            continue
        try:
            u = psutil.disk_usage(p.mountpoint)
        except (OSError, PermissionError):
            continue
        seen.add(p.device)
        rows.append({"mount": p.mountpoint, "device": p.device, "fs": p.fstype, "total_gb": round(u.total / 1e9, 1),
                     "used_gb": round(u.used / 1e9, 1), "free_gb": round(u.free / 1e9, 1), "percent": u.percent})
    return rows[:12]


def _rates():
    """Drive and network throughput since the last sample (MB/s)."""
    now = time.time()
    try:
        d = psutil.disk_io_counters()
        n = psutil.net_io_counters()
    except (OSError, RuntimeError):
        return {}
    cur = {"t": now, "dr": d.read_bytes if d else 0, "dw": d.write_bytes if d else 0, "ns": n.bytes_sent, "nr": n.bytes_recv}
    prev = _last_io.copy()
    _last_io.update(cur)
    if not prev or now - prev["t"] <= 0:
        return {}
    dt = now - prev["t"]
    f = lambda k: round(max(0, cur[k] - prev[k]) / dt / 1e6, 2)  # noqa: E731
    return {"disk_read": f("dr"), "disk_write": f("dw"), "net_up": f("ns"), "net_down": f("nr")}


def sample(record=True):
    """One snapshot, also appended to the history."""
    with _lock:
        cpu = psutil.cpu_percent(interval=None)
        per = psutil.cpu_percent(interval=None, percpu=True)
        vm, sw = psutil.virtual_memory(), psutil.swap_memory()
        temps = _temps()
        try:
            freq = psutil.cpu_freq()
        except (OSError, NotImplementedError, AttributeError):
            freq = None
        gpu_util, gpu_temp, gpu_mem = None, None, None
        try:
            from .gpu import gauge
            if time.time() - _gcache.get("t", 0) > 15:        # GPU tools can be slow: ask at most every 15 s
                _gcache.update(t=time.time(), g=gauge())
            g = _gcache["g"]
            if g.get("available"):
                gpus = [x for s in g["sources"] for x in s.get("gpus", [])]
                gpu_util = g.get("peak")
                gpu_temp = max((x.get("temp_c") for x in gpus if x.get("temp_c") is not None), default=None)
                used = sum(x.get("mem_used_mb") or 0 for x in gpus)
                tot = sum(x.get("mem_total_mb") or 0 for x in gpus)
                gpu_mem = round(used / tot * 100, 1) if tot else None
        except Exception:  # GPU tools vary a lot; the page still works without them
            pass
        disks = _disks()
        busiest_disk = max((d["percent"] for d in disks), default=None)
        snap = {"t": int(time.time()), "cpu": max(0.0, cpu), "cores": per, "freq_mhz": round(freq.current) if freq else None,
                "ram": vm.percent, "ram_used_gb": round(vm.used / 1e9, 1), "ram_total_gb": round(vm.total / 1e9, 1),
                "swap": sw.percent, "gpu": gpu_util, "gpu_mem": gpu_mem, "gpu_temp": gpu_temp,
                "cpu_temp": _cpu_temp(temps), "disk": busiest_disk, **_rates()}
        try:
            snap["load"] = [round(x, 2) for x in os.getloadavg()]
        except (AttributeError, OSError):
            snap["load"] = None
        if record:
            HISTORY.append({k: snap.get(k) for k in ("t", "cpu", "ram", "gpu", "disk", "cpu_temp", "gpu_temp",
                                                      "disk_read", "disk_write", "net_up", "net_down")})
        return snap, temps, disks


def top_processes(n=8):
    procs = []
    for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_info"]):
        try:
            mi = p.info.get("memory_info")
            procs.append({"pid": p.info["pid"], "name": p.info.get("name") or "?", "cpu": p.info.get("cpu_percent") or 0.0,
                          "ram_mb": round(mi.rss / 1e6) if mi else 0})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return {"by_cpu": sorted(procs, key=lambda x: -x["cpu"])[:n], "by_ram": sorted(procs, key=lambda x: -x["ram_mb"])[:n]}


def battery():
    try:
        b = psutil.sensors_battery()
    except (AttributeError, OSError):
        return None
    if not b:
        return None
    return {"percent": round(b.percent), "plugged": b.power_plugged,
            "mins_left": None if b.secsleft in (psutil.POWER_TIME_UNLIMITED, psutil.POWER_TIME_UNKNOWN) or b.secsleft is None else round(b.secsleft / 60)}


def report():
    snap, temps, disks = sample(record=not HISTORY)
    return {"now": snap, "temps": temps, "disks": disks, "top": top_processes(), "battery": battery(),
            "cores": psutil.cpu_count(logical=True), "physical_cores": psutil.cpu_count(logical=False),
            "system": f"{platform.system()} {platform.release()}", "machine": platform.machine(),
            "boot": int(psutil.boot_time()), "interval": INTERVAL, "history": list(HISTORY)}


def loop(stop=None):
    """Background sampler for the dashboard (bounded memory, a few ms of CPU every 5 s)."""
    psutil.cpu_percent(interval=None)
    while not (stop and stop.is_set()):
        try:
            sample()
        except Exception:  # never let the sampler take the dashboard down
            pass
        time.sleep(INTERVAL)
