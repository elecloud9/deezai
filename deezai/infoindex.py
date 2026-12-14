# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The Index: everything DeezAI says, organised by SUBJECT (latitude) and TYPE of information (longitude).

Built only from DeezAI's own page list (sitemap.py) and its own lab reference data (the same tables appindex.py
searches). Never from findings, notes, the vault or anything on the computer. The Security lab's pages and links
are left out unless its passcode is unlocked, exactly as in the search.
"""
import importlib
import json
import re
import threading
from collections import Counter
from urllib.parse import urlparse

from . import appindex, chartguides, colourbook, connectors, diagramguides, indexkinds, powerguide, sitemap

# (type id, plain name, what it is). Diagrams and pictures join this list in a later change.
TYPES = [("places", "Where it is", "The page or section in DeezAI that covers it"),
         ("links", "Web links", "Free pages on the internet to read more, gathered from every page")]
LAB_PAGES = {"sec": ("/security", "/secmine", "/ctf"), "hw": ("/hardware", "/cloud"), "idx": ("/index",)}
LAB_NAMES = [("dash", "Dashboard"), ("sec", "Security lab"), ("hw", "Hardware lab"), ("idx", "Index")]     # the first ring of slices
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


_CAPS = None
# names the rule in _spellings cannot tell from ordinary words, or that the pages also write in lower case
SPELL = {"ar": "AR", "vr": "VR", "lan": "LAN", "vlan": "VLAN", "gcp": "GCP", "hat": "HAT", "f11": "F11",
         "ids": "IDS", "pi": "Pi", "pico": "Pico", "grok": "Grok", "hak5": "Hak5", "wifi": "Wi-Fi"}


def _spellings():
    """Short forms as DeezAI's own pages write them (CPU, USB, XR, IoT): the search words are kept in lower case.
    A form is used only when the pages write it that way more often than in lower case, so plain words stay plain."""
    global _CAPS
    if _CAPS is None:
        text = " ".join(f"{t} {w} {x}" for t, _u, w, x, _k in sitemap.SITE)
        text += " " + " ".join(f"{d['title']} {d['text']}" for d in appindex.index()["docs"])   # the pages' own words, as search reads them
        counts = Counter(re.findall(r"\b[A-Za-z][A-Za-z0-9]{1,5}\b", text))
        forms = {}
        for tok, n in counts.items():
            if tok != tok.lower():
                forms.setdefault(tok.lower(), []).append((n, tok))
        caps = {}
        for low, found in forms.items():
            n, best = max(found)                                   # the way the pages usually write it (Pi, not PI)
            if any(sum(c.isupper() for c in f) >= 2 for _, f in found) and n > counts.get(low, 0):
                caps[low] = best
        _CAPS = {**caps, **SPELL}
    return _CAPS


def build(lab=False):
    """The Index as plain data: subjects (rows of the sphere), types (columns) and, for each subject, its items and words."""
    shown = lambda page: lab or page not in LAB_PAGES["sec"]
    subjects, caps = {}, _spellings()
    for title, url, where, what, words in sitemap.SITE:
        page = url.split("#")[0]
        if not shown(page):
            continue
        name = appindex.NAMES.get(page, page)
        s = subjects.setdefault(page, {"id": _slug(name), "name": name, "page": page, "lab": lab_of(page), "places": [], "links": [], "words": []})
        s["places"].append({"title": title, "url": url, "where": where, "what": what})
        for w in dict.fromkeys(words.split()):          # each word once per subject
            if len(w) < 2 or not any(c.isalpha() for c in w):
                continue                                # a lone number or symbol is not a word to look up
            w = caps.get(w, w)
            s["words"].append({"word": w, "query": f"Where is {w}?", "url": url, "title": title})
    seen = set()
    for link in _reference_links():
        if link["page"] in subjects and shown(link["page"]) and link["url"] not in seen:
            seen.add(link["url"])
            subjects[link["page"]]["links"].append({k: link[k] for k in ("title", "url", "what")})
    rows = sorted(subjects.values(), key=lambda s: _key(s["name"]))                 # A to Z, whichever lab they are in
    for s in rows:
        s["words"] = sorted({w["word"]: w for w in s["words"]}.values(), key=lambda w: w["word"].lower())
    types = [{"id": t, "name": nm, "what": wh, "count": sum(len(s[t]) for s in rows)} for t, nm, wh in sorted(TYPES, key=lambda x: _key(x[1]))]
    return {"subjects": rows, "types": types, "tree": _tree(rows), "az": _az(rows, _kinds(shown)), "palette": colourbook.palette()}


def _kinds(shown):
    """The glossary, diagrams, code snippets and examples (#90), with each entry's subject name. Glossary meanings and diagram
    guides are general learning text, so they stay even while the Security lab is locked; the lab's own code and pages do not."""
    out = []
    for e in indexkinds.entries() + diagramguides.entries() + chartguides.entries() + powerguide.unit_entries() + connectors.entries():
        page = e["url"].split("#")[0]
        if shown(page) or e["kind"] in ("glossary", "chart", "unit", "connector") or "guide" in e:
            out.append(dict(e, **{"in": appindex.NAMES.get(page, page)}))
    return out


def _key(text):
    """Sort order for A to Z: ignore case, and ignore any leading symbols or a leading 'the'."""
    t = re.sub(r"^[^a-z0-9]+", "", text.lower())
    return (re.sub(r"^(the|a|an) ", "", t) or t, text.lower())


def letter_of(term):
    """The letter an entry is filed under; numbers and symbols go under #."""
    k = _key(term)[0]
    return k[0].upper() if k and k[0].isalpha() else "#"


def _az(rows, extra=()):
    """The alphabetical index: every subject, place in DeezAI, web link, glossary word, diagram, code snippet and example,
    each filed under its first letter."""
    out = list(extra)
    for s in rows:
        out.append({"term": s["name"], "kind": "subject", "url": s["page"], "in": appindex.NAMES.get(s["page"], s["name"])})
        out += [{"term": p["title"], "kind": "place", "url": p["url"], "in": s["name"]} for p in s["places"]]
        out += [{"term": l["title"], "kind": "link", "url": l["url"], "in": s["name"]} for l in s["links"]]
    out.sort(key=lambda e: (_key(e["term"]), e["kind"]))
    for e in out:
        e["letter"] = letter_of(e["term"])
    return out


def _tree(rows):
    """The slices: DeezAI > a lab > a subject (a page) > a type of information. Each ring of slices is a sphere you can go inside.
    Leaves point at their items by subject number and type, so nothing is sent twice."""
    labs = []
    for lab, name in sorted(LAB_NAMES, key=lambda x: _key(x[1])):
        subs = []
        for i, s in enumerate(rows):
            if s["lab"] != lab:
                continue
            kids = [{"id": f"{s['id']}:{t}", "name": nm, "subject": i, "type": t, "n": len(s[t])} for t, nm, _ in sorted(TYPES, key=lambda x: _key(x[1])) if s[t]]
            subs.append({"id": s["id"], "name": s["name"], "subject": i, "kids": kids, "n": sum(k["n"] for k in kids)})
        if subs:
            labs.append({"id": lab, "name": name, "kids": subs, "n": sum(x["n"] for x in subs)})
    return {"id": "all", "name": "DeezAI", "kids": labs, "n": sum(x["n"] for x in labs)}


def index(lab=False):
    with _lock:
        if lab not in _CACHE:
            _CACHE[lab] = build(lab)
        return _CACHE[lab]


_JSON = {}


def index_json(lab=False):
    """The Index as ready-made JSON text: built once per run, so the page gets it straight away (#102)."""
    if lab not in _JSON:
        text = json.dumps(index(lab))
        with _lock:
            _JSON.setdefault(lab, text)
    return _JSON[lab]


def warm():
    """Build everything the Index needs, in the background at start-up, so the first visit doesn't wait."""
    for lab in (False, True):
        index_json(lab)
