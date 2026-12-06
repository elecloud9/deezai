# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Self-updating rules: crypto recommendations, AI-content heuristics, feed sources and the AI model list.

Three layers, later ones win (same idea as signature_store):
  1. Built-in defaults (DEFAULTS below) - always there, so DeezAI works fully offline.
  2. The last signed manifest that was accepted, cached in <data>/rules_manifest.json (+ .sig).
  3. A newer signed manifest fetched on launch - only if online lookups are on and a source is set.

Safety rules for a manifest (anything else is refused and the previous layer stays):
  * It must carry a valid Ed25519 signature by the publisher key (deezai/publisher_key.pub),
    the same key that signs AI-tool list updates (tools/sign_signatures.py signs any file).
  * Its "version" must not be older than the one in use (no roll-back to weaker rules).
  * It can only make crypto rules STRICTER (raise RSA minimums, add deprecated algorithms).
  * AI-content additions are plain phrases and names, never regular expressions (no ReDoS),
    and size-capped. Feed and link addresses must be https.

Where the manifest comes from: DEEZAI_RULES_URL, or {"url": "https://..."} in <data>/rules_source.json.
Its signature is fetched from the same address + ".sig". Nothing about this computer is sent.
"""
import copy
import json
import os
import re
import threading
import time
from urllib.parse import urlparse

from . import core

CHECK_EVERY = 12 * 3600
MAX_MANIFEST = 512 * 1024
_VER = re.compile(r"^\d{4}-\d{2}-\d{2}(?:\.\d{1,3})?$")

DEFAULTS = {
    "version": "2026-12-06",
    "crypto": {
        "rsa_min_bits": 3072, "rsa_allowed_bits": [3072, 4096], "rsa_legacy_below": 2048,
        "deprecated": ["RSA under 2048 bits (e.g. 348, 512, 1024)", "DSA", "SHA-1 signatures", "MD5", "3DES", "RC4", "TLS 1.0 / 1.1"],
        "recommended": [
            {"use": "New RSA keys", "choice": "RSA-3072 (or 4096) with RSA-PSS / SHA-256", "why": "About 128-bit classical security (NIST SP 800-57)."},
            {"use": "Signatures, smaller and faster", "choice": "Ed25519", "why": "Modern elliptic curve; used for DeezAI's own update signatures."},
            {"use": "Data at rest", "choice": "AES-256-GCM", "why": "Stays safe against quantum computers (Grover only halves strength)."},
            {"use": "Key exchange, future-proof", "choice": "Hybrid X25519 + ML-KEM-768 (FIPS 203)", "why": "Protects against 'harvest now, decrypt later'."},
            {"use": "Post-quantum signatures", "choice": "ML-DSA (FIPS 204)", "why": "The planned partner for RSA and Ed25519."},
        ],
    },
    "aicontent": {"ai_tools": [], "strong_phrases": [], "weak_phrases": []},
    "feeds": {
        "news": [
            {"id": "openai", "name": "OpenAI News", "url": "https://openai.com/news/rss.xml", "site": "https://openai.com/news/"},
            {"id": "deepmind", "name": "Google DeepMind blog", "url": "https://deepmind.google/blog/rss.xml", "site": "https://deepmind.google/discover/blog/"},
            {"id": "hf", "name": "Hugging Face blog", "url": "https://huggingface.co/blog/feed.xml", "site": "https://huggingface.co/blog"},
            {"id": "xai", "name": "xAI & Grok (Google News search)", "url": "https://news.google.com/rss/search?q=xAI+OR+Grok+OR+%22Elon+Musk%22+AI&hl=en-GB&gl=GB&ceid=GB:en",
             "site": "https://x.ai/news"},
            {"id": "verge", "name": "The Verge: AI", "url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml", "site": "https://www.theverge.com/ai-artificial-intelligence"},
            {"id": "techcrunch", "name": "TechCrunch: AI", "url": "https://techcrunch.com/category/artificial-intelligence/feed/", "site": "https://techcrunch.com/category/artificial-intelligence/"},
        ],
        "ctf": [
            {"id": "ctftime", "name": "CTFtime: upcoming events", "kind": "ctftime", "url": "https://ctftime.org/api/v1/events/", "site": "https://ctftime.org/event/list/upcoming"},
        ],
    },
    "models": {
        "providers": [
            {"id": "anthropic", "name": "Anthropic Claude", "chat": "https://claude.ai", "api": "https://platform.claude.com",
             "docs": "https://docs.claude.com/en/docs/about-claude/models/overview", "news": "https://www.anthropic.com/news",
             "latest": ["Claude Opus 5.5", "Claude Sonnet 5.5", "Claude Haiku 5.5", "Claude Fable 5.2"]},
            {"id": "openai", "name": "OpenAI GPT", "chat": "https://chatgpt.com", "api": "https://platform.openai.com",
             "docs": "https://platform.openai.com/docs/models", "news": "https://openai.com/news/", "latest": []},
            {"id": "google", "name": "Google Gemini", "chat": "https://gemini.google.com", "api": "https://aistudio.google.com",
             "docs": "https://ai.google.dev/gemini-api/docs/models", "news": "https://blog.google/technology/google-deepmind/", "latest": []},
            {"id": "xai", "name": "xAI Grok", "chat": "https://grok.com", "api": "https://console.x.ai",
             "docs": "https://docs.x.ai/docs/models", "news": "https://x.ai/news", "latest": []},
        ],
        "leaderboards": [
            {"name": "LMArena (crowd-voted)", "url": "https://lmarena.ai/leaderboard"},
            {"name": "Artificial Analysis (benchmarks, speed, price)", "url": "https://artificialanalysis.ai/leaderboards/models"},
        ],
    },
}

_STATE = {"rules": copy.deepcopy(DEFAULTS), "source": "built-in", "checked": None, "error": None, "lock": threading.Lock()}


def current():
    return _STATE["rules"]


def status():
    return {"version": _STATE["rules"]["version"], "source": _STATE["source"], "checked": _STATE["checked"],
            "error": _STATE["error"], "configured": bool(source_url()), "online": bool(core.ONLINE)}


def _path(name):
    return os.path.join(core.LOG_DIR or ".", name)


def source_url():
    url = os.environ.get("DEEZAI_RULES_URL") or (core._jload(_path("rules_source.json"), {}) or {}).get("url")
    return url if isinstance(url, str) and url.startswith("https://") else None


def _https(u):
    return isinstance(u, str) and urlparse(u).scheme == "https" and bool(urlparse(u).hostname) and len(u) < 600


def _phrases(xs, cap=300, n=80):
    if not isinstance(xs, list):
        raise ValueError("expected a list of phrases")
    out = [str(x).strip()[:n] for x in xs[:cap] if isinstance(x, str) and len(str(x).strip()) >= 3]
    return out


def validate(doc, base=None):
    """Merge a manifest onto `base` (default: what is in use). Returns new rules or raises ValueError."""
    base = copy.deepcopy(base or current())
    if not isinstance(doc, dict):
        raise ValueError("not a JSON object")
    ver = str(doc.get("version", ""))
    if not _VER.match(ver):
        raise ValueError("version must look like 2026-12-06 or 2026-12-06.1")
    if _vkey(ver) < _vkey(base["version"]):
        raise ValueError(f"version {ver} is older than {base['version']} in use (roll-back refused)")
    base["version"] = ver
    c = doc.get("crypto")
    if c is not None:
        if not isinstance(c, dict):
            raise ValueError("crypto must be an object")
        bc = base["crypto"]
        if "rsa_min_bits" in c:
            v = int(c["rsa_min_bits"])
            if v < bc["rsa_min_bits"] or v > 16384:
                raise ValueError("rsa_min_bits can only go up")
            bc["rsa_min_bits"] = v
        if "rsa_legacy_below" in c:
            v = int(c["rsa_legacy_below"])
            if v < bc["rsa_legacy_below"] or v > bc["rsa_min_bits"]:
                raise ValueError("rsa_legacy_below can only go up, and not past rsa_min_bits")
            bc["rsa_legacy_below"] = v
        if "rsa_allowed_bits" in c:
            bits = sorted({int(b) for b in c["rsa_allowed_bits"]})
            if not bits or any(b < bc["rsa_min_bits"] or b > 16384 or b % 1024 not in (0, 512) for b in bits):
                raise ValueError("rsa_allowed_bits must all be at or above rsa_min_bits")
            bc["rsa_allowed_bits"] = bits
        bc["rsa_allowed_bits"] = [b for b in bc["rsa_allowed_bits"] if b >= bc["rsa_min_bits"]] or [bc["rsa_min_bits"]]
        if "deprecated" in c:
            bc["deprecated"] = list(dict.fromkeys(bc["deprecated"] + _phrases(c["deprecated"], 60, 120)))
        if "recommended" in c:
            rec = [{k: str(r.get(k, ""))[:200] for k in ("use", "choice", "why")} for r in c["recommended"][:20] if isinstance(r, dict)]
            if rec:
                bc["recommended"] = rec
    a = doc.get("aicontent")
    if a is not None:
        if not isinstance(a, dict):
            raise ValueError("aicontent must be an object")
        for k in ("ai_tools", "strong_phrases", "weak_phrases"):
            if k in a:
                base["aicontent"][k] = _phrases(a[k])
    f = doc.get("feeds")
    if f is not None:
        for k in ("news", "ctf"):
            if k in f:
                items = []
                for x in f[k][:30]:
                    if not isinstance(x, dict) or not _https(x.get("url")):
                        raise ValueError(f"feeds.{k}: every feed needs an https url")
                    items.append({"id": re.sub(r"[^a-z0-9_-]", "", str(x.get("id", "")).lower())[:24] or f"f{len(items)}",
                                  "name": str(x.get("name", ""))[:80], "url": x["url"],
                                  "site": x.get("site") if _https(x.get("site")) else "",
                                  **({"kind": "ctftime"} if x.get("kind") == "ctftime" else {})})
                base["feeds"][k] = items
    m = doc.get("models")
    if m is not None:
        provs = []
        for p in m.get("providers", [])[:20]:
            if not isinstance(p, dict):
                continue
            q = {"id": str(p.get("id", ""))[:24], "name": str(p.get("name", ""))[:60], "latest": _phrases(p.get("latest", []), 12, 60)}
            for k in ("chat", "api", "docs", "news"):
                q[k] = p.get(k) if _https(p.get(k)) else ""
            provs.append(q)
        if provs:
            base["models"]["providers"] = provs
        lbs = [{"name": str(x.get("name", ""))[:80], "url": x["url"]} for x in m.get("leaderboards", [])[:10]
               if isinstance(x, dict) and _https(x.get("url"))]
        if lbs:
            base["models"]["leaderboards"] = lbs
    return base


def _vkey(v):
    d, _, n = str(v).partition(".")
    return (d, int(n or 0))


def _apply(rules, source):
    with _STATE["lock"]:
        _STATE["rules"], _STATE["source"] = rules, source
    from . import aicontent
    a = rules["aicontent"]
    aicontent.extend(tools=a["ai_tools"], strong=a["strong_phrases"], weak=a["weak_phrases"])


def _verified(raw, sig):
    from .signature_store import verify
    return len(raw) <= MAX_MANIFEST and verify(raw, sig)


def load_cached():
    """Apply the last accepted signed manifest, if any (no network)."""
    p = _path("rules_manifest.json")
    if not os.path.exists(p):
        return False
    try:
        with open(p, "rb") as fh:
            raw = fh.read(MAX_MANIFEST + 1)
        with open(p + ".sig", "rb") as fh:
            sig = fh.read(1024)
        if not _verified(raw, sig):
            _STATE["error"] = "cached rules ignored: signature check failed"
            return False
        _apply(validate(json.loads(raw), DEFAULTS), "cached signed update")
        return True
    except (OSError, ValueError, TypeError) as e:
        _STATE["error"] = f"cached rules ignored: {e}"
        return False


def check_now(force=False):
    """Fetch, verify and apply a newer manifest. Never raises; returns status()."""
    url = source_url()
    if not url:
        _STATE["error"] = None
        return {**status(), "message": "No rules source set; using the built-in or cached rules."}
    if not core.ONLINE:
        return {**status(), "message": "Online lookups are off; using the built-in or cached rules."}
    stamp = core._jload(_path("rules_checked.json"), {}) or {}
    if not force and time.time() - float(stamp.get("t", 0)) < CHECK_EVERY:
        return {**status(), "message": "Checked recently."}
    from . import netfetch
    try:
        raw = netfetch.fetch(url, MAX_MANIFEST, accept="application/json")
        sig = netfetch.fetch(url + ".sig", 1024, accept="application/octet-stream")
        if not _verified(raw, sig):
            raise ValueError("signature missing or not from the publisher")
        rules = validate(json.loads(raw))
        core.private_dir(core.LOG_DIR or ".")
        with open(_path("rules_manifest.json"), "wb") as fh:
            fh.write(raw)
        with open(_path("rules_manifest.json.sig"), "wb") as fh:
            fh.write(sig)
        _apply(rules, "signed update (fetched)")
        _STATE["error"] = None
        msg = f"Rules updated to {rules['version']}."
    except Exception as e:                   # offline, refused, bad signature: keep what we have
        _STATE["error"] = f"update not applied: {str(e)[:160]}"
        msg = "Kept the current rules."
    _STATE["checked"] = core.now() if hasattr(core, "now") else time.strftime("%Y-%m-%d %H:%M:%S")
    core._jdump(_path("rules_checked.json"), {"t": time.time()})
    return {**status(), "message": msg}


def startup():
    """On launch: cached rules first (offline-safe), then a background check if allowed."""
    load_cached()
    if source_url() and core.ONLINE:
        threading.Thread(target=check_now, daemon=True).start()
    return status()
