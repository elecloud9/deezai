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
    _NET["t"] = 0
    _apply_online()
    return core.PLACE, why


# ---------------------------------------------------------------- airplane mode
# A customisable "airplane mode" for school, university, work or exam networks: the person picks a
# profile (or ticks their own switches), and DeezAI keeps to those rules until airplane mode is off.
# Each switch is a group of features. Ticked = switched OFF while airplane mode is on.
GROUPS = {
    "scans":     ("Network scans", "Looking for other devices on the network", ["/api/scan-network"]),
    "bluetooth": ("Bluetooth listening", "Listening for nearby Bluetooth devices", ["/api/scan-nearby"]),
    "router":    ("Router, ISP and UniFi", "Reading the router, the provider or a UniFi controller",
                  ["/api/router", "/api/router-grant", "/api/isp", "/api/unifi", "/api/unifi-save", "/api/unifi-refresh", "/api/unifi-fingerprint"]),
    "servers":   ("Server checks", "Contacting your servers", ["/api/servers-check"]),
    "household": ("Household pairing", "Pairing and hub reports from other devices", ["/api/hub-pair", "/hub/pair", "/hub/report"]),
    "usb":       ("USB / serial listening", "Listening to a plugged-in device", ["/api/serial-listen"]),
    "online":    ("Online lookups and cloud AI", "Anything that goes to the internet: CVE watch, who's who, cloud status, the cloud helper, model downloads",
                  ["/api/online", "/api/sec/cve", "/api/whoiswho", "/api/cloud-refresh", "/api/brain-pull", "/api/firmware-check",
                   "/api/feeds-refresh", "/api/rules-update"]),
    "practice":  ("Security practice tools", "Sandbox runs and CTF file checks (many school and work rules forbid hacking tools on their network)",
                  ["/api/ctf/run", "/api/ctf/inspect"]),
    "sharing":   ("Dashboard on other screens", "Opening DeezAI from a tablet or phone; it stays on this computer only", []),
    "tripwires": ("Tripwires answer others", "Tripwires stay silent to other machines (still noted here)", []),
    "notices":   ("Pop-up notices", "No desktop notifications (quiet in class or meetings); findings are still listed", []),
}
PROFILES = {
    "public":  ("Cafe and public Wi-Fi", "The usual away rules: nothing that contacts other people's devices.",
                ["scans", "bluetooth", "router", "servers", "household", "usb", "sharing", "tripwires"]),
    "school":  ("School or university", "Away rules, plus no security practice tools and quiet notices.",
                ["scans", "bluetooth", "router", "servers", "household", "usb", "sharing", "tripwires", "practice", "notices"]),
    "work":    ("Work or office", "Away rules, plus no practice tools and no online lookups (company networks often watch these).",
                ["scans", "bluetooth", "router", "servers", "household", "usb", "sharing", "tripwires", "practice", "online"]),
    "exam":    ("Exam or test", "Everything that reaches out is off, and no pop-ups. DeezAI only watches this computer.",
                list(GROUPS)),
    "custom":  ("My own switches", "You choose each switch below.", []),
}
DEFAULT_AWAY = "public"          # away from home with no airplane choice: the long-standing away rules


def _apath():
    return os.path.join(core.LOG_DIR, "airplane.json") if core.LOG_DIR else None


_A = {}


def airplane():
    """Saved settings: on (manual), profile, custom switches, network -> profile."""
    if not _A:
        d = core._jload(_apath(), {}) if core.LOG_DIR else {}
        d = d if isinstance(d, dict) else {}
        _A.update({"on": bool(d.get("on")), "profile": d.get("profile") if d.get("profile") in PROFILES else "school",
                   "custom": [g for g in d.get("custom", []) if g in GROUPS], "networks": d.get("networks", [])[:20]})
        _A["online_before"] = None                          # memory only: the saved online.json stays the person's choice
    return _A


def _save():
    if core.LOG_DIR:
        core._jdump(_apath(), {k: v for k, v in _A.items() if k != "online_before"})


def _groups_of(profile):
    return set(airplane()["custom"]) if profile == "custom" else set(PROFILES[profile][2])


def network_profile(fp=None):
    """The profile the person linked to the network they are on now (e.g. eduroam -> school), or None."""
    nets = airplane()["networks"]
    if not nets:
        return None
    fp = fp or fingerprint()
    for n in nets:
        if (n.get("wifi") and n.get("wifi") == fp.get("wifi")) or (n.get("gateway_mac") and n.get("gateway_mac") == fp.get("gateway_mac")):
            return n.get("profile") if n.get("profile") in PROFILES else None
    return None


_NET = {"profile": None, "t": 0}


def active():
    """(why, profile) when rules apply now, else (None, None). why: 'airplane' | 'network' | 'away'."""
    a = airplane()
    if a["on"]:
        return "airplane", a["profile"]
    if core.PLACE == "away":
        if time.time() - _NET["t"] > 60:                     # look at the network at most once a minute
            _NET.update(profile=network_profile(), t=time.time())
        return ("network", _NET["profile"]) if _NET["profile"] else ("away", DEFAULT_AWAY)
    return None, None


def off_groups():
    why, prof = active()
    return _groups_of(prof) if prof else set()


def off(group):
    return group in off_groups()


def _apply_online():
    """Online lookups off while the active rules say so; the person's own choice comes back afterwards."""
    a = airplane()
    if "online" in off_groups():
        if a.get("online_before") is None:
            a["online_before"] = bool(core.ONLINE)
        core.ONLINE = False
    elif a.get("online_before") is not None:
        core.ONLINE = bool(a["online_before"])
        a["online_before"] = None
    _save()


def set_airplane(on=None, profile=None, custom=None, link_network=None):
    a = airplane()
    if profile in PROFILES:
        a["profile"] = profile
    if custom is not None:
        a["custom"] = [g for g in custom if g in GROUPS]
        a["profile"] = "custom" if profile is None else a["profile"]
    if on is not None:
        a["on"] = bool(on)
    if link_network is not None:
        fp = fingerprint()
        nets = [n for n in a["networks"] if not (n.get("wifi") and n.get("wifi") == fp.get("wifi"))]
        if link_network in PROFILES and (fp.get("wifi") or fp.get("gateway_mac")):
            nets.insert(0, {"wifi": fp.get("wifi"), "gateway_mac": fp.get("gateway_mac"), "profile": link_network,
                            "label": (fp.get("wifi") or fp.get("gateway") or "this network")[:40]})
        a["networks"] = nets[:20]
        _NET["t"] = 0
    _save()
    _apply_online()
    from . import perms
    perms.log("airplane-mode", a["on"], PROFILES[a["profile"]][0], "switches: " + ", ".join(sorted(off_groups())) if off_groups() else "no switches")
    if a["on"]:
        core.AGENT_NOTICE = False
    return airplane_status()


def airplane_status():
    a = airplane()
    why, prof = active()
    return {"on": a["on"], "profile": a["profile"], "custom": a["custom"], "active": why, "active_profile": prof,
            "off": sorted(off_groups()),
            "groups": {k: {"name": v[0], "about": v[1]} for k, v in GROUPS.items()},
            "profiles": {k: {"name": v[0], "about": v[1], "off": sorted(_groups_of(k))} for k, v in PROFILES.items()},
            "networks": [{"label": n.get("label"), "profile": n.get("profile")} for n in a["networks"]]}


def status():
    return {"place": core.PLACE, "homes": [{"label": h.get("label"), "saved": h.get("saved")} for h in homes()],
            "blocked": sorted({GROUPS[g][0] for g in off_groups()}), "airplane": airplane_status()}


def blocked(path):
    """None if allowed, else a plain message."""
    why, prof = active()
    if not prof:
        return None
    for g in _groups_of(prof):
        if path in GROUPS[g][2]:
            name = GROUPS[g][0]
            if why == "away":
                return f"{name} {REASON}"
            return (f"{name} is switched off in airplane mode ({PROFILES[prof][0]}). "
                    "Turn airplane mode off, or change its switches, on the dashboard.")
    return None
