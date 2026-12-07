# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Today's tally of jobs done and things checked, for the abacus on the function cube screen.

Counts only (no names, no content). Kept per day; older days are dropped after a week.
"""
import os
import threading
import time

from . import core

ROWS = [("checks", "Full checks"), ("spots", "Spot checks"), ("programs", "AI programs looked at"),
        ("scans", "Network scans"), ("devices", "Devices seen"), ("files", "Files and text checked"),
        ("servers", "Server checks"), ("system", "System checks"), ("ctf", "CTF tools used")]
KEYS = {k for k, _ in ROWS}
_lock = threading.Lock()
_mem = {}


def _path():
    return os.path.join(core.LOG_DIR, "tally.json") if core.LOG_DIR else None


def _today():
    return time.strftime("%Y-%m-%d")


def _load():
    p = _path()
    if p and not _mem:
        d = core._jload(p, {})
        if isinstance(d, dict):
            _mem.update(d)
    return _mem


def bump(key, n=1):
    """Add n to today's count for key. Never raises: a tally must not break a real job."""
    if key not in KEYS:
        return
    try:
        n = max(0, int(n))
    except (TypeError, ValueError):
        return
    if not n:
        return
    with _lock:
        d = _load()
        day = d.setdefault(_today(), {})
        day[key] = day.get(key, 0) + n
        for old in sorted(d)[:-7]:
            d.pop(old, None)
        p = _path()
        if p:
            try:
                core._jdump(p, d)
            except OSError:
                pass


def today():
    with _lock:
        day = dict(_load().get(_today(), {}))
    return {"date": _today(), "rows": [{"key": k, "label": lab, "count": day.get(k, 0)} for k, lab in ROWS]}
