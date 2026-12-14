# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Everything DeezAI says, searchable: the text of every page and every lab guide.

Used by the helper (so it can answer questions about the app from the app's own words) and by the search (Ctrl+K).
Built from DeezAI's own files and reference data only: never from findings, notes, the vault or anything on the computer.
"""
import json
import math
import os
import re
import threading
from html.parser import HTMLParser

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
PAGES = {"dashboard": "/", "security": "/security", "secmine": "/secmine", "ctf": "/ctf", "hardware": "/hardware",
         "crypto": "/crypto", "code": "/code", "tutorials": "/tutorials", "lab": "/lab", "stats": "/stats", "router": "/router", "notes": "/notes", "reading": "/reading",
         "hosting": "/hosting", "trust": "/trust", "outputs": "/outputs", "cloud": "/cloud"}
NAMES = {"/": "Dashboard", "/security": "Security lab", "/secmine": "Security analytics", "/ctf": "CTF corner",
         "/hardware": "Hardware lab", "/crypto": "Cryptography", "/code": "Code editors", "/tutorials": "Code tutorials", "/lab": "Data lab",
         "/stats": "Computer statistics", "/router": "Router & VPN", "/notes": "Notepad", "/reading": "Reading list", "/hosting": "Host & accounts",
         "/trust": "Is DeezAI safe?", "/outputs": "Outputs", "/cloud": "VMs, containers & cloud", "/index": "Index"}
# reference data behind the lab pages: (module, function, args, {data key: page address}, keys to leave out)
DATA = [
    ("hwlab", "report", (), {"hak5": "/hardware#hak5", "calc": "/hardware#calc", "examples": "/hardware#calc", "silicon": "/hardware#silicon",
                             "ecosystems": "/hardware#silicon", "cpu_vs_gpu": "/hardware#silicon", "rules": "/hardware#silicon",
                             "xr": "/hardware#xr", "xr_other": "/hardware#xr", "xr_load": "/hardware#xr", "xr_threats": "/hardware#xr",
                             "boards": "/hardware#boards", "power": "/hardware#power", "connectors": "/hardware#connectors", "racks": "/hardware#racks", "rf_iot": "/hardware#iot", "ics": "/hardware#ics", "ics_links": "/hardware#ics",
                             "iot_hack": "/hardware#iothack", "nodered": "/hardware#nodered", "proxmox": "/cloud#proxmox", "firewall": "/hardware#fw",
                             "slm": "/hardware#slm"}, ()),
    ("ctf", "guide", (), {"soc": "/ctf#soc", "hak5": "/ctf#hak5", "kali": "/ctf#kali",
                          "social": "/ctf#people", "human": "/ctf#people", "learn": "/ctf#start", "formats": "/ctf#start", "cats": "/ctf#start",
                          "report": "/ctf#start"}, ("statuses", "link_kinds")),
    ("socguide", "report", (), {"*": "/ctf#soc"}, ()),
    ("vmcloud", "report", (), {"hypervisors": "/cloud#hypervisors", "isos": "/cloud#isos", "verify": "/cloud#verify", "vm_safety": "/cloud#hypervisors",
                                "containers": "/cloud#c-tasks", "cloud": "/cloud#k-tasks"}, ("proxmox", "updated")),
    ("cryptocheck", "report", (), {"keysizes": "/crypto#keys", "suites": "/crypto#keys", "std_links": "/crypto#keys", "*": "/crypto"}, ("system", "deezai")),
    ("cyberai", "catalogue", (), {"*": "/security#cyberai"}, ()),
    ("orgmodels", "catalogue", (), {"*": "/tutorials#orgs"}, ()),
    ("editors", "report", (), {"*": "/code"}, ("installed", "found")),
    ("brains", "key_guides", (), {"*": "/#brain"}, ()),
]
LAB = ("/security", "/secmine", "/ctf")          # behind the Security lab passcode: only searched when it is unlocked
KEEP = {"section", "article", "details", "dialog", "aside"}
SKIP = {"script", "style", "svg", "template", "noscript"}
STOP = set("a an the is are was were be to of in on for and or it this that with as at by from you your i my me we our "
           "do does can how what where which who why when there their they them its not no yes if then so".split())
_lock = threading.Lock()
_INDEX = None


class _Parse(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.skip, self.out = [], 0, {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in SKIP:
            self.skip += 1
        keep = a.get("id") and (tag in KEEP or a.get("role") == "tabpanel" or "card" in (a.get("class") or "").split())
        self.stack.append((tag, a.get("id") if keep else None, tag in ("h1", "h2", "h3")))

    def handle_endtag(self, tag):
        if tag in SKIP and self.skip:
            self.skip -= 1
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self.skip or not data.strip():
            return
        sec = next((s[1] for s in reversed(self.stack) if s[1]), None)
        if not sec:
            return
        d = self.out.setdefault(sec, {"title": "", "text": []})
        if not d["title"] and any(s[2] for s in self.stack):
            d["title"] = " ".join(data.split())
        d["text"].append(" ".join(data.split()))


def _words(t):
    return [w for w in re.findall(r"[a-z0-9][a-z0-9\-\.]*[a-z0-9]|[a-z0-9]", str(t).lower()) if w not in STOP]


def _strings(x, out):
    if isinstance(x, str):
        if not x.startswith(("http://", "https://")) and len(x) > 1:
            out.append(x)
    elif isinstance(x, dict):
        for v in x.values():
            _strings(v, out)
    elif isinstance(x, (list, tuple)):
        for v in x:
            _strings(v, out)


def _chunks(page, title, text, size=700):
    text = " ".join(text.split())
    for i in range(0, max(len(text), 1), size):
        part = text[max(0, i - 80):i + size]                 # small overlap so sentences are not cut off
        if len(part) > 40:
            yield {"url": page, "title": title, "text": part}


def build():
    from . import sitemap
    titles = {u: t for t, u, *_ in sitemap.SITE}
    docs = []
    for name, url in PAGES.items():
        try:
            html = open(os.path.join(WEB, name + ".html"), encoding="utf-8").read()
        except OSError:
            continue
        p = _Parse()
        try:
            p.feed(html)
        except Exception:
            continue
        for sid, d in p.out.items():
            anchor = sid[2:] if sid.startswith("p-") else sid
            u = f"/#{anchor}" if url == "/" else f"{url}#{anchor}"
            t = titles.get(u) or f"{NAMES.get(url, url)} › {d['title'] or anchor}"
            docs.extend(_chunks(u, t, " | ".join(d["text"])))
    import importlib
    for mod, fn, args, where, leave in DATA:
        try:
            r = getattr(importlib.import_module("deezai." + mod), fn)(*args)
        except Exception:
            continue
        for k, v in (r.items() if isinstance(r, dict) else []):
            if k in leave or k in ("updated", "checked"):
                continue
            u = where.get(k) or where.get("*")
            if not u:
                continue
            out = []
            _strings(v, out)
            t = titles.get(u) or f"{NAMES.get(u.split('#')[0], u)} › {k.replace('_', ' ')}"
            docs.extend(_chunks(u, t, " · ".join(out)))
    df = {}
    for d in docs:
        d["w"] = _words(d["title"] + " " + d["text"])
        for w in set(d["w"]):
            df[w] = df.get(w, 0) + 1
    return {"docs": docs, "df": df, "n": len(docs), "avg": sum(len(d["w"]) for d in docs) / max(1, len(docs))}


def index():
    global _INDEX
    with _lock:
        if _INDEX is None:
            _INDEX = build()
        return _INDEX


def _near(a, b):
    """True if b is one typo away from a (one letter wrong, missing, extra or swapped)."""
    if a == b or abs(len(a) - len(b)) > 1:
        return a == b
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        return len(diff) == 1 or (len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]])
    s, t = (a, b) if len(a) < len(b) else (b, a)
    i = 0
    while i < len(s) and s[i] == t[i]:
        i += 1
    return s[i:] == t[i + 1:]


def _fix(w, df):
    """A word DeezAI never uses is probably a typo ("scripy"): use the commonest word one typo away."""
    if w in df or len(w) < 5 or not w.isalpha():
        return w
    near = [v for v in df if v[:1] == w[:1] and _near(w, v)]
    return max(near, key=lambda v: df[v]) if near else w


def search(q, n=5, here="", lab=False):
    """Best matching passages from DeezAI's own pages and guides (BM25)."""
    ix = index()
    qw = {_fix(w, ix["df"]) for w in _words(q)}
    qw |= {w[:-1] for w in qw if w.endswith("s") and len(w) > 4}
    if not qw:
        return []
    k1, b = 1.4, 0.75
    scored = []
    for d in ix["docs"]:
        if not lab and d["url"].split("#")[0] in LAB:
            continue
        tf = {}
        for w in d["w"]:
            if w in qw:
                tf[w] = tf.get(w, 0) + 1
        if not tf:
            continue
        s = 0.0
        for w, f in tf.items():
            idf = math.log(1 + (ix["n"] - ix["df"][w] + 0.5) / (ix["df"][w] + 0.5))
            s += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(d["w"]) / ix["avg"]))
        s *= 1 + 0.5 * len(tf) / len(qw)                       # prefer passages that match more of the question
        if here and here != "/" and d["url"].split("#")[0] == here:
            s *= 1.3                                         # a little extra weight for the page the person is on
        scored.append((s, d))
    scored.sort(key=lambda x: -x[0])
    out, seen = [], set()
    for s, d in scored:
        if d["url"] in seen and len(out) < n - 1:
            continue                                         # one passage per place first, for variety
        seen.add(d["url"])
        out.append({"url": d["url"], "title": d["title"], "text": d["text"], "score": round(s, 2)})
        if len(out) >= n:
            break
    return out


def snippet(text, q, size=260):
    """The sentences that best answer the question (not a window cut from the middle of the page's labels)."""
    words = set(_words(q))
    sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+|\s+[·|]\s+", text) if len(x.split()) >= 5]
    if not sents:
        return text[:size].strip() + ("…" if len(text) > size else "")
    ranked = sorted(sents, key=lambda x: -len(words & set(_words(x))))
    out = ""
    for x in ranked[:3]:
        if len(out) + len(x) > size and out:
            break
        out += (" " if out else "") + x
    return out[:size + 80]


def for_prompt(q, n=3, limit=1800, here="", lab=False):
    hits = search(q, n, here, lab)
    if not hits:
        return ""
    body, used = [], 0
    for h in hits:
        piece = f"[{h['title']} — {h['url']}] " + re.sub(r"\s+\|\s+", " · ", h["text"])
        if used + len(piece) > limit:
            piece = piece[:max(0, limit - used)]
        body.append(piece)
        used += len(piece)
        if used >= limit:
            break
    return "What DeezAI's own pages say (answer from this; name the page so the person can find it):\n" + "\n".join(body) + "\n"


def answer(q, here="", lab=False):
    """Built-in answer when no AI model is set up: the best passage, and where it is."""
    hits = search(q, 3, here, lab)
    if not hits or hits[0]["score"] < 2.5:
        return None, []
    h = hits[0]
    return f"From {h['title']}: {snippet(h['text'], q)}", hits


def api(q, lab=False):
    return [{"url": h["url"], "title": h["title"], "snippet": snippet(h["text"], q, 180)} for h in search(q, 8, lab=lab)]
