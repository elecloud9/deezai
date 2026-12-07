# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Free vs paid AI: billing type, usage gauges and daily limits."""
import json
import os
from .core import psutil

from . import core
from .agents import _ai_label, proc_name
from .core import add, now
from .helper import HELPER_TOKENS
from .signatures import KEY_NAMES, PAY_PER_USE, SUBSCRIPTION


USAGE = {}          # (agent, service) -> {"conns": set, "seconds": float, "first", "last", "over": bool}


def billing_type(service):
    if service in PAY_PER_USE:
        return "Pay per use (API)"
    if service in SUBSCRIPTION:
        return "Free app or subscription"
    return "Unknown"


def paid_key_names(pid):
    """Names (never values) of paid AI API keys set for a process."""
    try:
        return sorted(k for k in psutil.Process(pid).environ() if KEY_NAMES.match(k))
    except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
        return []


def budgets_path():
    return os.path.join(core.LOG_DIR or ".", "budgets.json")


def load_budgets():
    try:
        with open(budgets_path(), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def set_budget(agent, max_requests):
    b = load_budgets()
    if max_requests:
        b[agent] = {"max_requests_per_day": int(max_requests)}
    else:
        b.pop(agent, None)
    with core.private_open(budgets_path()) as fh:
        json.dump(b, fh, indent=1)
    return b


def usage_sample(ip_map, conns, ai_names, interval):
    """Count requests and connected time per agent and AI service; check daily limits."""
    if core.USAGE_DAY != now()[:10]:
        if USAGE:
            usage_summary()
        USAGE.clear()
        core.USAGE_DAY = now()[:10]
    budgets = load_budgets()
    seen = set()
    for c in conns:
        if not c.raddr or c.status != psutil.CONN_ESTABLISHED or c.raddr.ip not in ip_map:
            continue
        agent = ai_names.get(c.pid) or _ai_label(c.pid) or proc_name(c.pid or 0)
        svc = ip_map[c.raddr.ip]
        k = (agent, svc)
        if k not in USAGE and len(USAGE) >= 500:          # bounded number of agent/service pairs
            continue
        u = USAGE.setdefault(k, {"conns": set(), "count": 0, "seconds": 0.0, "first": now(), "last": now(), "over": False,
                                 "keys": paid_key_names(c.pid) if c.pid else []})
        conn_id = (c.laddr.port, c.raddr.ip, c.raddr.port)
        if conn_id not in u["conns"]:
            u["count"] += 1
            u["conns"].add(conn_id)
            if len(u["conns"]) > 5000:                   # remember only recent connections; the count keeps going
                u["conns"] = set(list(u["conns"])[-1000:])
        u["last"] = now()
        if k not in seen:
            u["seconds"] += interval
            seen.add(k)
        lim = budgets.get(agent, {}).get("max_requests_per_day")
        if lim and u["count"] > lim and not u["over"]:
            u["over"] = True
            add("usage", "HIGH" if billing_type(svc).startswith("Pay") else "MEDIUM",
                f"Over usage: {agent} passed its daily limit",
                f"{u['count']} requests to {svc} today (limit {lim}); {billing_type(svc)}")


def usage_rows():
    rows = []
    for (agent, svc), u in USAGE.items():
        rows.append({"agent": agent, "service": svc, "billing": billing_type(svc), "requests": u["count"],
                     "minutes": round(u["seconds"] / 60, 1), "keys": u["keys"], "over": u["over"],
                     "limit": load_budgets().get(agent, {}).get("max_requests_per_day"), "last": u["last"]})
    rows.append({"agent": "DeezAI helper", "service": "local model" if HELPER_TOKENS["prompt"] else "built-in answers",
                 "billing": "Free (local)", "requests": None, "minutes": None, "keys": [], "over": False, "limit": None,
                 "last": "", "tokens": HELPER_TOKENS["prompt"] + HELPER_TOKENS["answer"]})
    return sorted(rows, key=lambda r: (not r["billing"].startswith("Pay"), -(r["requests"] or 0)))


def usage_summary():
    for r in usage_rows():
        if r["agent"] == "DeezAI helper":
            continue
        add("usage", "LOW", f"Usage total: {r['agent']} -> {r['service']}",
            f"billing={r['billing']}; requests={r['requests']}; minutes={r['minutes']}; "
            f"paid_keys={','.join(r['keys']) or 'none seen'}; limit={r['limit'] or 'none'}")
