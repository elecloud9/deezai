# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Family AI audit: which AI services a child's device uses (no content)."""
import datetime as dt
import socket
from concurrent.futures import ThreadPoolExecutor
from .core import psutil

from . import core
from .core import add, now
from .signatures import FAMILY_SERVICES


FAMILY_USE = {}        # service -> {"first","last","samples","late"}


FAMILY_SAMPLE_SECONDS = 2


def resolve_family_ips():
    ip_map = {}

    def res(item):
        svc, d = item
        try:
            for info in socket.getaddrinfo(d, 443, proto=socket.IPPROTO_TCP):
                ip_map[info[4][0]] = svc
        except OSError:
            pass
    pairs = [(svc, d) for svc, v in FAMILY_SERVICES.items() for d in v["domains"]]
    with ThreadPoolExecutor(16) as ex:
        list(ex.map(res, pairs))
    return ip_map


def family_sample(ip_map, conns):
    """Record which family-audit services are in use right now (metadata only)."""
    t = dt.datetime.now()
    seen = {ip_map[c.raddr.ip] for c in conns
            if c.raddr and c.status == psutil.CONN_ESTABLISHED and c.raddr.ip in ip_map}
    for svc in seen:
        u = FAMILY_USE.get(svc)
        late = t.hour >= 22 or t.hour < 6
        if not u:
            u = FAMILY_USE[svc] = {"first": now(), "last": now(), "samples": 0, "late": 0}
            cat = FAMILY_SERVICES[svc]["cat"]
            risk = "HIGH" if cat == "companion" else "MEDIUM"
            add("family", risk, f"{core.FAMILY} is using {svc}",
                f"category={cat}; parental controls: {FAMILY_SERVICES[svc]['controls']}")
        u["last"] = now()
        u["samples"] += 1
        if late:
            if u["late"] == 0:
                add("family", "MEDIUM", f"Late-night AI use: {svc}", f"{core.FAMILY}'s device at {t.strftime('%H:%M')}")
            u["late"] += 1


def family_summary():
    """Write minutes per service to the log so the spreadsheet can total them."""
    for svc, u in FAMILY_USE.items():
        mins = round(u["samples"] * FAMILY_SAMPLE_SECONDS / 60, 1)
        add("family", "LOW", f"Family audit total: {svc}",
            f"child={core.FAMILY}; minutes={mins}; late_minutes={round(u['late'] * FAMILY_SAMPLE_SECONDS / 60, 1)}; "
            f"first={u['first']}; last={u['last']}; category={FAMILY_SERVICES[svc]['cat']}")
