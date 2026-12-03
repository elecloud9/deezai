# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Shared state, the finding record, the live log stream and encrypted JSON helpers."""
import datetime as dt
import json
import os
import re
import socket
import subprocess
import sys
import threading



ONCE_TMP = None


try:
    import psutil
except ImportError:
    if "--once" in sys.argv:
        # Quick-check mode: fetch what we need into a temporary folder that is removed afterwards
        import tempfile
        ONCE_TMP = tempfile.mkdtemp(prefix="deezai_once_")
        print("Quick check needs two Python packages (psutil, openpyxl) from the Python Package Index.")
        if "--yes" not in sys.argv and input("Download them into a temporary folder that is removed afterwards? [y/N] ").strip().lower() != "y":
            sys.exit("Nothing downloaded. Install them yourself with:  pip install psutil openpyxl")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "--target", ONCE_TMP, "psutil", "openpyxl"],
                       check=False)
        sys.path.insert(0, ONCE_TMP)
        try:
            import psutil
        except ImportError:
            sys.exit("Could not get psutil. Check your internet connection, or run:  pip install psutil")
    else:
        sys.exit("psutil is required:  pip install psutil   (or try the one-time mode:  python deezai.py --once)")


FAMILY = None          # child's name when the family audit is on


RISK = {"screen-capture": "HIGH", "autonomous-agent": "HIGH", "recon": "HIGH",
        "coding-agent": "MEDIUM", "agent-tooling": "MEDIUM", "automation": "MEDIUM",
        "local-llm": "LOW", "assistant": "LOW"}


# --------------------------------------------------------------------------
# Output helpers
# --------------------------------------------------------------------------
USE_COLOUR = sys.stdout.isatty() and os.name != "nt" or os.environ.get("WT_SESSION")


C = {"HIGH": "\033[91m", "MEDIUM": "\033[93m", "LOW": "\033[96m", "OK": "\033[92m",
     "B": "\033[1m", "END": "\033[0m"}


def col(text, key):
    return f"{C[key]}{text}{C['END']}" if USE_COLOUR else text


def now():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


findings = []          # every finding, for the report


events_lock = threading.Lock()


# --------------------------------------------------------------------------
# Logs flow: every finding is streamed, as it happens, to
#   <logdir>/deezai_YYYY-MM-DD.jsonl   (machine-readable, one event per line)
#   <logdir>/deezai_YYYY-MM-DD.log     (human-readable)
# One file pair per day; all days are combined into the spreadsheet.
# --------------------------------------------------------------------------
LOG_DIR = None


RUN_ID = dt.datetime.now().strftime("%Y%m%d-%H%M%S")


LOG_FIELDS = ["time", "run_id", "host", "section", "risk", "title", "detail"]


CIPHER = None      # secure_store.DataCipher when encrypted data mode is on


def private_open(path, mode="w", newline=None):
    """Open a file that only this user can read (0600 on macOS/Linux; Windows user folders are already private)."""
    flags = os.O_WRONLY | os.O_CREAT | (os.O_APPEND if "a" in mode else os.O_TRUNC) | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags, 0o600)
    try:
        os.chmod(path, 0o600)                 # also tightens files created by older versions
    except OSError:
        pass
    return os.fdopen(fd, mode, **({} if "b" in mode else {"encoding": "utf-8", "newline": newline}))


def private_dir(path):
    os.makedirs(path, mode=0o700, exist_ok=True)
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass


def _jdump(path, obj):
    if CIPHER:
        CIPHER.dump(path, obj)
    else:
        tmp = path + ".tmp"
        with private_open(tmp) as fh:
            json.dump(obj, fh, indent=1)
        os.replace(tmp, path)


def _jload(path, default):
    try:
        if CIPHER:
            return CIPHER.load(path)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        if text.startswith("enc1:"):
            return default               # encrypted, and no passphrase given
        return json.loads(text)
    except (OSError, ValueError):
        return default


RETENTION_DAYS = 90
MAX_LOG_BYTES = 20 * 1024 * 1024     # start a new part file after 20 MB
_PART = {}


def _log_base(day):
    """deezai_<day>[_<n>] - rolls to a new part when the current one is too big."""
    n = _PART.get(day, 1)
    while True:
        base = os.path.join(LOG_DIR, f"deezai_{day}" + (f"_{n}" if n > 1 else ""))
        try:
            if os.path.getsize(base + ".jsonl") < MAX_LOG_BYTES:
                break
        except OSError:
            break
        n += 1
    _PART[day] = n
    return base


def apply_retention(days=None):
    """Delete kept log files older than the retention period (default 90 days)."""
    import datetime as _dt
    days = RETENTION_DAYS if days is None else days
    if not LOG_DIR or not days or days <= 0:
        return 0
    cutoff = (_dt.date.today() - _dt.timedelta(days=days)).isoformat()
    removed = 0
    for name in os.listdir(LOG_DIR):
        m = re.match(r"deezai_(\d{4}-\d{2}-\d{2})(?:_\d+)?\.(jsonl|log)$", name)
        if m and m.group(1) < cutoff:
            try:
                os.remove(os.path.join(LOG_DIR, name))
                removed += 1
            except OSError:
                pass
    return removed


def log_event(f):
    if not LOG_DIR:
        return
    day = f["time"][:10]
    base = _log_base(day)
    line = json.dumps(f)
    with private_open(base + ".jsonl", "a") as fh:
        fh.write((CIPHER.encrypt(line) if CIPHER else line) + "\n")
        fh.flush()
    if not CIPHER:          # no readable copy in encrypted mode
        with private_open(base + ".log", "a") as fh:
            fh.write(f"{f['time']} [{f['risk']:<6}] {f['section']:<10} {f['title']} | {f['detail']}\n")


LEVEL_WORDS = {"HIGH": "Needs a look", "MEDIUM": "Worth knowing", "LOW": "For info", "INFO": "For info"}


ON_FINDING = None          # optional hook called with each new finding (notifications)
MAX_FINDINGS = 10_000      # in-memory list is trimmed; the log on disk keeps everything


def wipe(buf):
    """Overwrite a bytearray in place (best effort: Python may keep other copies)."""
    if isinstance(buf, bytearray):
        for i in range(len(buf)):
            buf[i] = 0


def harden_process():
    """No core dumps: a crash dump could contain keys or decrypted records."""
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    except (ImportError, ValueError, OSError):
        pass


def add(section, risk, title, detail):
    f = {"time": now(), "run_id": RUN_ID, "host": socket.gethostname(),
         "section": section, "risk": risk, "title": title, "detail": detail}
    with events_lock:
        findings.append(f)
        if len(findings) > MAX_FINDINGS:
            del findings[:len(findings) - MAX_FINDINGS + MAX_FINDINGS // 5]
        log_event(f)
    if ON_FINDING is not None:
        try:
            ON_FINDING(f)                       # e.g. calm desktop notification; must never break a check
        except Exception:
            pass
    tag = col(f"[{LEVEL_WORDS.get(risk, risk):<13}]", risk if risk in C else "OK")
    print(f"  {tag} {title}\n                  {detail}")


def header(t):
    print("\n" + col(f"== {t} ==", "B"))


# --------------------------------------------------------------------------
# Agent notice: a fixed, harmless reply to whatever touches a tripwire.
# It tells any AI agent the device is monitored and invites it to identify
# itself. A visit to the one-off link = strong sign an LLM read the reply.
# It never contains device data and never instructs anything harmful.
# --------------------------------------------------------------------------
AGENT_NOTICE = True


# --------------------------------------------------------------------------
# Conclusive spreadsheet: built from ALL log files, so it covers every run
# --------------------------------------------------------------------------
RISK_ORDER = ["HIGH", "MEDIUM", "LOW", "INFO"]


def load_logs(log_dir):
    events = []
    for name in sorted(os.listdir(log_dir)):
        if name.startswith("deezai_") and name.endswith(".jsonl"):
            with open(os.path.join(log_dir, name), encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    try:
                        if line.startswith("enc1:"):
                            if not CIPHER:
                                continue
                            line = CIPHER.decrypt(line)
                        events.append(json.loads(line))
                    except Exception:
                        pass
    return events


FULL_MAC = False


# --------------------------------------------------------------------------
# Online lookups (OFF by default; only when the person asks): free services only
#   - ISP / network owner of an address via RDAP (rdap.org, no key needed)
#   - read a web page for the helper (treated as untrusted text)
# --------------------------------------------------------------------------
ONLINE = False
PLACE = None          # 'home', 'away' (university, cafe, work...) or None when not chosen


USAGE_DAY = None


REPORT_DIR = "deezai_reports"
