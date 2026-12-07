# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Live server watch and cloud status (read-only).

Server watch: servers YOU add (your VPS, Proxmox box, n8n, a website). DeezAI checks that each one answers,
how fast, and when its HTTPS certificate runs out. It connects like a browser would; it never logs in,
scans ports or sends data. Checks run every few minutes while the dashboard is running.

Cloud status: the public status feeds of AWS, Azure and other services AI tools depend on. Needs online
lookups switched on. These are the providers' public pages, not your own cloud account.
"""
import datetime as dt
import email.utils
import secrets
import socket
import ssl
import threading
import time
import xml.etree.ElementTree as ET
from collections import deque
from urllib.parse import urlparse

from . import core
from .core import add

MAX_SERVERS = 30
INTERVAL = 180               # seconds between server checks
CLOUD_TTL = 300              # seconds a cloud status answer is reused
HIST = {}                    # id -> deque of (time, ok, ms)
LAST = {}                    # id -> last result
_lock = threading.Lock()
_cloud = {"t": 0, "data": None}

FEEDS = [
    {"id": "aws", "name": "Amazon Web Services (AWS)", "url": "https://status.aws.amazon.com/rss/all.rss", "page": "https://health.aws.amazon.com/health/status"},
    {"id": "azure", "name": "Microsoft Azure", "url": "https://azure.status.microsoft/en-us/status/feed/", "page": "https://azure.status.microsoft/en-us/status"},
    {"id": "gcp", "name": "Google Cloud", "url": "https://status.cloud.google.com/en/feed.atom", "page": "https://status.cloud.google.com"},
    {"id": "cloudflare", "name": "Cloudflare", "url": "https://www.cloudflarestatus.com/history.atom", "page": "https://www.cloudflarestatus.com"},
    {"id": "github", "name": "GitHub", "url": "https://www.githubstatus.com/history.rss", "page": "https://www.githubstatus.com"},
    {"id": "openai", "name": "OpenAI (ChatGPT)", "url": "https://status.openai.com/feed.rss", "page": "https://status.openai.com"},
    {"id": "claude", "name": "Anthropic (Claude)", "url": "https://status.claude.com/history.rss", "page": "https://status.claude.com"},
]


# ---------- your servers ----------
def _path():
    core.private_dir(core.LOG_DIR)
    import os
    return os.path.join(core.LOG_DIR, "servers.json")


def load():
    d = core._jload(_path(), {"servers": []})
    return d if isinstance(d, dict) and isinstance(d.get("servers"), list) else {"servers": []}


def _parse_target(t):
    t = str(t or "").strip()
    if not t or len(t) > 300 or any(c in t for c in " \t\r\n"):
        return None
    if "://" not in t:
        t = ("https://" if ":" not in t or t.rsplit(":", 1)[-1] in ("443",) else "tcp://") + t
    u = urlparse(t)
    if u.scheme not in ("https", "http", "tcp") or not u.hostname or u.username or u.password:
        return None
    try:
        port = u.port or {"https": 443, "http": 80}.get(u.scheme)
    except ValueError:
        return None
    if not port:
        return None
    return {"scheme": u.scheme, "host": u.hostname, "port": port, "path": (u.path or "/") + (("?" + u.query) if u.query else ""), "url": t}


def add_server(name, target):
    p = _parse_target(target)
    if not p:
        return {"ok": False, "error": "Use a web address (https://example.com) or host:port (203.0.113.5:22)."}
    d = load()
    if len(d["servers"]) >= MAX_SERVERS:
        return {"ok": False, "error": f"Up to {MAX_SERVERS} servers."}
    s = {"id": secrets.token_hex(6), "name": (str(name or "").strip() or p["host"])[:60], "target": p["url"], "added": int(time.time())}
    d["servers"].append(s)
    core._jdump(_path(), d)
    threading.Thread(target=check_one, args=(s,), daemon=True).start()
    return {"ok": True, "server": s}


def remove_server(sid):
    d = load()
    d["servers"] = [s for s in d["servers"] if s["id"] != sid]
    core._jdump(_path(), d)
    HIST.pop(sid, None)
    LAST.pop(sid, None)
    return {"ok": True}


def check_one(s):
    p = _parse_target(s["target"])
    res = {"t": int(time.time()), "ok": False, "ms": None, "detail": "", "cert_days": None, "tls": None, "code": None}
    if not p:
        res["detail"] = "Address no longer valid"
    else:
        t0 = time.perf_counter()
        try:
            with socket.create_connection((p["host"], p["port"]), timeout=6) as sock:
                if p["scheme"] == "https":
                    ctx = ssl.create_default_context()
                    with ctx.wrap_socket(sock, server_hostname=p["host"]) as tls:
                        cert = tls.getpeercert()
                        res["tls"] = tls.version()
                        exp = cert.get("notAfter")
                        if exp:
                            res["cert_days"] = int((ssl.cert_time_to_seconds(exp) - time.time()) // 86400)
                        tls.settimeout(6)
                        tls.sendall(f"HEAD {p['path']} HTTP/1.1\r\nHost: {p['host']}\r\nUser-Agent: DeezAI-server-watch/1.0\r\nConnection: close\r\n\r\n".encode())
                        line = tls.recv(200).split(b"\r\n", 1)[0].decode("latin-1", "replace")
                elif p["scheme"] == "http":
                    sock.settimeout(6)
                    sock.sendall(f"HEAD {p['path']} HTTP/1.1\r\nHost: {p['host']}\r\nUser-Agent: DeezAI-server-watch/1.0\r\nConnection: close\r\n\r\n".encode())
                    line = sock.recv(200).split(b"\r\n", 1)[0].decode("latin-1", "replace")
                else:
                    line = ""
            res["ms"] = round((time.perf_counter() - t0) * 1000)
            if line.startswith("HTTP/"):
                try:
                    res["code"] = int(line.split()[1])
                except (IndexError, ValueError):
                    pass
            res["ok"] = res["code"] is None or res["code"] < 500
            res["detail"] = (f"HTTP {res['code']}" if res["code"] else "Port answers") + (f" · {res['tls']}" if res["tls"] else "")
        except ssl.SSLCertVerificationError as e:
            res["detail"] = "Certificate problem: " + (e.verify_message or "not trusted")
        except (OSError, ssl.SSLError) as e:
            res["detail"] = {socket.timeout: "No answer (timed out)", ConnectionRefusedError: "Refused (nothing listening)",
                             socket.gaierror: "Name not found"}.get(type(e), (getattr(e, "strerror", None) or str(e) or "Unreachable")[:120])
    with _lock:
        prev = LAST.get(s["id"])
        LAST[s["id"]] = res
        HIST.setdefault(s["id"], deque(maxlen=480)).append((res["t"], res["ok"], res["ms"]))
    if prev is not None and prev["ok"] and not res["ok"]:
        add("servers", "MEDIUM", f"Server down: {s['name']}", f"{s['target']}: {res['detail']}")
    elif prev is not None and not prev["ok"] and res["ok"]:
        add("servers", "INFO", f"Server back up: {s['name']}", f"{s['target']}: {res['detail']}")
    if res["cert_days"] is not None and res["cert_days"] < 14 and (prev is None or prev.get("cert_days") is None or prev["cert_days"] >= 14):
        add("servers", "LOW", f"Certificate runs out soon: {s['name']}", f"{res['cert_days']} days left on {s['target']}")
    return res


_last_all = {"t": 0}


def check_all(manual=False):
    if manual and time.time() - _last_all["t"] < 20:      # a pressed button cannot keep the computer busy
        return
    _last_all["t"] = time.time()
    for s in load()["servers"]:
        check_one(s)


def report():
    out = []
    for s in load()["servers"]:
        h = list(HIST.get(s["id"], []))
        ok = [x for x in h if x[1]]
        ms = [x[2] for x in ok if x[2] is not None]
        out.append(s | {"last": LAST.get(s["id"]), "uptime": round(len(ok) / len(h) * 100, 1) if h else None,
                        "avg_ms": round(sum(ms) / len(ms)) if ms else None, "checks": len(h),
                        "history": [[t, int(o), m] for t, o, m in h[-60:]]})
    return {"servers": out, "interval": INTERVAL, "max": MAX_SERVERS}


def loop(stop=None):
    while not (stop and stop.is_set()):
        try:
            check_all()
        except Exception:  # never let the watcher take the dashboard down
            pass
        time.sleep(INTERVAL)


# ---------- cloud status ----------
def _when(s):
    if not s:
        return None
    try:
        return email.utils.parsedate_to_datetime(s).astimezone(dt.timezone.utc)
    except (TypeError, ValueError):
        try:
            return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
        except ValueError:
            return None


def _items(xml_text):
    if "<!DOCTYPE" in xml_text[:2000].upper() or "<!ENTITY" in xml_text.upper():
        raise ValueError("feed declares its own XML entities; refused")      # blocks entity-expansion ('XML bomb') tricks
    root = ET.fromstring(xml_text)  # nosec B314 - DOCTYPE/ENTITY refused above, size limited by the fetch
    out = []
    for it in root.iter():
        tag = it.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        g = lambda n: next((c for c in it if c.tag.split("}")[-1] == n), None)  # noqa: E731
        title = (g("title").text if g("title") is not None else "") or ""
        link = g("link")
        href = (link.get("href") or link.text) if link is not None else ""
        when = _when((g("pubDate") if g("pubDate") is not None else g("updated") if g("updated") is not None else g("published")).text
                     if any(g(n) is not None for n in ("pubDate", "updated", "published")) else None)
        out.append({"title": title.strip()[:200], "link": (href or "").strip()[:300], "when": when})
    return out


RESOLVED = ("resolved", "operating normally", "completed", "postmortem", "post-incident", "informational")


def cloud(force=False):
    if not core.ONLINE:
        return {"online": False, "providers": [], "note": "Switch on online lookups in the dashboard to see cloud status."}
    if not force and _cloud["data"] and time.time() - _cloud["t"] < CLOUD_TTL:
        return _cloud["data"]
    from .online import _get
    now = dt.datetime.now(dt.timezone.utc)
    provs = []
    for f in FEEDS:
        p = {"id": f["id"], "name": f["name"], "page": f["page"]}
        try:
            raw = _get(f["url"], limit=600_000, timeout=8)
            text = raw if isinstance(raw, str) else raw.decode("utf-8", "replace")
            items = _items(text)
            recent = [i for i in items if i["when"] and (now - i["when"]).total_seconds() < 86400]
            open_ = [i for i in recent if not any(w in i["title"].lower() for w in RESOLVED)]
            if f["id"] == "azure" and items and not any(i["when"] for i in items):
                open_ = items                      # Azure's feed lists only current incidents
            p["state"] = "issue" if open_ else ("recent" if recent else "ok")
            p["summary"] = (f"{len(open_)} open issue(s) in the last 24 hours" if open_ else
                            f"{len(recent)} update(s) in the last 24 hours, all resolved" if recent else "No reported problems in the last 24 hours")
            p["items"] = [{"title": i["title"], "link": i["link"] if i["link"].startswith("https://") else f["page"],
                           "when": i["when"].strftime("%d %b %H:%M UTC") if i["when"] else ""} for i in (open_ or recent or items)[:5]]
        except Exception as e:  # one provider failing must not hide the others
            p.update(state="unknown", summary="Could not read the status feed: " + str(e)[:120], items=[])
        provs.append(p)
    data = {"online": True, "checked": now.strftime("%d %b %H:%M UTC"), "providers": provs,
            "note": "Public status pages: they show wide outages, not problems in your own account."}
    _cloud.update(t=time.time(), data=data)
    return data
