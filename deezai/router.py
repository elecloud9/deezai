# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Router and internet provider (ISP): one place for the router at your gateway address (often 192.168.1.1).

Nothing contacts the router until you give permission for that exact address. Permission is stored with the
date, can be withdrawn at any time, and has to be given again if the gateway address changes.
With permission DeezAI (read-only, never logs in):
  - measures how quickly the router answers;
  - loads its front page once (no password) to recognise the make (UniFi, BT, Sky, Virgin Media, TP-Link ...);
  - checks which management doors are open (Telnet, SSH, web admin, TR-069, Winbox ...);
  - with online lookups on, finds your public address and which ISP owns it.
"""
import http.client
import ipaddress
import re
import socket
import ssl
import time

from . import core
from .core import add
from .signatures import ROUTER_ADMIN_PORTS

MAKES = [  # (pattern seen in the router's page, server header or certificate, name, admin hint)
    (r"unifi|ubiquiti|ubnt|udm|unifi os", "Ubiquiti UniFi", "unifi"),
    (r"bt smart hub|home hub|bthomehub|bt hub", "BT Smart Hub", ""),
    (r"sky ?(broadband|hub|q)|skyhub", "Sky Broadband Hub", ""),
    (r"virgin ?media|hub [3-6]|super ?hub", "Virgin Media Hub", ""),
    (r"plusnet", "Plusnet Hub", ""), (r"talktalk", "TalkTalk router", ""), (r"vodafone", "Vodafone router", ""), (r"ee smart hub|brightbox", "EE Smart Hub", ""),
    (r"tp-?link|archer|deco", "TP-Link", ""), (r"netgear|orbi|nighthawk", "NETGEAR", ""), (r"asus|rt-ax|rt-ac|asuswrt", "ASUS", ""),
    (r"linksys|velop", "Linksys", ""), (r"mikrotik|routeros|webfig", "MikroTik", ""), (r"fritz!?box|avm", "AVM FRITZ!Box", ""),
    (r"draytek|vigor", "DrayTek", ""), (r"openwrt|luci", "OpenWrt", ""), (r"pfsense", "pfSense", ""), (r"opnsense", "OPNsense", ""),
    (r"huawei", "Huawei", ""), (r"zte", "ZTE", ""), (r"synology|srm", "Synology router", ""), (r"eero", "eero", ""), (r"google (nest )?wifi|onhub", "Google Nest Wifi", ""),
    (r"technicolor|sagemcom|arcadyan|sercomm", "ISP-supplied router", ""),
]
ADVICE = {
    23: "Telnet is open: it sends passwords unencrypted. Turn it off in the router settings.",
    7547: "TR-069 (the ISP's remote management) answers on your home network. That is normal for many ISP routers, but it should never be open to the internet.",
    8291: "MikroTik Winbox is reachable. Make sure it is not open to the internet and uses a strong password.",
    80: "The admin page works over plain HTTP. Use the HTTPS address if the router offers one.",
    1900: "UPnP lets apps open doors in your router by themselves. Turn it off if you don't need it (games consoles sometimes do).",
}


def _path():
    import os
    core.private_dir(core.LOG_DIR)
    return os.path.join(core.LOG_DIR, "router_permission.json")


def gateway():
    try:
        from .network import default_gateway
        return default_gateway()
    except Exception:
        return None


def _ok_addr(addr):
    try:
        ip = ipaddress.ip_address(str(addr or "").strip())
    except ValueError:
        return None
    return str(ip) if ip.is_private and not ip.is_loopback and not ip.is_link_local else None


def permission():
    d = core._jload(_path(), {})
    return d if isinstance(d, dict) and d.get("address") else None


def allowed(addr):
    p = permission()
    return bool(p and _ok_addr(addr) and p["address"] == _ok_addr(addr))


def grant(addr, isp=False):
    a = _ok_addr(addr)
    if not a:
        return {"ok": False, "error": "Only a private router address can be used (for example 192.168.1.1)."}
    core._jdump(_path(), {"address": a, "granted": time.strftime("%Y-%m-%d %H:%M"), "isp": bool(isp)})
    add("router", "INFO", f"Permission given to use the router at {a}", "Read-only checks; withdraw any time on the Router page.")
    return {"ok": True}


def revoke():
    import os
    p = permission()
    try:
        os.remove(_path())
    except OSError:
        pass
    try:
        from . import unifi
        unifi.forget()                                     # the UniFi key goes too: no permission, no key
    except Exception:
        pass
    if p:
        add("router", "INFO", f"Permission withdrawn for the router at {p['address']}", "DeezAI will not contact it until asked again.")
    return {"ok": True}


def _latency(addr):
    times = []
    for port in (443, 80):
        for _ in range(3):
            t0 = time.perf_counter()
            try:
                with socket.create_connection((addr, port), timeout=1.5):
                    times.append((time.perf_counter() - t0) * 1000)
            except OSError:
                break
        if times:
            break
    return round(min(times), 1) if times else None


def _front_page(addr):
    """One GET of / over HTTPS then HTTP, no login, no redirects followed. Returns text clues and certificate names."""
    clues, cert = [], {}
    for scheme in ("https", "http"):
        try:
            if scheme == "https":
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE           # routers use self-made certificates; nothing secret is sent
                c = http.client.HTTPSConnection(addr, 443, timeout=4, context=ctx)
            else:
                c = http.client.HTTPConnection(addr, 80, timeout=4)
            c.request("GET", "/", headers={"User-Agent": "DeezAI/1.0 (router check)"})
            r = c.getresponse()
            body = r.read(120_000).decode("utf-8", "replace")
            if scheme == "https" and c.sock:
                try:
                    der = c.sock.getpeercert(binary_form=True)
                    from cryptography import x509
                    crt = x509.load_der_x509_certificate(der)
                    cert = {"subject": crt.subject.rfc4514_string()[:160], "issuer": crt.issuer.rfc4514_string()[:160],
                            "expires": crt.not_valid_after_utc.strftime("%Y-%m-%d") if hasattr(crt, "not_valid_after_utc") else ""}
                except Exception:
                    pass
            title = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
            clues += [r.getheader("Server") or "", r.getheader("WWW-Authenticate") or "", (title.group(1).strip() if title else "")[:120],
                      (r.getheader("Location") or "")[:120]]
            clues.append(" ".join(re.findall(r'(?:content|alt|class|id)="([^"]{0,60})"', body[:20000]))[:600])
            c.close()
            return scheme, r.status, [x for x in clues if x], cert
        except (OSError, http.client.HTTPException, ssl.SSLError):
            continue
    return None, None, [], cert


def check():
    gw = gateway()
    p = permission()
    if not p:
        return {"permission": None, "gateway": gw}
    a = p["address"]
    out = {"permission": p, "gateway": gw, "address": a, "checked": time.strftime("%H:%M:%S"),
           "gateway_changed": bool(gw and gw != a)}
    out["latency_ms"] = _latency(a)
    scheme, status, clues, cert = _front_page(a)
    text = " ".join(clues + list(cert.values())).lower()
    make = next(((n, h) for rx, n, h in MAKES if re.search(rx, text)), (None, ""))
    out.update(make=make[0], unifi=make[1] == "unifi", admin_url=f"{scheme}://{a}/" if scheme else None, page_status=status,
               page_title=next((c for c in clues if c and len(c) < 120 and not c.lower().startswith(("basic", "digest"))), ""), cert=cert)
    from .network import port_open
    doors = [{"port": pt, "name": nm, "open": port_open(a, pt, 0.8)} for pt, nm in ROUTER_ADMIN_PORTS.items() if pt not in (161, 1900)]
    out["doors"] = doors
    out["advice"] = [ADVICE[d["port"]] for d in doors if d["open"] and d["port"] in ADVICE]
    if out["latency_ms"] is None:
        out["advice"].insert(0, "The router did not answer on its web ports. It may block them, or the address may be wrong.")
    if any(d["open"] and d["port"] == 23 for d in doors):
        add("router", "HIGH", f"Router {a} has Telnet open", ADVICE[23])
    out["isp"] = isp() if p.get("isp") else {"skipped": True}
    return out


def isp():
    """Public address and who provides it (needs online lookups on)."""
    if not core.ONLINE:
        return {"error": "Switch on online lookups to see your internet provider."}
    from .online import _get, isp_lookup
    try:
        import json
        ip = json.loads(_get("https://api.ipify.org?format=json", limit=2000, timeout=6)).get("ip", "")
        ipaddress.ip_address(ip)
    except Exception as e:
        return {"error": f"Could not find your public address: {e}"[:160]}
    info = isp_lookup(ip)
    return {"public_ip": ip, "provider": info.get("owner") or info.get("network"), "network": info.get("network"),
            "country": info.get("country"), "abuse": info.get("abuse"), "error": info.get("error")}
