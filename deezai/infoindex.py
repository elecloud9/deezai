# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The Index: everything DeezAI says, organised by SUBJECT (latitude) and TYPE of information (longitude).

Built only from DeezAI's own page list (sitemap.py) and its own lab reference data (the same tables appindex.py
searches). Never from findings, notes, the vault or anything on the computer. The Security lab's pages and links
are left out unless its passcode is unlocked, exactly as in the search.
"""
import importlib
import re
import threading
from urllib.parse import urlparse

from . import appindex, colourbook, sitemap

# (type id, plain name, what it is). Diagrams and pictures join this list in a later change.
TYPES = [("places", "Where it is", "The page or section in DeezAI that covers it"),
         ("links", "Web links", "Free pages on the internet to read more, gathered from every page")]
LAB_PAGES = {"sec": ("/security", "/secmine", "/ctf"), "hw": ("/hardware", "/cloud")}
_lock = threading.Lock()
_CACHE = {}


def lab_of(page):
    """Which lab a page sits in: the same grouping as the lab bar."""
    for lab, pages in LAB_PAGES.items():
        if page in pages:
            return lab
    return "dash"


def _slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "x"


def _domain(url):
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def _links(x, page, out):
    """Every dictionary holding a web address, wherever it sits in the reference data."""
    if isinstance(x, dict):
        url = next((x[k] for k in ("url", "link", "href") if isinstance(x.get(k), str) and x[k].startswith(("http://", "https://"))), None)
        if url:
            title = next((str(x[k]) for k in ("name", "title", "label") if x.get(k)), "") or _domain(url)
            what = next((str(x[k]) for k in ("what", "why", "desc", "note") if isinstance(x.get(k), str) and x[k]), "")
            out.append({"title": title, "url": url, "what": what[:160], "page": page})
        for v in x.values():
            _links(v, page, out)
    elif isinstance(x, (list, tuple)):
        for v in x:
            _links(v, page, out)


def _reference_links():
    found = []
    for mod, fn, args, where, leave in appindex.DATA:
        try:
            data = getattr(importlib.import_module("deezai." + mod), fn)(*args)
        except Exception:
            continue                                   # a missing guide must not break the Index
        for key, value in (data.items() if isinstance(data, dict) else []):
            target = where.get(key) or where.get("*")
            if key in leave or not target:
                continue
            _links(value, target.split("#")[0], found)
    return found


def build(lab=False):
    """The Index as plain data: subjects (rows of the sphere), types (columns) and, for each subject, its items and words."""
    shown = lambda page: lab or page not in LAB_PAGES["sec"]
    subjects = {}
    for title, url, where, what, words in sitemap.SITE:
        page = url.split("#")[0]
        if not shown(page):
            continue
        name = appindex.NAMES.get(page, page)
        s = subjects.setdefault(page, {"id": _slug(name), "name": name, "page": page, "lab": lab_of(page), "places": [], "links": [], "words": []})
        s["places"].append({"title": title, "url": url, "where": where, "what": what})
        for w in dict.fromkeys(words.split()):          # each word once per subject
            s["words"].append({"word": w, "query": f"Where is {w}?", "url": url, "title": title})
    seen = set()
    for link in _reference_links():
        if link["page"] in subjects and shown(link["page"]) and link["url"] not in seen:
            seen.add(link["url"])
            subjects[link["page"]]["links"].append({k: link[k] for k in ("title", "url", "what")})
    order = {"dash": 0, "sec": 1, "hw": 2}
    rows = sorted(subjects.values(), key=lambda s: (order[s["lab"]], s["name"].lower()))
    n = len(rows)
    for i, s in enumerate(rows):                         # latitude: Dashboard subjects at the top, Hardware at the bottom
        s["lat"] = round(70 - 140 * i / max(1, n - 1), 1) if n > 1 else 0.0
        s["words"] = sorted({w["word"]: w for w in s["words"]}.values(), key=lambda w: w["word"])
    tn = len(TYPES)
    types = [{"id": t, "name": nm, "what": wh, "lon": round(-70 + 140 * i / max(1, tn - 1), 1) if tn > 1 else 0.0,
              "count": sum(len(s[t]) for s in rows)} for i, (t, nm, wh) in enumerate(TYPES)]
    return {"subjects": rows, "types": types, "palette": colourbook.palette()}


def index(lab=False):
    with _lock:
        if lab not in _CACHE:
            _CACHE[lab] = build(lab)
        return _CACHE[lab]
