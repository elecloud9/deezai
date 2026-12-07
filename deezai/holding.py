# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Holding area for anything potentially malicious, and the person-initiated Freeze."""
import os
import threading
from .core import psutil

from . import core
from .core import _jdump, _jload, add, col, now
from .signatures import match_signature


# --------------------------------------------------------------------------
# Holding area: anything that looks potentially malicious is placed here with
# its evidence, and an "Unsafe AI" message is raised. The person decides:
#   release  - "I trust it"
#   freeze   - suspend a LOCAL AI program (reversible with unfreeze); only on
#              programs DeezAI identified as AI, never system processes or itself
# Remote addresses cannot be frozen; they are held for review with advice.
# --------------------------------------------------------------------------
HOLD_LOCK = threading.Lock()


MAX_HELD = 500


def holding_path():
    return os.path.join(core.LOG_DIR or ".", "holding.json")


def load_holding():
    return _jload(holding_path(), {})


def _save_holding(h):
    _jdump(holding_path(), h)


def hold(kind, name, reason, evidence, pids=None, address=None):
    """Place something in the holding area (or add evidence if already there)."""
    key = f"{kind}:{address or name}"
    with HOLD_LOCK:
        h = load_holding()
        e = h.get(key)
        new = e is None or e["status"] == "released"
        if new:
            e = {"id": key, "kind": kind, "name": name, "address": address, "pids": pids or [],
                 "reasons": [], "evidence": [], "first": now(), "status": "held"}
        e["last"] = now()
        if reason not in e["reasons"]:
            e["reasons"].append(reason)
        e["evidence"] = (e["evidence"] + [f"{now()[11:]} {evidence}"])[-20:]
        if pids:
            e["pids"] = sorted(set(e["pids"]) | set(pids))[:20]
        h[key] = e
        if len(h) > MAX_HELD:                            # drop the oldest released items first
            for k in sorted(h, key=lambda k: (h[k]["status"] != "released", h[k]["last"]))[:len(h) - MAX_HELD]:
                h.pop(k)
        _save_holding(h)
    if new and kind == "practice":
        add("holding", "INFO", f"Practice item added to the holding area: {name}", evidence)
    elif new:
        msg = f"UNSAFE AI: {name} - {reason}. Moved to the holding area."
        bar = "!" * min(len(msg) + 4, 100)
        print("\n" + col(bar, "HIGH") + "\n" + col(f"  {msg}", "HIGH") + "\n" + col(bar, "HIGH"))
        add("holding", "HIGH", f"Unsafe AI moved to holding area: {name}", f"{reason}; {evidence}")
    return e


PRACTICE_PIDS = set()     # harmless sleep programs DeezAI started for the person to practise on


def practice():
    """Start a harmless program that sleeps for 10 minutes and put it in the holding area, so Freeze can be tried safely."""
    import subprocess
    import sys
    cmd = [sys.executable, "-c", "import time; time.sleep(600)"]
    if getattr(sys, "frozen", False):          # the one-file program: use a plain sleeping shell instead
        cmd = ["cmd", "/c", "timeout", "/t", "600", "/nobreak"] if os.name == "nt" else ["sleep", "600"]
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    PRACTICE_PIDS.add(proc.pid)
    return hold("practice", "Practice program (harmless, made by you)", "practice: nothing is wrong",
                "DeezAI started a program that only waits 10 minutes, so you can try Freeze and Unfreeze", pids=[proc.pid])


def _safe_to_freeze(pid):
    if pid in PRACTICE_PIDS:
        return True
    if pid in (os.getpid(), os.getppid()) or pid <= 4:
        return False
    try:
        p = psutil.Process(pid)
        text = f"{p.name()} {p.exe() or ''} {' '.join(p.cmdline())}".lower()
        return bool(match_signature(text))       # only programs identified as AI
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        return False


def holding_action(key, action):
    """Person-initiated only. Returns (ok, message)."""
    with HOLD_LOCK:
        h = load_holding()
        e = h.get(key)
        if not e:
            return False, "Not in the holding area."
        done, failed = [], []
        if action in ("freeze", "unfreeze", "release") and e["kind"] in ("local", "practice"):
            for pid in e["pids"]:
                try:
                    p = psutil.Process(pid)
                    if action == "freeze":
                        if not _safe_to_freeze(pid):
                            failed.append(pid)
                            continue
                        p.suspend()
                    elif e["status"] == "frozen":
                        p.resume()
                    done.append(pid)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    failed.append(pid)
        elif action == "freeze":
            return False, "Only programs on this computer can be frozen."
        if action == "freeze" and not done:
            return False, "Could not freeze it (it may have closed, or needs administrator rights)."
        e["status"] = {"freeze": "frozen", "unfreeze": "held", "release": "released"}.get(action, e["status"])
        e["last"] = now()
        h[key] = e
        _save_holding(h)
    add("holding", "MEDIUM" if action != "release" else "LOW",
        f"Holding area: {e['name']} {e['status']} by you", f"action={action} pids={done} not={failed}")
    return True, f"{e['name']} is now {e['status']}."
