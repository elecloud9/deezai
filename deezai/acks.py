# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Acknowledged findings: "I know about this".

An acknowledged finding is never hidden. It stays on the dashboard in its own colour, with who acknowledged it, when,
why, and when to look again. It stops counting towards "Needs a look" until one of three things happens:
  - the review date passes (7, 30 or 90 days),
  - the finding becomes more serious than when it was acknowledged, or
  - someone takes the acknowledgement back.
Then it counts again. Every acknowledgement and take-back is kept in the history (ack_log.jsonl). Nothing is changed
on the computer: acknowledging is a note to yourself, not an action.
"""
import json
import os
import threading
import time

from . import core

REVIEW_DAYS = (7, 30, 90)
RANK = {"For info": 0, "Worth knowing": 1, "Needs a look": 2}
NOT_ACKABLE = {"holding"}          # the holding area has its own Freeze / Release / Keep decisions
_lock = threading.Lock()


def key(section, title):
    return f"{section}|{title}"


def _path(name):
    return os.path.join(core.LOG_DIR, name) if core.LOG_DIR else None


def load():
    d = core._jload(_path("acknowledged.json"), {}) if core.LOG_DIR else {}
    return d if isinstance(d, dict) else {}


def _history(entry):
    p = _path("ack_log.jsonl")
    if not p:
        return
    try:
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except OSError:
        pass


def history(limit=200):
    p = _path("ack_log.jsonl")
    out = []
    try:
        with open(p, encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    except (OSError, TypeError):
        pass
    return out[-limit:][::-1]


def acknowledge(section, title, level, note="", days=30, by=""):
    section, title = str(section)[:40], str(title)[:300]
    if not section or not title:
        return {"ok": False, "message": "Which finding?"}
    if section in NOT_ACKABLE:
        return {"ok": False, "message": "Items in the holding area are decided there (Freeze, Release or Keep)."}
    try:
        days = int(days)
    except (TypeError, ValueError):
        days = 30
    if days not in REVIEW_DAYS:
        return {"ok": False, "message": "Choose when to look again: 7, 30 or 90 days."}
    note = " ".join(str(note or "").split())[:300]
    if len(note) < 3:
        return {"ok": False, "message": "Write a few words on why this is expected, so you remember later."}
    now = time.time()
    rec = {"section": section, "title": title, "level": level if level in RANK else "Needs a look", "note": note,
           "by": str(by or "")[:40], "when": time.strftime("%Y-%m-%d %H:%M", time.localtime(now)), "at": now,
           "review": time.strftime("%Y-%m-%d", time.localtime(now + days * 86400)), "review_at": now + days * 86400, "days": days}
    with _lock:
        d = load()
        d[key(section, title)] = rec
        core._jdump(_path("acknowledged.json"), d)
    _history({"action": "acknowledged", **{k: rec[k] for k in ("section", "title", "level", "note", "by", "when", "review")}})
    return {"ok": True, "ack": rec}


def take_back(section, title, by="", reason="taken back"):
    with _lock:
        d = load()
        rec = d.pop(key(section, title), None)
        if rec is None:
            return {"ok": False, "message": "That finding was not acknowledged."}
        core._jdump(_path("acknowledged.json"), d)
    _history({"action": reason, "section": section, "title": title, "by": str(by or "")[:40],
              "when": time.strftime("%Y-%m-%d %H:%M")})
    return {"ok": True}


def apply(items, now=None):
    """Mark findings. Adds f["ack"] (still acknowledged) or f["ack_due"] (review date passed or it got worse)."""
    d = load()
    now = time.time() if now is None else now
    for f in items:
        rec = d.get(key(f.get("section"), f.get("title")))
        if not rec:
            continue
        worse = RANK.get(f.get("level"), 0) > RANK.get(rec.get("level"), 2)
        if worse:
            f["ack_due"] = dict(rec, why="It has become more serious since you acknowledged it.")
        elif now >= rec.get("review_at", 0):
            f["ack_due"] = dict(rec, why=f"Review date reached ({rec.get('review')}). Check it is still expected.")
        else:
            f["ack"] = rec
    return items


def is_quiet(section, title, level, now=None):
    """True if this finding should not count towards the verdict today."""
    f = {"section": section, "title": title, "level": level}
    apply([f], now)
    return "ack" in f
