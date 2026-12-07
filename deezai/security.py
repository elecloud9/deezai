# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Security lab: passcode wall, security agents, OWASP and agency resources."""
from collections import deque
import json
import os
import time
import hashlib
import hmac
import secrets as _secrets
from .core import psutil

from . import core
from .core import add, now
from .signatures import match_signature


SEC_SESSIONS = {}          # token -> expiry


def security_path():
    return os.path.join(core.LOG_DIR or ".", "security.json")


def _sec_cfg():
    try:
        with open(security_path(), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def passcode_is_set():
    return bool(_sec_cfg().get("hash"))


def set_passcode(code):
    if len(code) < 6:
        return False, "Use at least 6 characters."
    if passcode_is_set():
        return False, "A passcode is already set."
    salt = _secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", code.encode(), bytes.fromhex(salt), 300_000).hex()
    with open(security_path(), "w", encoding="utf-8") as fh:
        json.dump({"salt": salt, "hash": h, "set": now()}, fh)
    try:
        os.chmod(security_path(), 0o600)
    except OSError:
        pass
    return True, "Passcode set."


_SEC_FAILS = deque(maxlen=10)


def unlock(code):
    if len([t for t in _SEC_FAILS if time.time() - t < 300]) >= 5:
        return None, "Too many tries. Wait 5 minutes."
    c = _sec_cfg()
    if not c.get("hash"):
        return None, "No passcode set yet."
    h = hashlib.pbkdf2_hmac("sha256", code.encode(), bytes.fromhex(c["salt"]), 300_000).hex()
    if not hmac.compare_digest(h, c["hash"]):
        _SEC_FAILS.append(time.time())
        add("security", "MEDIUM", "Wrong Security lab passcode", "failed unlock attempt")
        return None, "Wrong passcode."
    tok = _secrets.token_urlsafe(24)
    _prune_sessions()
    SEC_SESSIONS[tok] = time.time() + 30 * 60
    return tok, "Unlocked for 30 minutes."


def _prune_sessions():
    t = time.time()
    for k in [k for k, exp in SEC_SESSIONS.items() if exp < t]:
        SEC_SESSIONS.pop(k, None)
    while len(SEC_SESSIONS) > 20:
        SEC_SESSIONS.pop(next(iter(SEC_SESSIONS)))


def sec_left(tok):
    """Seconds until this Security lab session locks itself (0 if locked)."""
    exp = SEC_SESSIONS.get(tok or "")
    return max(0, int(exp - time.time())) if exp else 0


def sec_ok(tok):
    _prune_sessions()
    exp = SEC_SESSIONS.get(tok or "")
    return bool(exp and exp > time.time())


AGENCY_LINKS = [
    ("UK NCSC: Guidelines for secure AI system development", "https://www.ncsc.gov.uk/collection/guidelines-secure-ai-system-development"),
    ("UK AI Security Institute", "https://www.aisi.gov.uk/"),
    ("CISA: Artificial Intelligence", "https://www.cisa.gov/ai"),
    ("CISA: Known Exploited Vulnerabilities catalog", "https://www.cisa.gov/known-exploited-vulnerabilities-catalog"),
    ("NIST: AI Risk Management Framework", "https://www.nist.gov/itl/ai-risk-management-framework"),
    ("NIST National Vulnerability Database", "https://nvd.nist.gov/"),
    ("MITRE ATLAS: adversarial threats to AI", "https://atlas.mitre.org/"),
    ("OWASP GenAI Security Project (LLM Top 10)", "https://genai.owasp.org/"),
    ("ENISA (EU Agency for Cybersecurity)", "https://www.enisa.europa.eu/"),
    ("CVE Program", "https://www.cve.org/"),
]


# OWASP Top 10 for LLM Applications (2025) and how DeezAI helps with each
OWASP_LLM = [
    ("LLM01", "Prompt Injection", "Agent board messages and fetched web pages are fenced as untrusted; the helper never follows them."),
    ("LLM02", "Sensitive Information Disclosure", "Metadata only; API keys are seen by name, never value; tripwire replies hold no device data."),
    ("LLM03", "Supply Chain", "Lists AI models on disk and installed AI tools; CVE watch checks them."),
    ("LLM04", "Data and Model Poisoning", "Who's who shows where local models came from (Hugging Face ids)."),
    ("LLM05", "Improper Output Handling", "Dashboard renders all outside text as plain text (no HTML injection)."),
    ("LLM06", "Excessive Agency", "Agent states, Allow/Hold back, holding area and Freeze."),
    ("LLM07", "System Prompt Leakage", "Out of scope: DeezAI does not read prompts."),
    ("LLM08", "Vector and Embedding Weaknesses", "Flags exposed vector databases (e.g. Qdrant port) on the network."),
    ("LLM09", "Misinformation", "Helper answers only from local facts; who's who links to sources."),
    ("LLM10", "Unbounded Consumption", "Free vs paid usage gauges and daily limits."),
]


def security_agents():
    out = []
    for p in psutil.process_iter(["pid", "name", "exe", "cmdline", "username"]):
        try:
            text = f"{p.info['name'] or ''} {p.info['exe'] or ''} {' '.join(p.info['cmdline'] or [])}".lower()
            for label, cat in match_signature(text):
                if cat == "recon":
                    out.append({"name": label, "pid": p.info["pid"], "user": p.info["username"],
                                "cmd": " ".join(p.info["cmdline"] or [])[:200]})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return out
