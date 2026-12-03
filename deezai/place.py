# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Home or away. DeezAI remembers your home router (on your say-so) and, anywhere else
(university, cafe, work), keeps to itself: tripwires answer only on this computer, stay silent,
the dashboard is never shared, and features that contact other machines are switched off.

Recognising home reads only what this computer already knows: its default gateway's address,
the gateway's hardware address from the local ARP cache, and the Wi-Fi name. Nothing is sent."""
import os
import platform
import re
import subprocess
import time

from . import core

MAX_HOMES = 5
# dashboard calls that reach other machines or people: off when away from home
AWAY_BLOCK = {
    "/api/scan-network": "Scanning the network",
    "/api/scan-nearby": "Listening for nearby Bluetooth devices",
    "/api/router": "Checking the router",
    "/api/router-grant": "Using the router",
    "/api/isp": "Looking up who owns an address",
    "/api/unifi": "Reading a UniFi controller",
    "/api/unifi-save": "Saving a UniFi controller",
    "/api/unifi-refresh": "Reading a UniFi controller",
    "/api/unifi-fingerprint": "Reading a UniFi controller",
    "/api/servers-check": "Checking servers",
    "/api/hub-pair": "Pairing household devices",
    "/hub/pair": "Pairing household devices",
    "/hub/report": "Household hub reports",
    "/api/serial-listen": "Listening to a USB / serial device",
}
REASON = ("is switched off away from home: on a shared network (university, cafe, work) it would contact "
          "other people's devices. Back home it works again.")


def _path():
    return os.path.join(core.LOG_DIR, "home_networks.json") if core.LOG_DIR else None


def _run(cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=6).stdout
    except Exception:
        return ""


def wifi_name():
    sysname = platform.system()
    if sysname == "Windows":
        m = re.search(r"^\s*SSID\s*:\s*(.+)$", _run(["netsh", "wlan", "show", "interfaces"]), re.M)
    elif sysname == "Darwin":
        m = re.search(r"Current Network Information:\s*\n\s*(.+?):", _run(["system_profiler", "SPAirPortDataType"]))
    else:
        out = _run(["iwgetid", "-r"]).strip() or next((ln.split(":", 1)[1] for ln in _run(["nmcli", "-t", "-f", "active,ssid", "dev", "wifi"]).splitlines()
                                                     if ln.startswith("yes:")), "")
        return out.strip() or None
    return m.group(1).strip() if m else None


def fingerprint():
    """What identifies the network this computer is on now, from local information only."""
    from .network import arp_table, default_gateway
    gw = default_gateway()
    mac = arp_table().get(gw) if gw else None
    return {"gateway": gw, "gateway_mac": mac, "wifi": wifi_name()}


def homes():
    d = core._jload(_path(), []) if core.LOG_DIR else []
    return d if isinstance(d, list) else []


def remember_home(fp=None, label=""):
    fp = fp or fingerprint()
    if not fp.get("gateway") and not fp.get("wifi"):
        return {"ok": False, "message": "Not connected to a network, so there is nothing to remember."}
    hs = [h for h in homes() if not _same(h, fp)]
    hs.insert(0, {**fp, "label": (label or fp.get("wifi") or "Home")[:40], "saved": time.strftime("%Y-%m-%d %H:%M")})
    core._jdump(_path(), hs[:MAX_HOMES])
    from . import perms
    perms.log("home-network", True, hs[0]["label"], "this network is treated as home: network features allowed")
    return {"ok": True, "label": hs[0]["label"]}


def forget_homes():
    core._jdump(_path(), [])
    from . import perms
    perms.log("home-network", False, "", "no network is treated as home now")
    return {"ok": True}


def _same(h, fp):
    if h.get("gateway_mac") and fp.get("gateway_mac"):
        return h["gateway_mac"] == fp["gateway_mac"]                # the router itself: the strongest sign
    return bool(h.get("gateway") and h.get("gateway") == fp.get("gateway") and h.get("wifi") == fp.get("wifi"))


def detect():
    """('home' | 'away', label or reason)."""
    hs = homes()
    if not hs:
        return "away", "no home network remembered yet"
    fp = fingerprint()
    for h in hs:
        if _same(h, fp):
            return "home", h.get("label") or "Home"
    return "away", fp.get("wifi") or "a network that is not your home"


def apply(place):
    """Set core.PLACE from 'home', 'away'/'campus' or 'auto'. Returns (place, why)."""
    if place in ("campus", "away"):
        core.PLACE, why = "away", "chosen"
    elif place == "home":
        core.PLACE, why = "home", "chosen"
    elif place == "auto":
        core.PLACE, why = detect()
    else:
        core.PLACE, why = None, ""
    if core.PLACE == "away":
        core.AGENT_NOTICE = False
    return core.PLACE, why


def status():
    return {"place": core.PLACE, "homes": [{"label": h.get("label"), "saved": h.get("saved")} for h in homes()],
            "blocked": sorted(set(AWAY_BLOCK.values())) if core.PLACE == "away" else []}


def blocked(path):
    """None if allowed, else a plain message."""
    if core.PLACE == "away" and path in AWAY_BLOCK:
        return f"{AWAY_BLOCK[path]} {REASON}"
    return None
