# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Permissions log: every permission the person gives DeezAI (and takes back), with time and scope.

What is stored: the kind of permission, its target (an address, a port, a server name), granted or
withdrawn, and when. Never keys, passwords or content. Encrypted when DeezAI encryption is on.
"""
import os
import threading
import time

from . import core

KINDS = {
    "router": "Use my router / internet provider address",
    "network-scan": "Scan my home network (once)",
    "bluetooth": "Listen for nearby Bluetooth devices (once)",
    "serial": "Listen to a USB / serial device (once)",
    "online": "Online lookups",
    "rsa-key": "RSA key pair made on this computer",
    "feeds": "Feed list changed (news, Inoreader, CTF)",
    "unifi": "Read-only UniFi API key saved",
    "hub": "Household device paired",
    "server": "Watch a server",
    "meter": "Usage meter",
    "security-lab": "Security lab passcode",
    "cookies": "Read browser cookie and site-permission lists (names only)",
    "family": "Family AI audit (which AI services, for how long)",
    "helper": "Helper's brain (built in, on this computer, or a cloud AI)",
    "download": "Download a small helper model (once)",
    "home-network": "This network is my home (network features allowed here)",
}
STANDING = {"home-network", "helper", "family", "router", "online", "unifi", "hub", "server", "meter", "security-lab"}   # stay on until withdrawn
MAX = 2000
_lock = threading.Lock()


def _path():
    return os.path.join(core.LOG_DIR, "permissions.json") if core.LOG_DIR else None


def log(kind, granted=True, target="", detail=""):
    """Record a permission given or withdrawn. Never raises."""
    p = _path()
    if not p or kind not in KINDS:
        return
    with _lock:
        try:
            rows = core._jload(p, [])
            if not isinstance(rows, list):
                rows = []
            rows.append({"time": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": kind, "what": KINDS[kind],
                         "granted": bool(granted), "target": str(target)[:120], "detail": str(detail)[:200],
                         "standing": kind in STANDING})
            core._jdump(p, rows[-MAX:])
        except (OSError, ValueError):
            pass


def report():
    """Newest first, plus which standing permissions are still on (last word per kind+target)."""
    p = _path()
    rows = core._jload(p, []) if p else []
    rows = rows if isinstance(rows, list) else []
    last = {}
    for r in rows:
        if r.get("standing"):
            last[(r["kind"], r.get("target", ""))] = r
    active = [r for r in last.values() if r["granted"]]
    active.sort(key=lambda r: r["time"], reverse=True)
    return {"log": rows[::-1][:500], "active": active, "count": len(rows)}
