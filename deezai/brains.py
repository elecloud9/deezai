# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""The helper's brain: which AI model answers questions in "Ask the helper".

- Built in: no AI model; plain explanations from DeezAI's own text. Nothing leaves the computer.
- On this computer: Ollama or LM Studio. Nothing leaves the computer.
- Cloud: Claude, ChatGPT/OpenAI, Grok, Gemini, Mistral. Needs your own API key, online lookups on,
  and a tick saying you accept that the question and a short summary of findings (titles, AI program
  names and states) are sent. File contents, vault entries, notes and keys are never sent.
API keys are stored like other DeezAI data (AES-256-GCM when encryption is on) and never sent back to the page.
"""
import json
import re
import os
import time
import urllib.error
import urllib.request

from . import core

PROVIDERS = {
    "builtin": {"name": "Built in (no AI model)", "where": "local", "model": "", "about": "Plain explanations written into DeezAI. Always works, nothing leaves the computer."},
    "ollama": {"name": "Ollama", "where": "local", "model": "llama3.2", "url": "http://127.0.0.1:11434",
               "about": "Free models running on this computer (Llama, Qwen, Gemma, Mistral, Phi…). Install from ollama.com, then e.g. 'ollama pull llama3.2'.",
               "site": "https://ollama.com/"},
    "lmstudio": {"name": "LM Studio", "where": "local", "model": "", "url": "http://127.0.0.1:1234",
                 "about": "Desktop app that runs models on this computer. Start its local server (Developer tab).", "site": "https://lmstudio.ai/"},
    "claude": {"name": "Claude (Anthropic)", "where": "cloud", "model": "claude-haiku-5-5",
               "about": "Anthropic's models. Needs an API key from console.anthropic.com (paid per use).", "site": "https://console.anthropic.com/"},
    "openai": {"name": "ChatGPT / GPT (OpenAI)", "where": "cloud", "model": "gpt-5-mini",
               "about": "OpenAI's models. Needs an API key from platform.openai.com (paid per use).", "site": "https://platform.openai.com/"},
    "grok": {"name": "Grok (xAI)", "where": "cloud", "model": "grok-4",
             "about": "xAI's models. Needs an API key from console.x.ai (paid per use).", "site": "https://console.x.ai/"},
    "gemini": {"name": "Gemini (Google)", "where": "cloud", "model": "gemini-flash-latest",
               "about": "Google's models. Needs an API key from Google AI Studio (free tier available).", "site": "https://aistudio.google.com/"},
    "mistral": {"name": "Mistral", "where": "cloud", "model": "mistral-small-latest",
                "about": "Mistral AI's models (EU based). Needs an API key from console.mistral.ai.", "site": "https://console.mistral.ai/"},
}
SENT = ("your question; the titles of up to 60 findings; AI program names and their states; and, if you ask about a web page "
        "with online lookups on, that page's text. Never file contents, notes, vault entries, keys or passwords.")
TIMEOUT = 60


def _path(name):
    return os.path.join(core.LOG_DIR, name) if core.LOG_DIR else None


def settings():
    d = core._jload(_path("helper_brain.json"), {}) if core.LOG_DIR else {}
    d = d if isinstance(d, dict) else {}
    pid = d.get("provider") if d.get("provider") in PROVIDERS else "ollama"     # Ollama was the original behaviour
    keys = core._jload(_path("helper_keys.json"), {}) if core.LOG_DIR else {}
    keys = keys if isinstance(keys, dict) else {}
    return {"provider": pid, "model": d.get("model") or PROVIDERS[pid].get("model", ""), "url": d.get("url") or PROVIDERS[pid].get("url", ""),
            "consent": bool(d.get("consent")), "has_key": {k: bool(v) for k, v in keys.items()}, "_keys": keys}


def public():
    s = settings()
    s.pop("_keys")
    return {**s, "providers": PROVIDERS, "sent": SENT, "online": core.ONLINE}


def save(b):
    pid = b.get("provider")
    if pid not in PROVIDERS:
        return {"ok": False, "message": "Unknown helper type."}
    p = PROVIDERS[pid]
    url = str(b.get("url") or p.get("url", ""))[:200]
    if p["where"] == "local" and url and not url.startswith(("http://127.0.0.1", "http://localhost", "http://[::1]")):
        return {"ok": False, "message": "Local helpers must be on this computer (127.0.0.1 or localhost)."}
    if p["where"] == "cloud" and b.get("consent") is not True:
        return {"ok": False, "message": "Tick the box to accept what is sent to the cloud helper."}
    core._jdump(_path("helper_brain.json"), {"provider": pid, "model": str(b.get("model") or p.get("model", ""))[:80].strip(), "url": url,
                                             "consent": bool(b.get("consent")), "saved": time.strftime("%Y-%m-%d %H:%M:%S")})
    key = str(b.get("key") or "").strip()
    if key or b.get("forget_key"):
        keys = settings()["_keys"]
        if b.get("forget_key"):
            keys.pop(pid, None)
        else:
            keys[pid] = key[:400]
        core._jdump(_path("helper_keys.json"), keys)
    from . import perms
    perms.log("helper", p["where"] == "cloud", p["name"], ("cloud: " + SENT) if p["where"] == "cloud" else "runs on this computer; nothing sent")
    return {"ok": True}


def _post(url, body, headers, limit=2_000_000):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read(limit))


def _get(url, timeout=3):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read(500_000))


def local_models():
    """Models available in Ollama and LM Studio on this computer (empty if not running)."""
    out = {}
    s = settings()
    for pid, path, pick in (("ollama", "/api/tags", lambda d: [m["name"] for m in d.get("models", [])]),
                            ("lmstudio", "/v1/models", lambda d: [m["id"] for m in d.get("data", [])])):
        base = (s["url"] if s["provider"] == pid and s["url"] else PROVIDERS[pid]["url"]).rstrip("/")
        try:
            out[pid] = pick(_get(base + path))
        except Exception:
            out[pid] = None
    return out



def _err_detail(e):
    """The provider's own short error message, without echoing any key."""
    try:
        d = json.loads(e.read(20_000) or b"{}")
        m = d.get("error", {}).get("message") if isinstance(d.get("error"), dict) else d.get("error") or d.get("message")
        m = re.sub(r"(AIza|sk-|xai-)[\w-]{8,}", "[key]", str(m or ""))
        return m.strip()[:160]
    except Exception:
        return ""


RETRY_WAIT = 2


def _gemini_pick(hdr, avoid=None, lite=False):
    """A text model the key can use: Flash by default, Flash-Lite first when the main one is busy."""
    try:
        req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers=hdr)
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            ms = json.loads(r.read(2_000_000)).get("models", [])
    except Exception:
        return None
    ok = [m["name"].removeprefix("models/") for m in ms if "generateContent" in m.get("supportedGenerationMethods", [])
          and not re.search(r"tts|image|embed|live|audio|vision|robot|computer", m["name"])]
    ok = [n for n in ok if n != avoid and n != f"{avoid}"]
    flash = [n for n in ok if "flash" in n and "lite" not in n]
    lites = [n for n in ok if "flash" in n and "lite" in n]
    order = (lites + flash if lite else flash + lites) or ok
    return order[0] if order else None

def ask(prompt, system="You are DeezAI's helper. Explain calmly and plainly to a non-technical person. Never suggest anything harmful."):
    """Returns (answer or None, who answered, error or None)."""
    s = settings()
    pid, model = s["provider"], s["model"]
    p = PROVIDERS[pid]
    if pid == "builtin":
        return None, p["name"], None
    if p["where"] == "cloud":
        if not core.ONLINE:
            return None, p["name"], "Online lookups are off, so the cloud helper was not asked. Built-in answer instead."
        if not s["consent"]:
            return None, p["name"], "Cloud helper chosen but not agreed to. Built-in answer instead."
        key = s["_keys"].get(pid)
        if not key:
            return None, p["name"], f"No API key saved for {p['name']}. Built-in answer instead."
    who = f"{p['name']} · {model}" if model else p["name"]
    try:
        if pid == "ollama":
            d = _post(s["url"].rstrip("/") + "/api/generate", {"model": model or "llama3.2", "prompt": system + "\n\n" + prompt, "stream": False}, {})
            ans = d.get("response", "")
        elif pid in ("lmstudio", "openai", "grok", "mistral"):
            base = {"lmstudio": s["url"].rstrip("/") + "/v1", "openai": "https://api.openai.com/v1", "grok": "https://api.x.ai/v1",
                    "mistral": "https://api.mistral.ai/v1"}[pid]
            hdr = {} if pid == "lmstudio" else {"Authorization": "Bearer " + s["_keys"][pid]}
            body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
            if model:
                body["model"] = model
            d = _post(base + "/chat/completions", body, hdr)
            ans = d["choices"][0]["message"]["content"]
        elif pid == "claude":
            d = _post("https://api.anthropic.com/v1/messages", {"model": model, "max_tokens": 700, "system": system,
                                                                "messages": [{"role": "user", "content": prompt}]},
                      {"x-api-key": s["_keys"][pid], "anthropic-version": "2023-06-01"})
            ans = "".join(c.get("text", "") for c in d.get("content", []) if c.get("type") == "text")
        elif pid == "gemini":
            g = "https://generativelanguage.googleapis.com/v1beta/models"
            body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": [{"parts": [{"text": prompt}]}]}
            hdr = {"x-goog-api-key": s["_keys"][pid]}
            name = (model or "gemini-flash-latest").removeprefix("models/")
            try:
                d = _post(f"{g}/{name}:generateContent", body, hdr)
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    alt = _gemini_pick(hdr)                  # model retired or misspelt: use one the key can reach
                elif e.code in (500, 503):
                    time.sleep(RETRY_WAIT)                   # busy: one quiet retry, then a lighter model
                    try:
                        d, alt = _post(f"{g}/{name}:generateContent", body, hdr), None
                    except urllib.error.HTTPError as e2:
                        if e2.code not in (500, 503):
                            raise
                        alt = _gemini_pick(hdr, avoid=name, lite=True)
                        if not alt:
                            raise
                else:
                    raise
                if e.code == 404 and not alt:
                    raise
                if alt:
                    d = _post(f"{g}/{alt}:generateContent", body, hdr)
                    who = f"{p['name']} · {alt}"
            parts = (d.get("candidates") or [{}])[0].get("content", {}).get("parts", [])
            ans = "".join(pt.get("text", "") for pt in parts)
            if not ans and d.get("promptFeedback", {}).get("blockReason"):
                return None, who, f"Gemini declined to answer ({d['promptFeedback']['blockReason']}). Built-in answer instead."
        else:
            return None, who, "Unknown helper"
    except urllib.error.HTTPError as e:
        msg = {401: "the API key was refused", 403: "access was refused (check the key and that the API is enabled)", 404: "that model name was not found",
               429: "the provider says too many requests or no credit",
               503: "the provider is busy right now; try again in a minute"}.get(e.code, f"error {e.code}")
        detail = _err_detail(e)
        if detail and ("API key" in detail or "API_KEY" in detail):
            msg = "the API key was refused"
        return None, who, f"{p['name']} did not answer: {msg}" + (f" ({detail})" if detail else "") + ". Built-in answer instead."
    except Exception as e:
        where = "is it running?" if p["where"] == "local" else "check the internet connection."
        return None, who, f"Could not reach {p['name']} ({type(e).__name__}); {where} Built-in answer instead."
    ans = (ans or "").strip()[:4000]
    from .helper import HELPER_TOKENS
    HELPER_TOKENS["prompt"] += len(prompt) // 4
    HELPER_TOKENS["answer"] += len(ans) // 4
    return (ans or None), who, None
