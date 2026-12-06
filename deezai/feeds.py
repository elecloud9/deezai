# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Live feeds: AI and tech news (with your own Inoreader feeds), the AI model tracker, and CTF events.

Privacy:
  * Nothing is fetched unless online lookups are on (the same switch as every other online feature;
    airplane mode turns it off). DeezAI fetches the feeds itself, so the dashboard page never talks to
    any outside site, and no outside site learns which items you read.
  * No accounts, tokens or passwords: Inoreader is used through the public RSS export link you make
    for a folder or tag in Inoreader (Folder > Export > RSS). Remove the link and it is gone.
  * The cache (titles, links, dates) and your feed list live only in the DeezAI data folder.

Safety: feeds are untrusted. XML with a DOCTYPE or ENTITY is refused (no entity expansion attacks),
sizes are capped, only http(s) links are kept, and text is stripped of markup before the page sees it.
TryHackMe has no public feed of new rooms, so it is offered as links, plus any feed you add yourself.
"""
import datetime as dt
import email.utils
import hashlib
import html
import json
import os
import re
import threading
import time
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

from . import core

MAX_FEED = 2_000_000
MAX_ITEMS = 25
MIN_GAP = 600                     # do not ask the same feed more than once every 10 minutes
_LOCK = threading.Lock()
_RUN = {"busy": False}
TRYHACKME = [
    {"name": "TryHackMe: Hacktivities (new rooms and challenges)", "url": "https://tryhackme.com/hacktivities"},
    {"name": "TryHackMe: learning paths", "url": "https://tryhackme.com/paths"},
    {"name": "TryHackMe: Advent of Cyber and events", "url": "https://tryhackme.com/adventofcyber"},
    {"name": "CTFtime: full calendar", "url": "https://ctftime.org/event/list/upcoming"},
    {"name": "picoCTF (beginner-friendly, free)", "url": "https://picoctf.org"},
]


def _p(name):
    return os.path.join(core.LOG_DIR or ".", name)


# ------------------------------------------------------------------ settings
def settings():
    s = core._jload(_p("feeds_settings.json"), {}) or {}
    return {"off": [str(x) for x in s.get("off", [])][:100], "custom": [c for c in s.get("custom", []) if isinstance(c, dict)][:30],
            "notify": bool(s.get("notify", True))}


def _clean_feed(c):
    url = str(c.get("url", "")).strip()
    u = urlparse(url)
    if u.scheme != "https" or not u.hostname or u.username or u.password:
        raise ValueError("Feed addresses must start with https://")
    group = c.get("group") if c.get("group") in ("news", "ctf") else "news"
    host = u.hostname.lower()
    inoreader = host == "inoreader.com" or host.endswith(".inoreader.com")
    name = str(c.get("name", "")).strip()[:80] or (("Inoreader: " if inoreader else "") + host)
    return {"id": "u" + hashlib.sha256(url.encode()).hexdigest()[:10], "name": name, "url": url[:600], "group": group, "inoreader": inoreader}


def save_settings(b):
    s = settings()
    if "off" in b:
        s["off"] = [re.sub(r"[^a-z0-9_-]", "", str(x).lower())[:24] for x in b["off"]][:100]
    if "notify" in b:
        s["notify"] = bool(b["notify"])
    if b.get("add"):
        f = _clean_feed(b["add"])
        if len(s["custom"]) >= 30:
            raise ValueError("Up to 30 feeds of your own.")
        s["custom"] = [c for c in s["custom"] if c.get("url") != f["url"]] + [f]
    if b.get("remove"):
        s["custom"] = [c for c in s["custom"] if c.get("id") != b["remove"]]
    core.private_dir(core.LOG_DIR or ".")
    core._jdump(_p("feeds_settings.json"), s)
    return s


def sources():
    from . import rules_update
    r = rules_update.current()["feeds"]
    s = settings()
    out = [dict(f, group="news") for f in r["news"]] + [dict(f, group="ctf") for f in r["ctf"]]
    out += [dict(c, custom=True) for c in s["custom"]]
    for f in out:
        f["on"] = f["id"] not in s["off"]
    return out


# ------------------------------------------------------------------ parsing
_TAG = re.compile(r"<[^>]{0,2000}>")


def _text(s, n=280):
    s = html.unescape(_TAG.sub(" ", s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:n] + ("…" if len(s) > n else "")


def _link(u):
    u = (u or "").strip()
    return u if urlparse(u).scheme in ("http", "https") and len(u) < 1000 else ""


def _date(s):
    if not s:
        return ""
    try:
        d = email.utils.parsedate_to_datetime(s)
    except (TypeError, ValueError, IndexError):
        try:
            d = dt.datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
        except ValueError:
            return ""
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _local(tag):
    return tag.rsplit("}", 1)[-1].lower()


def parse_feed(raw, source=""):
    """RSS 2.0, RSS 1.0 (RDF) or Atom -> list of items. Refuses DTDs and entities."""
    if len(raw) > MAX_FEED:
        raise ValueError("feed too large")
    head = raw[:4096].lower()
    if b"<!doctype" in head or b"<!entity" in raw.lower():
        raise ValueError("feed uses a DOCTYPE/ENTITY; refused for safety")
    root = ET.fromstring(raw)
    items = []
    for el in root.iter():
        name = _local(el.tag)
        if name not in ("item", "entry"):
            continue
        f = {}
        for ch in el:
            n = _local(ch.tag)
            if n == "title":
                f["title"] = "".join(ch.itertext())
            elif n == "link":
                href = ch.get("href")
                if href and ch.get("rel", "alternate") == "alternate":
                    f.setdefault("link", href)
                elif not href and (ch.text or "").strip():
                    f.setdefault("link", ch.text)
            elif n in ("pubdate", "published", "updated", "date") and "date" not in f:
                f["date"] = ch.text
            elif n in ("description", "summary") and "summary" not in f:
                f["summary"] = "".join(ch.itertext())
            elif n == "guid" and "link" not in f and (ch.get("isPermaLink", "true") != "false"):
                f["guid"] = ch.text
        title = _text(f.get("title"), 200)
        link = _link(f.get("link") or f.get("guid"))
        if title and link:
            items.append({"title": title, "link": link, "date": _date(f.get("date")), "summary": _text(f.get("summary")), "source": source})
        if len(items) >= MAX_ITEMS:
            break
    return items


def parse_ctftime(raw):
    data = json.loads(raw)
    out = []
    for e in data[:MAX_ITEMS] if isinstance(data, list) else []:
        if not isinstance(e, dict):
            continue
        link = _link(e.get("ctftime_url") or e.get("url"))
        if not link or not e.get("title"):
            continue
        dur = e.get("duration") or {}
        out.append({"title": _text(str(e["title"]), 120), "link": link, "date": _date(e.get("start")), "end": _date(e.get("finish")),
                    "format": _text(str(e.get("format", "")), 40), "onsite": bool(e.get("onsite")),
                    "weight": e.get("weight") if isinstance(e.get("weight"), (int, float)) else None,
                    "summary": f"{_text(str(e.get('format', '')), 40)} · {'on-site' if e.get('onsite') else 'online'}"
                               f" · {int(dur.get('days') or 0)}d {int(dur.get('hours') or 0)}h", "source": "CTFtime",
                    "official": _link(e.get("url"))})
    return out


# ------------------------------------------------------------------ fetching
def _cache():
    return core._jload(_p("feeds_cache.json"), {}) or {}


def refresh(only=None, force=False):
    """Fetch every switched-on feed (online lookups must be on). Returns the new data."""
    from . import netfetch
    if not core.ONLINE:
        return {**data(), "error": "Online lookups are off. Turn them on in the dashboard to fetch feeds."}
    with _LOCK:
        if _RUN["busy"]:
            return {**data(), "busy": True}
        _RUN["busy"] = True
    try:
        cache = _cache()
        seen_before = {i["link"] for f in cache.values() if isinstance(f, dict) and f.get("group") == "ctf" for i in f.get("items", [])}
        for f in sources():
            if not f["on"] or (only and f["id"] != only):
                continue
            prev = cache.get(f["id"], {})
            if not force and time.time() - float(prev.get("t", 0)) < MIN_GAP:
                continue
            entry = {"t": time.time(), "group": f["group"], "name": f["name"], "items": prev.get("items", []), "error": None}
            try:
                if f.get("kind") == "ctftime":
                    now = int(time.time())
                    raw = netfetch.fetch(f"{f['url']}?limit={MAX_ITEMS}&start={now}&finish={now + 21 * 86400}", MAX_FEED, accept="application/json")
                    entry["items"] = parse_ctftime(raw)
                else:
                    raw = netfetch.fetch(f["url"], MAX_FEED, accept="application/rss+xml, application/atom+xml, application/xml;q=0.9, text/xml;q=0.8")
                    entry["items"] = parse_feed(raw, f["name"])
                entry["ok"] = time.strftime("%Y-%m-%d %H:%M")
            except Exception as e:                  # keep the last good items, show why
                entry["error"] = str(e)[:160] or e.__class__.__name__
            cache[f["id"]] = entry
        new = [i for f in cache.values() if isinstance(f, dict) and f.get("group") == "ctf" for i in f.get("items", [])
               if seen_before and i["link"] not in seen_before]
        core.private_dir(core.LOG_DIR or ".")
        core._jdump(_p("feeds_cache.json"), cache)
        return {**data(), "new_ctf": new[:10]}
    finally:
        _RUN["busy"] = False


def data():
    from . import rules_update
    cache = _cache()
    groups = {"news": [], "ctf": []}
    for f in sources():
        c = cache.get(f["id"], {})
        groups[f["group"]].append({"id": f["id"], "name": f["name"], "site": f.get("site", ""), "on": f["on"], "custom": bool(f.get("custom")),
                                   "inoreader": bool(f.get("inoreader")), "items": c.get("items", []) if f["on"] else [],
                                   "ok": c.get("ok"), "error": c.get("error")})
    r = rules_update.current()
    return {"online": bool(core.ONLINE), "busy": _RUN["busy"], "groups": groups, "tryhackme": TRYHACKME,
            "models": r["models"], "rules": rules_update.status(), "settings": settings()}
