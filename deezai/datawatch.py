# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""What AI programs actually take: a light, read-only sampler.

Every 30 s, for each AI program DeezAI recognises, it records:
- CPU and memory, and how much it read from and wrote to disk since the last look;
- how many network connections it has, and to how many different addresses;
- which KINDS of folder its open files are in (Documents, Downloads, browser profile, SSH keys...).
Folder kinds only: file names and contents are never stored. Nothing is sent anywhere.
The rows feed the "What AI takes" summary and the Data lab.
"""
import os
import sys
import threading
import time

from . import core
from .core import psutil

INTERVAL = 30
KEEP_DAYS = 7
MAX_ROWS = 20000
ROWS = []
_prev_io = {}
_lock = threading.Lock()
_started = False
_last_save = 0.0

# folder kind -> (match fragments in a lower-case path with / separators, sensitive?)
KINDS = [
    ("SSH and cloud keys", ("/.ssh/", "/.aws/", "/.azure/", "/.gnupg/", "/.kube/", "/.docker/config", "/gcloud/"), True),
    ("Browser profile (cookies, saved logins)", ("/google/chrome/", "/microsoft/edge/", "/bravesoftware/", "/mozilla/firefox/",
                                                  "/.mozilla/", "/vivaldi/", "/opera software/", "/chromium/", "/google-chrome/"), True),
    ("Password manager", ("/1password/", "/bitwarden/", "/keepass", "/dashlane/", "/lastpass/", "/keychains/"), True),
    ("Email and messages", ("/thunderbird/", "/outlook/", "/signal/", "/whatsapp/", "/telegram desktop/", "/discord/"), True),
    ("Documents", ("/documents/", "/my documents/"), False),
    ("Desktop", ("/desktop/",), False),
    ("Downloads", ("/downloads/",), False),
    ("Pictures and videos", ("/pictures/", "/photos/", "/videos/", "/movies/", "/dcim/"), False),
    ("Music", ("/music/",), False),
    ("Cloud sync folder", ("/onedrive", "/dropbox/", "/google drive/", "/icloud", "/mobile documents/"), False),
    ("Code projects", ("/source/repos/", "/projects/", "/repos/", "/src/", "/code/", "/git/", "/workspace/"), False),
    ("AI models and caches", ("/.cache/huggingface/", "/.ollama/", "/lm-studio/", "/.lmstudio/", "/models/"), False),
    ("App settings", ("/.config/", "/appdata/", "/application support/", "/library/preferences/"), False),
    ("Temporary files", ("/tmp/", "/temp/", "/var/folders/"), False),  # nosec B108 - text to recognise paths, not a file we write
    ("System and programs", ("/usr/", "/opt/", "/program files", "/windows/", "/system/", "/library/", "/applications/", "/proc/", "/snap/"), False),
]
SENSITIVE = {k for k, _, s in KINDS if s}


def folder_kind(path):
    p = path.replace("\\", "/").lower()
    for kind, frags, _ in KINDS:
        if any(f in p for f in frags):
            return kind
    return "Other folders"


def _private(ip):
    return ip.startswith(("10.", "192.168.", "127.", "169.254.", "::1", "fe80", "fc", "fd")) or \
        (ip.startswith("172.") and ip.split(".")[1].isdigit() and 16 <= int(ip.split(".")[1]) <= 31)


def sample():
    """One look at every AI program. Returns rows (one per program)."""
    from .signatures import match_signature
    t = time.time()
    progs = {}
    for p in psutil.process_iter(["pid", "name", "exe", "cmdline"]):
        try:
            if p.info["pid"] == os.getpid():
                continue
            text = f"{p.info['name'] or ''} {p.info['exe'] or ''} {' '.join(p.info['cmdline'] or [])}".lower()
            hits = match_signature(text)
            if hits:
                progs.setdefault(hits[0][0], {"kind": hits[0][1], "procs": []})["procs"].append(p)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess, OSError):
            pass
    for g in progs.values():
        for p in g["procs"]:
            try:
                p.cpu_percent(None)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    time.sleep(0.5)
    rows = []
    seen = set()
    for label, g in progs.items():
        r = {"time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t)), "hour": time.localtime(t).tm_hour, "program": label,
             "kind": g["kind"], "processes": 0, "cpu": 0.0, "mem_mb": 0.0, "read_kb": 0.0, "write_kb": 0.0, "connections": 0,
             "addresses": 0, "internet_addresses": 0, "files_open": 0, "sensitive_files": 0, "folders": {}}
        addrs = set()
        for p in g["procs"]:
            try:
                with p.oneshot():
                    r["processes"] += 1
                    r["cpu"] += p.cpu_percent(None)
                    r["mem_mb"] += p.memory_info().rss / 1048576
                    try:
                        io = p.io_counters()
                        key = (p.pid, p.create_time())
                        seen.add(key)
                        if key in _prev_io:
                            r["read_kb"] += max(0, io.read_bytes - _prev_io[key][0]) / 1024
                            r["write_kb"] += max(0, io.write_bytes - _prev_io[key][1]) / 1024
                        _prev_io[key] = (io.read_bytes, io.write_bytes)
                    except (psutil.AccessDenied, AttributeError, NotImplementedError, OSError):
                        pass
                    try:
                        cs = p.net_connections(kind="inet") if hasattr(p, "net_connections") else p.connections(kind="inet")
                        for c in cs:
                            if c.raddr:
                                r["connections"] += 1
                                addrs.add(c.raddr.ip)
                    except (psutil.AccessDenied, OSError):
                        pass
                    try:
                        for f in p.open_files()[:400]:
                            k = folder_kind(f.path)
                            r["folders"][k] = r["folders"].get(k, 0) + 1
                            r["files_open"] += 1
                            if k in SENSITIVE:
                                r["sensitive_files"] += 1
                    except (psutil.AccessDenied, OSError, RuntimeError):
                        pass
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        r["addresses"] = len(addrs)
        r["internet_addresses"] = sum(1 for a in addrs if not _private(a))
        for k in ("cpu", "mem_mb", "read_kb", "write_kb"):
            r[k] = round(r[k], 1)
        rows.append(r)
    for k in list(_prev_io):
        if k not in seen:
            _prev_io.pop(k, None)
    return rows


def _path(day):
    return os.path.join(core.LOG_DIR, f"datawatch_{day}.json")


def _save():
    if not core.LOG_DIR:
        return
    with _lock:
        today = time.strftime("%Y-%m-%d")
        core._jdump(_path(today), [r for r in ROWS if r["time"].startswith(today)])
    cutoff = time.strftime("%Y-%m-%d", time.localtime(time.time() - KEEP_DAYS * 86400))
    for n in os.listdir(core.LOG_DIR):
        if n.startswith("datawatch_") and n[10:20] < cutoff:
            try:
                os.remove(os.path.join(core.LOG_DIR, n))
            except OSError:
                pass


def load(days=7):
    """Rows kept on disk for the last few days plus anything new in memory."""
    out = []
    if core.LOG_DIR and os.path.isdir(core.LOG_DIR):
        for n in sorted(os.listdir(core.LOG_DIR))[-60:]:
            if n.startswith("datawatch_") and n.endswith(".json"):
                if n[10:20] >= time.strftime("%Y-%m-%d", time.localtime(time.time() - days * 86400)):
                    d = core._jload(os.path.join(core.LOG_DIR, n), [])
                    if isinstance(d, list):
                        out.extend(d)
    with _lock:
        have = {(r["time"], r["program"]) for r in out}
        out.extend(r for r in ROWS if (r["time"], r["program"]) not in have)
    return out[-MAX_ROWS:]


def summary(days=1):
    """Plain-English totals per AI program: what it read, wrote, who it talked to, which folder kinds it opened."""
    since = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - days * 86400))
    progs = {}
    for r in load(days + 1):
        if r["time"] < since:
            continue
        s = progs.setdefault(r["program"], {"program": r["program"], "kind": r["kind"], "samples": 0, "read_mb": 0.0, "write_mb": 0.0,
                                            "max_connections": 0, "max_internet_addresses": 0, "folders": {}, "sensitive": {}, "cpu_avg": 0.0,
                                            "first": r["time"], "last": r["time"]})
        s["samples"] += 1
        s["read_mb"] += r["read_kb"] / 1024
        s["write_mb"] += r["write_kb"] / 1024
        s["cpu_avg"] += r["cpu"]
        s["max_connections"] = max(s["max_connections"], r["connections"])
        s["max_internet_addresses"] = max(s["max_internet_addresses"], r["internet_addresses"])
        s["last"] = r["time"]
        for k, v in r["folders"].items():
            s["folders"][k] = max(s["folders"].get(k, 0), v)
            if k in SENSITIVE:
                s["sensitive"][k] = max(s["sensitive"].get(k, 0), v)
    out = []
    for s in progs.values():
        s["cpu_avg"] = round(s["cpu_avg"] / max(1, s["samples"]), 1)
        s["read_mb"] = round(s["read_mb"], 1)
        s["write_mb"] = round(s["write_mb"], 1)
        s["minutes_watched"] = round(s["samples"] * INTERVAL / 60)
        out.append(s)
    out.sort(key=lambda s: (-len(s["sensitive"]), -s["read_mb"]))
    return {"programs": out, "days": days, "interval": INTERVAL, "running": _started,
            "note": "Disk read/write is everything the program read or wrote, not only your files. Folder kinds come from files it had open when DeezAI looked."}


def loop():
    global _started, _last_save
    if _started:
        return
    _started = True
    while True:
        try:
            rows = sample()
            with _lock:
                ROWS.extend(rows)
                del ROWS[:-MAX_ROWS]
            if time.time() - _last_save > 300:
                _last_save = time.time()
                _save()
        except Exception as e:  # never let the sampler kill the app
            print(f"datawatch: {e}", file=sys.stderr)
        time.sleep(INTERVAL)
