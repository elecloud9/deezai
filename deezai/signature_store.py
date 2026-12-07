# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Editable list of known AI tools (FR-13).

Three layers, later ones add to earlier ones:
  1. Built-in defaults (deezai/signatures.py)
  2. Signed updates from the publisher: <data>/signatures_update.json + .sig
     (Ed25519; checked against deezai/publisher_key.pub; refused if the signature fails)
  3. The owner's own additions: <data>/signatures_local.json (trusted, never shared)

File format (both files):
{
  "version": "2026-12-02",
  "tools":    [{"match": "superagent", "label": "SuperAgent", "kind": "autonomous-agent", "whole_word": false}],
  "domains":  {"api.example-ai.com": "Example AI API"},
  "ports":    {"9999": "Example AI server"},
  "paid_services": ["Example AI API"]
}
"""
import json
import os
import pkgutil

from . import core
from .core import RISK, add
from .signatures import AI_DOMAINS, AI_PORTS, PAY_PER_USE, PROCESS_SIGNATURES, WHOLE_WORD

MAX_ENTRIES = 5000
LOADED = {"update": None, "local": None, "errors": []}


def _public_key():
    try:
        data = pkgutil.get_data("deezai", "publisher_key.pub")
    except (OSError, FileNotFoundError):
        return None
    if not data:
        return None
    from cryptography.hazmat.primitives.serialization import load_pem_public_key
    return load_pem_public_key(data)


def verify(raw, sig):
    """True only if `sig` is a valid Ed25519 signature of `raw` by the publisher key."""
    key = _public_key()
    if key is None:
        return False
    try:
        key.verify(sig, raw)
        return True
    except Exception:
        return False


def _validate(doc):
    if not isinstance(doc, dict):
        raise ValueError("not a JSON object")
    tools = doc.get("tools", [])
    if not isinstance(tools, list) or len(tools) > MAX_ENTRIES:
        raise ValueError("tools must be a list of at most 5000 entries")
    clean = []
    for t in tools:
        m = str(t.get("match", "")).lower().strip()[:80]
        kind = t.get("kind")
        if len(m) < 2 or kind not in RISK:
            raise ValueError(f"bad tool entry: {t!r:.80}")
        clean.append((m, str(t.get("label") or m)[:80], kind, bool(t.get("whole_word"))))
    domains = {str(k).lower()[:120]: str(v)[:80] for k, v in dict(doc.get("domains", {})).items()}
    ports = {int(k): str(v)[:80] for k, v in dict(doc.get("ports", {})).items() if 0 < int(k) < 65536}
    paid = {str(x)[:80] for x in doc.get("paid_services", [])}
    if len(domains) > MAX_ENTRIES or len(ports) > MAX_ENTRIES:
        raise ValueError("too many entries")
    return clean, domains, ports, paid


def _apply(parsed):
    tools, domains, ports, paid = parsed
    for m, label, kind, whole in tools:              # update in place: other modules hold references
        PROCESS_SIGNATURES[m] = (label, kind)
        if whole:
            WHOLE_WORD.add(m)
    AI_DOMAINS.update(domains)
    AI_PORTS.update(ports)
    PAY_PER_USE.update(paid)
    return len(tools) + len(domains) + len(ports)


def load():
    """Apply the signed update and the owner's additions (call once at start)."""
    LOADED["errors"].clear()
    d = core.LOG_DIR or "."
    upd = os.path.join(d, "signatures_update.json")
    if os.path.exists(upd):
        raw = open(upd, "rb").read(5_000_000)
        try:
            sig = open(upd + ".sig", "rb").read(1024)
        except OSError:
            sig = b""
        if verify(raw, sig):
            try:
                n = _apply(_validate(json.loads(raw)))
                LOADED["update"] = {"entries": n, "version": json.loads(raw).get("version")}
            except (ValueError, TypeError) as e:
                LOADED["errors"].append(f"update rejected: {e}")
        else:
            LOADED["errors"].append("update rejected: signature missing or not from the publisher")
            add("security", "MEDIUM", "Signature update refused", "signatures_update.json is not signed by the publisher key")
    loc = os.path.join(d, "signatures_local.json")
    if os.path.exists(loc):
        try:
            LOADED["local"] = {"entries": _apply(_validate(json.loads(open(loc, "rb").read(5_000_000))))}
        except (ValueError, TypeError) as e:
            LOADED["errors"].append(f"your additions were not loaded: {e}")
    return LOADED


def add_local_tool(match, label, kind, whole_word=False):
    """Add one AI tool to the owner's own list."""
    if kind not in RISK:
        raise ValueError(f"kind must be one of: {', '.join(sorted(RISK))}")
    path = os.path.join(core.LOG_DIR or ".", "signatures_local.json")
    doc = {"tools": [], "domains": {}, "ports": {}, "paid_services": []}
    if os.path.exists(path):
        doc = json.loads(open(path, encoding="utf-8").read())
    doc["tools"] = [t for t in doc.get("tools", []) if t.get("match") != match.lower()]
    doc["tools"].append({"match": match.lower(), "label": label, "kind": kind, "whole_word": whole_word})
    _validate(doc)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1)
    _apply(_validate({"tools": [doc["tools"][-1]]}))
    return doc["tools"][-1]
