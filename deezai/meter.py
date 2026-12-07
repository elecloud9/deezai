# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Usage meter: whether each AI app/agent is in use or idle, per minute -> hourly and daily totals.

Records ONLY in-use minutes (no content, no keystrokes, no screenshots). One switch turns it off
and deletes its history (opt-out). Stored with the other data (encrypted when that mode is on).
"""
import os
import time

from . import core
from .core import _jdump, _jload, add

KEEP_DAYS = 30
MAX_APPS = 200


def _path():
    return os.path.join(core.LOG_DIR or ".", "meter.json")


def _cfg_path():
    return os.path.join(core.LOG_DIR or ".", "meter_settings.json")


def enabled():
    return not _jload(_cfg_path(), {}).get("opted_out", False)


def set_enabled(on):
    _jdump(_cfg_path(), {"opted_out": not on, "changed": core.now()})
    if not on:
        try:
            os.remove(_path())                        # opt-out deletes the history
        except OSError:
            pass
    add("settings", "INFO", f"Usage meter turned {'on' if on else 'off'}", "history deleted" if not on else "recording in-use minutes only")


def sample(in_use, when=None):
    """in_use: iterable of app/agent names that are in use right now. Call about once a minute."""
    if not enabled():
        return
    t = time.localtime(when or time.time())
    day, hour = time.strftime("%Y-%m-%d", t), t.tm_hour
    m = _jload(_path(), {})
    d = m.setdefault(day, {})
    for name in list(in_use)[:MAX_APPS]:
        hours = d.setdefault(name[:80], [0] * 24)
        hours[hour] = min(60, hours[hour] + 1)
    for old in sorted(m)[:-KEEP_DAYS]:
        m.pop(old)
    _jdump(_path(), m)


def report(days=7):
    m = _jload(_path(), {}) if enabled() else {}
    today = time.strftime("%Y-%m-%d")
    last = [time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400 * i)) for i in range(days - 1, -1, -1)]
    apps = sorted({a for d in last for a in m.get(d, {})})
    return {"enabled": enabled(), "today": today,
            "hours_today": {a: m.get(today, {}).get(a, [0] * 24) for a in apps if a in m.get(today, {})},
            "days": last, "daily": {a: [sum(m.get(d, {}).get(a, [0] * 24)) for d in last] for a in apps}}
