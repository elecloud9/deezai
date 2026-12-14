# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""White-box baseline: learns what is normal on this computer and explains anything unusual.

Not a black-box model. It keeps plain counts you can read, edit or reset:
  agents     - which AI programs run, and at which hours
  pairs      - which agent talks to which AI service
  ports      - which ports are normally listening
Rules (each finding says which rule fired and why):
  NEW_AGENT    an AI program never seen before           (after the learning period)
  NEW_PAIR     an agent talking to a service it never used before
  ODD_HOUR     an agent active at an hour it is almost never active (< 3% of its activity, 50+ observations)
  NEW_PORT     a port listening that never listened before. Ports from 49152 up are handed out at random by the
               system (dynamic ports), so those are learned per program and protocol, not per number (#124):
               one finding when a program first uses them, not one for every new number.
The first 7 days are a learning period: everything is recorded, nothing is flagged.
Stored with the other data (encrypted when encrypted mode is on).
"""
import os
import time

from . import core
from .core import _jdump, _jload, add, now

LEARNING_DAYS = 7
MAX_ITEMS = 2000
DYNAMIC_FROM = 49152      # the dynamic (short-lived) port range on Windows and in the IANA rules: 49152-65535


def port_key(p):
    """How a listening port is remembered: by number, or, for a dynamic port, by its program and protocol."""
    proto = str(p.get("proto", "?"))
    try:
        dynamic = int(p.get("port", 0)) >= DYNAMIC_FROM
    except (TypeError, ValueError):
        dynamic = False
    return (f"dynamic/{proto} ({p.get('program', '?')})", True) if dynamic else (f"{p.get('port')}/{proto}", False)


def _path():
    return os.path.join(core.LOG_DIR or ".", "baseline.json")


def load():
    b = _jload(_path(), {})
    b.setdefault("started", time.time())
    for k in ("agents", "pairs", "ports"):
        b.setdefault(k, {})
    return b


def save(b):
    for k in ("agents", "pairs", "ports"):
        if len(b[k]) > MAX_ITEMS:                       # bounded: forget the least recently seen
            for key in sorted(b[k], key=lambda x: b[k][x].get("last", 0))[:len(b[k]) - MAX_ITEMS]:
                b[k].pop(key)
    _jdump(_path(), b)


def learning(b):
    return time.time() - b["started"] < LEARNING_DAYS * 86400


def observe(agents=(), pairs=(), ports=(), when=None):
    """Feed what is happening now. Returns the list of unusual things found (also logged as findings)."""
    b = load()
    t = when or time.time()
    hour = time.localtime(t).tm_hour
    quiet = learning(b)
    unusual = []

    def flag(rule, title, why):
        unusual.append({"rule": rule, "title": title, "why": why})
        if not quiet:
            add("baseline", "MEDIUM" if rule in ("NEW_AGENT", "NEW_PAIR", "NEW_PORT") else "LOW", title, f"{rule}: {why}")

    for a in agents:
        name, active = a["name"], a.get("state") == "active"
        rec = b["agents"].get(name)
        if rec is None:
            flag("NEW_AGENT", f"New AI program: {name}", "it has never been seen on this computer before")
            rec = b["agents"][name] = {"first": t, "seen": 0, "active": 0, "hours": [0] * 24}
        rec["seen"] += 1
        rec["last"] = t
        if active:
            total = rec["active"]
            if total >= 50 and rec["hours"][hour] / total < 0.03:
                flag("ODD_HOUR", f"{name} is active at an unusual time",
                     f"it is almost never active around {hour:02d}:00 ({rec['hours'][hour]} of {total} active checks)")
            rec["active"] += 1
            rec["hours"][hour] += 1
    for agent, service in pairs:
        key = f"{agent} -> {service}"
        if key not in b["pairs"]:
            flag("NEW_PAIR", f"{agent} contacted {service} for the first time", "this agent has never used this AI service before")
            b["pairs"][key] = {"first": t, "count": 0}
        b["pairs"][key]["count"] += 1
        b["pairs"][key]["last"] = t
    for p in ports:
        key, dynamic = port_key(p)
        if key not in b["ports"]:
            if p.get("exposed") and dynamic:
                flag("NEW_PORT", f"{p.get('program', '?')} opened short-lived {p.get('proto', '?')} ports (from {DYNAMIC_FROM})",
                     "this program has not used dynamic ports open to the network before; new numbers from it are expected and are not reported one by one")
            elif p.get("exposed"):
                flag("NEW_PORT", f"New open port {key} ({p.get('program', '?')})", "this port has not been listening before")
            b["ports"][key] = {"first": t, "program": p.get("program", "?")}
        b["ports"][key]["last"] = t
    save(b)
    return unusual


def summary():
    b = load()
    days = (time.time() - b["started"]) / 86400
    return {"learning": learning(b), "days": round(days, 1), "learning_days": LEARNING_DAYS,
            "agents": {k: {"seen": v["seen"], "active": v["active"],
                           "usual_hours": [h for h, n in enumerate(v["hours"]) if v["active"] and n / v["active"] >= 0.1]}
                       for k, v in b["agents"].items()},
            "pairs": {k: v["count"] for k, v in b["pairs"].items()},
            "ports": {k: v["program"] for k, v in b["ports"].items()}}


def forget(kind, key):
    """Remove one learned item (it will be treated as new next time)."""
    b = load()
    if kind in ("agents", "pairs", "ports"):
        b[kind].pop(key, None)
        save(b)
        add("baseline", "INFO", f"Forgot {kind[:-1]}: {key}", "removed from the learned baseline by you")


def reset():
    _jdump(_path(), {"started": time.time(), "agents": {}, "pairs": {}, "ports": {}})
    add("baseline", "INFO", "Learned baseline reset", f"learning again for {LEARNING_DAYS} days")
    return now()
