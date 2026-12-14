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
import re
import threading
import time

from . import core

REVIEW_DAYS = (7, 30, 90)
RANK = {"For info": 0, "Worth knowing": 1, "Needs a look": 2}
NOT_ACKABLE = {"holding"}          # the holding area has its own Freeze / Release / Keep decisions
# ...but only for a program still waiting there. "Holding area: X frozen by you" records a decision already made,
# so it can be cleared like any other finding (#91).
WAITING = ("Unsafe AI moved to holding area",)


def decided_in_holding(section, title):
    """True for a holding-area item that still waits for Freeze, Release or Keep."""
    return section in NOT_ACKABLE and str(title).startswith(WAITING)
_lock = threading.Lock()


def key(section, title):
    """One finding's key. Cut to the same lengths acknowledge() keeps, so a long title is always found again (#120)."""
    return f"{str(section)[:40]}|{str(title)[:300]}"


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
    if decided_in_holding(section, title):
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


MAX_BULK = 300     # one request can act on this many findings at most


def acknowledge_many(items, note="", days=30, by=""):
    """Acknowledge several findings with one reason and one look-again date.

    items: [{"section", "title", "level"}]. Each is checked on its own, so one that cannot be acknowledged (the holding
    area) does not stop the rest. Returns how many were done and which were skipped, and why.
    """
    if not isinstance(items, list) or not items:
        return {"ok": False, "message": "Select at least one finding."}
    done, skipped = 0, []
    for it in items[:MAX_BULK]:
        if not isinstance(it, dict):
            continue
        r = acknowledge(it.get("section", ""), it.get("title", ""), it.get("level", ""), note, days, by)
        if r.get("ok"):
            done += 1
        else:
            skipped.append({"title": str(it.get("title", ""))[:120], "why": r.get("message", "")})
            if r.get("message", "").startswith(("Write a few words", "Choose when")):
                return {"ok": False, "message": r["message"]}      # the same mistake for every item: say it once
    return {"ok": done > 0, "done": done, "skipped": skipped,
            "message": "" if done else "None of those could be acknowledged."}


def load_watch():
    d = core._jload(_path("watched.json"), {}) if core.LOG_DIR else {}
    return d if isinstance(d, dict) else {}


def watch(items, on=True, by=""):
    """Keep an eye on findings: they are listed as watched and DeezAI reports how often they come back.
    Watching changes nothing on the computer and does not change the counts."""
    if not isinstance(items, list) or not items:
        return {"ok": False, "message": "Select at least one finding."}
    now = time.strftime("%Y-%m-%d %H:%M")
    n = 0
    with _lock:
        d = load_watch()
        for it in items[:MAX_BULK]:
            if not isinstance(it, dict) or not it.get("section") or not it.get("title"):
                continue
            k = key(str(it["section"])[:40], str(it["title"])[:300])
            if on:
                d[k] = {"since": now, "by": str(by or "")[:40]}
            else:
                d.pop(k, None)
            n += 1
        core._jdump(_path("watched.json"), d)
    _history({"action": "watching" if on else "stopped watching", "section": "", "title": f"{n} findings",
              "by": str(by or "")[:40], "when": now})
    return {"ok": n > 0, "count": n}


def _log_files(days):
    """Log files from the last `days` days, oldest first."""
    if not core.LOG_DIR or not os.path.isdir(core.LOG_DIR):
        return []
    cutoff = time.strftime("%Y-%m-%d", time.localtime(time.time() - days * 86400))
    out = []
    for name in sorted(os.listdir(core.LOG_DIR)):
        m = re.match(r"deezai_(\d{4}-\d{2}-\d{2})(?:_\d+)?\.jsonl$", name)
        if m and m.group(1) >= cutoff:
            out.append((m.group(1), os.path.join(core.LOG_DIR, name)))
    return out


def repeat_stats(items, days=30):
    """For each selected finding: how many times and on how many days it was logged, first and last seen, and a plain
    reading of why it repeats. Only finding metadata from DeezAI's own log is read."""
    wanted = {}
    for it in (items if isinstance(items, list) else [])[:MAX_BULK]:
        if isinstance(it, dict) and it.get("section") and it.get("title"):
            wanted[key(str(it["section"])[:40], str(it["title"])[:300])] = it
    days = days if days in (7, 30, 90) else 30
    seen = {k: {"times": 0, "days": set(), "first": "", "last": "", "details": set()} for k in wanted}
    for day, path in _log_files(days):
        try:
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    try:
                        if line.startswith("enc1:"):
                            if not core.CIPHER:
                                continue
                            line = core.CIPHER.decrypt(line)
                        f = json.loads(line)
                    except Exception:
                        continue
                    r = seen.get(key(f.get("section"), f.get("title")))
                    if r is None:
                        continue
                    r["times"] += 1
                    r["days"].add(day)
                    t = str(f.get("time", ""))[:16]
                    r["first"] = r["first"] or t
                    r["last"] = t
                    if len(r["details"]) < 5:
                        r["details"].add(str(f.get("detail", ""))[:200])
        except OSError:
            continue
    out = []
    watched = load_watch()
    total_days = max(1, len({d for d, _ in _log_files(days)}))
    for k, it in wanted.items():
        r = seen[k]
        n_days = len(r["days"])
        out.append({"section": it["section"], "title": it["title"], "times": r["times"], "days_seen": n_days,
                    "days_logged": total_days, "first": r["first"], "last": r["last"],
                    "same_detail": len(r["details"]) <= 1, "watched": k in watched, "why": _why(r["times"], n_days, total_days, len(r["details"]))})
    out.sort(key=lambda x: (-x["times"], x["title"].lower()))
    return {"ok": True, "days": days, "stats": out}


def _why(times, n_days, total_days, n_details):
    """A plain reading, not a verdict: what the numbers suggest."""
    if times <= 1:
        return "Seen once in this period. It looks like a one-off event."
    if n_days >= max(2, int(total_days * 0.8)):
        return ("Seen on almost every day logged, with the same details each time. That usually means a standing setting "
                "or a program that is always there, so it will keep coming back until that changes." if n_details <= 1 else
                "Seen on almost every day logged, but the details change. Something keeps happening, so look at what changes.")
    if n_days == 1:
        return f"Seen {times} times, all on one day. It looks like a burst, for example one program running repeatedly."
    return f"Seen {times} times over {n_days} of the last {total_days} days logged. It comes and goes, so check what you were doing at those times."


def file_away(items, by=""):
    """Put acknowledged findings out of sight: they leave every box, stay acknowledged and in the history, and come back
    at their review date or if they get more serious. Returns how many were filed."""
    with _lock:
        d = load()
        stamp, n = time.strftime("%Y-%m-%d %H:%M"), 0
        for f in items:
            rec = d.get(key(f.get("section"), f.get("title")))
            if rec and not rec.get("filed"):
                rec["filed"] = stamp
                n += 1
        core._jdump(_path("acknowledged.json"), d)
    if n:
        _history({"action": f"cleared away ({n} findings)", "section": "", "title": "", "by": str(by or "")[:40], "when": time.strftime("%Y-%m-%d %H:%M")})
    return n


def clear_level(items, level, by=""):
    """Clear this list (#78, #120, #124): every finding the dashboard counts in one box, however many there are, cleared
    away for good: acknowledged and filed, so it leaves every box (it does not pile up in Acknowledged). Each stays in
    Acknowledgement history, where Take back returns it, and comes back by itself at its review date (30 days) or if it
    gets more serious.

    items: today's findings, already marked by apply(). The dashboard is sent only some findings (up to 100 per box), so the list is
    chosen here by its name, not from what the page can see. Acknowledged files away what is in it. A program still
    waiting in the holding area is decided there, so it is left.
    """
    if level == "Acknowledged":
        return {"ok": True, "done": file_away([f for f in items if "ack" in f and not f.get("filed")], by), "skipped": []}
    if level not in RANK:
        return {"ok": False, "message": "Which list?"}
    picked = [{"section": f.get("section", ""), "title": f.get("title", ""), "level": level} for f in items
              if f.get("level") == level and "ack" not in f and not f.get("decide_in_holding")]
    done, skipped = 0, []
    for i in range(0, len(picked), MAX_BULK):                   # the same rules as acknowledging by hand, a batch at a time
        r = acknowledge_many(picked[i:i + MAX_BULK], "Cleared from the list", 30, by)
        done += r.get("done", 0)
        skipped += r.get("skipped", [])
    skip = {(s.get("section"), s.get("title")) for s in skipped if isinstance(s, dict)}
    file_away([p for p in picked if (p["section"], p["title"]) not in skip], by)
    return {"ok": True, "done": done, "skipped": skipped}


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
    w = load_watch()
    now = time.time() if now is None else now
    for f in items:
        if decided_in_holding(f.get("section"), f.get("title")):
            f["decide_in_holding"] = True                       # the dashboard leaves it out of Clear and I know about these
        if w and key(f.get("section"), f.get("title")) in w:
            f["watched"] = w[key(f.get("section"), f.get("title"))].get("since", True)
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
            if rec.get("filed"):
                f["filed"] = True                               # cleared away (#124): out of every box until its review date
    return items


def is_quiet(section, title, level, now=None):
    """True if this finding should not count towards the verdict today."""
    f = {"section": section, "title": title, "level": level}
    apply([f], now)
    return "ack" in f
