# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""UniFi router window: live, read-only view of a UniFi console (UDM, UCG, Cloud Key, UniFi OS) on your network.

Uses UniFi's official Network Integration API (Settings > Control Plane > Integrations > API key), sent as
the X-API-KEY header to https://<console>/proxy/network/integration/v1/... DeezAI only ever sends GET requests.

Safety:
- The console must be on a private address (e.g. 192.168.1.1).
- UniFi consoles use a self-made certificate, so DeezAI pins it: you confirm its SHA-256 fingerprint once,
  and the key is never sent unless the console shows exactly that certificate again.
- The key is kept in a private file (0600), encrypted with AES-256-GCM when data encryption is on, and is never
  shown back in the dashboard or written to logs.
- Make the key from a view-only admin if you can: an API key has the permissions of the account that made it.
"""
import hashlib
import http.client
import ipaddress
import json
import os
import socket
import ssl
import time

from . import core
from .core import add

BASE = "/proxy/network/integration/v1"
TIMEOUT = 8
_cache = {"t": 0, "data": None}
_seen = {"clients": None}


def _path():
    core.private_dir(core.LOG_DIR)
    return os.path.join(core.LOG_DIR, "unifi.json")


def load():
    d = core._jload(_path(), {})
    return d if isinstance(d, dict) else {}


def _private_host(host):
    host = (host or "").strip().lower()
    if not host or len(host) > 120 or any(c in host for c in "/?#@ \\"):
        return None
    name, _, port = host.rpartition(":") if host.count(":") == 1 else (host, "", "")
    if port and not port.isdigit():
        return None
    try:
        ip = ipaddress.ip_address(name)
        return host if (ip.is_private and not ip.is_loopback) else None
    except ValueError:
        return host if name.endswith((".lan", ".local", ".home", ".internal", ".home.arpa")) else None


def _permitted(h):
    from .router import allowed
    return allowed(h.rsplit(":", 1)[0] if h.count(":") == 1 else h)


def fingerprint(host):
    """Connect once, without sending anything secret, and return the certificate's SHA-256 fingerprint."""
    h = _private_host(host)
    if not h:
        return {"ok": False, "error": "Use the router's private address, for example 192.168.1.1."}
    if not _permitted(h):
        return {"ok": False, "error": f"First allow DeezAI to use the router address {h.split(':')[0]} (at the top of this page)."}
    name, port = (h.rsplit(":", 1) + ["443"])[:2] if ":" in h else (h, "443")
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE                     # self-made certificate: we pin it instead
    try:
        with socket.create_connection((name, int(port)), timeout=TIMEOUT) as s, ctx.wrap_socket(s, server_hostname=name) as t:
            der = t.getpeercert(binary_form=True)
    except OSError as e:
        return {"ok": False, "error": f"Could not reach {h}: {getattr(e, 'strerror', None) or e}"}
    fp = hashlib.sha256(der).hexdigest().upper()
    return {"ok": True, "host": h, "fingerprint": ":".join(fp[i:i + 2] for i in range(0, len(fp), 2))}


def save(host, key, fp):
    h = _private_host(host)
    key = str(key or "").strip()
    if not h:
        return {"ok": False, "error": "Use the router's private address, for example 192.168.1.1."}
    if not _permitted(h):
        return {"ok": False, "error": "Allow DeezAI to use this router address first."}
    if not (20 <= len(key) <= 200) or any(c.isspace() for c in key):
        return {"ok": False, "error": "That doesn't look like a UniFi API key."}
    got = fingerprint(h)
    if not got.get("ok") or got["fingerprint"] != fp:
        return {"ok": False, "error": "The router's certificate changed while setting up. Check again."}
    core._jdump(_path(), {"host": h, "key": key, "fingerprint": fp, "added": int(time.time())})
    _cache.update(t=0, data=None)
    return {"ok": True}


def forget():
    try:
        os.remove(_path())
    except OSError:
        pass
    _cache.update(t=0, data=None)
    return {"ok": True}


def _get(cfg, path):
    name, port = (cfg["host"].rsplit(":", 1) + ["443"])[:2] if ":" in cfg["host"] else (cfg["host"], "443")
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    conn = http.client.HTTPSConnection(name, int(port), timeout=TIMEOUT, context=ctx)
    try:
        conn.connect()
        der = conn.sock.getpeercert(binary_form=True)
        fp = hashlib.sha256(der).hexdigest().upper()
        if ":".join(fp[i:i + 2] for i in range(0, len(fp), 2)) != cfg["fingerprint"]:
            raise PermissionError("certificate changed")      # never send the key to a different machine
        conn.request("GET", BASE + path, headers={"X-API-KEY": cfg["key"], "Accept": "application/json", "User-Agent": "DeezAI/1.0"})
        r = conn.getresponse()
        body = r.read(3_000_000)
        if r.status == 401 or r.status == 403:
            raise PermissionError("key refused")
        if r.status >= 400:
            raise OSError(f"HTTP {r.status}")
        return json.loads(body or b"{}")
    finally:
        conn.close()


def _list(cfg, path):
    out, offset = [], 0
    while offset < 1000:
        d = _get(cfg, f"{path}{'&' if '?' in path else '?'}offset={offset}&limit=200")
        items = d.get("data", d if isinstance(d, list) else [])
        out += items
        if len(items) < 200 or len(out) >= d.get("totalCount", len(out)):
            break
        offset += 200
    return out


def status(force=False):
    cfg = load()
    if not cfg.get("key"):
        return {"configured": False, "gateway": _gateway_guess()}
    if not _permitted(cfg["host"]):
        return {"configured": True, "ok": False, "host": cfg["host"], "fingerprint": cfg.get("fingerprint", ""),
                "error": "Permission to use this router address has been withdrawn, so DeezAI is not contacting it."}
    if not force and _cache["data"] and time.time() - _cache["t"] < 15:
        return _cache["data"]
    res = {"configured": True, "host": cfg["host"], "fingerprint": cfg["fingerprint"], "checked": time.strftime("%H:%M:%S")}
    try:
        info = _get(cfg, "/info")
        sites = _list(cfg, "/sites")
        site = sites[0] if sites else None
        res["app"] = info.get("applicationVersion") or info.get("version")
        res["site"] = (site or {}).get("name") or "Default"
        devs = _list(cfg, f"/sites/{site['id']}/devices") if site else []
        clients = _list(cfg, f"/sites/{site['id']}/clients") if site else []
        res["devices"] = [{"name": d.get("name") or d.get("model") or "UniFi device", "model": d.get("model", ""), "ip": d.get("ipAddress", ""),
                           "mac": _short(d.get("macAddress", "")), "state": d.get("state", ""), "kind": ", ".join(d.get("features") or [])[:60],
                           "firmware": d.get("firmwareVersion", ""), "update": bool(d.get("firmwareUpdatable"))} for d in devs[:100]]
        stats = []
        for d in devs[:10]:
            try:
                s = _get(cfg, f"/sites/{site['id']}/devices/{d['id']}/statistics/latest")
                up = (s.get("uplink") or {})
                stats.append({"name": d.get("name") or d.get("model"), "uptime_h": round((s.get("uptimeSec") or 0) / 3600, 1),
                              "cpu": s.get("cpuUtilizationPct"), "mem": s.get("memoryUtilizationPct"),
                              "tx_mbps": round((up.get("txRateBps") or 0) / 1e6, 2), "rx_mbps": round((up.get("rxRateBps") or 0) / 1e6, 2)})
            except (OSError, ValueError, KeyError, PermissionError):
                continue
        res["stats"] = stats
        res["clients"] = [{"name": c.get("name") or c.get("hostname") or "Unnamed", "ip": c.get("ipAddress", ""), "mac": _short(c.get("macAddress", "")),
                           "type": (c.get("type") or "").title(), "since": (c.get("connectedAt") or "")[:16].replace("T", " ")} for c in clients[:300]]
        res["counts"] = {"devices": len(devs), "clients": len(clients),
                         "wired": sum(1 for c in clients if (c.get("type") or "").upper() == "WIRED"),
                         "wireless": sum(1 for c in clients if (c.get("type") or "").upper() == "WIRELESS"),
                         "offline_devices": sum(1 for d in devs if (d.get("state") or "").upper() not in ("ONLINE", "CONNECTED", ""))}
        macs = {c.get("macAddress") for c in clients if c.get("macAddress")}
        if _seen["clients"] is not None:
            for c in clients:
                if c.get("macAddress") and c["macAddress"] not in _seen["clients"]:
                    add("lan", "MEDIUM", f"New device joined your UniFi network: {c.get('name') or c.get('ipAddress') or 'unnamed'}",
                        f"{(c.get('type') or '').title()} · {c.get('ipAddress', '')} · {_short(c.get('macAddress', ''))}")
        _seen["clients"] = macs
        res["ok"] = True
    except PermissionError as e:
        res.update(ok=False, error="The router's certificate has changed, so DeezAI did not send the key. If you updated or replaced the router, set it up again."
                   if "certificate" in str(e) else "The router refused the API key. Make a new key in UniFi (Settings > Control Plane > Integrations).")
        if "certificate" in str(e):
            add("router", "HIGH", "UniFi router certificate changed", f"{cfg['host']}: the key was not sent. Check for a router swap or someone pretending to be your router.")
    except (OSError, ValueError) as e:
        res.update(ok=False, error=f"Could not read the router: {e}"[:200])
    _cache.update(t=time.time(), data=res)
    return res


def _short(mac):
    if core.FULL_MAC or not mac or mac.count(":") != 5:
        return mac
    p = mac.split(":")
    return f"{p[0]}:{p[1]}:••:••:••:{p[5]}"


def _gateway_guess():
    try:
        from .network import default_gateway
        return default_gateway() or "192.168.1.1"
    except Exception:
        return "192.168.1.1"
