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
# How to get an API key, step by step, shown where the provider is chosen. Checked December 2026.
KEY_GUIDES = {
    "mistral": {
        "title": "How to get a Mistral API key (about 5 minutes)", "who": "Mistral",
        "steps": [
            ["Open Mistral AI Studio", "Go to console.mistral.ai and sign up or sign in. You can use an email address, or a Google, Microsoft or Apple account.", "https://console.mistral.ai/"],
            ["Switch on the API plan (do not skip)", "Mistral has two plans: one for chat (Le Chat / Vibe) and a separate API Plan for keys like this one. A free chat plan is not enough. In the Admin Console open Subscriptions and the API Plan tab (older screens: Mistral AI Studio tab, Compare plans) and choose the free option (Free mode or Experiment). Mistral texts a code to your phone to verify it; no card is needed. Scale is pay as you go. Without an API plan every key gets error 402: You need a subscription.", "https://admin.mistral.ai/"],
            ["Check it in Mistral first", "In Studio, try a question in Mistral's own playground. If the playground also refuses, the plan is not active yet: the problem is on Mistral's side, not in DeezAI.", "https://console.mistral.ai/"],
            ["Open API Keys", "Back in Studio (console.mistral.ai), open API Keys in the menu on the left.", "https://console.mistral.ai/api-keys"],
            ["Make a new key", "Press New key. Name it DeezAI, set an expiry date (three months is sensible) and keep connector access at Shared connectors only. Then create it.", ""],
            ["Copy it now", "Mistral shows the full key only once. Copy it straight away. Do not email it, put it in Teams or save it in a document.", ""],
            ["Paste it into DeezAI", "Here, with Mistral chosen: paste the key, tick the box to accept what is sent, press Save, then Test. The cloud helper is only asked while Online lookups is on (the switch at the top of every page).", ""],
        ],
        "warn": "On the free Experiment plan, Mistral may use your requests to train its models. DeezAI sends your question, the titles of up to 60 findings and AI program names, never files, notes, keys or passwords. If that matters, use the Scale plan or a model on this computer.",
        "doc": "https://docs.mistral.ai/getting-started/quickstarts/studio/activate-and-generate-api-key",
    },
    "claude": {
        "title": "How to get a Claude (Anthropic) API key (about 5 minutes)", "who": "Anthropic",
        "steps": [
            ["Open the Claude Console", "Go to platform.claude.com (console.anthropic.com goes there too) and sign up or sign in. This is separate from a claude.ai chat subscription.", "https://platform.claude.com/"],
            ["Buy credits first", "The API is prepaid: open Settings, Billing and Buy credits (a small amount is enough to try). With no credits, keys do not work.", "https://platform.claude.com/settings/billing"],
            ["Open API keys", "Open Settings, API keys. If Create key is greyed out, your role cannot make keys: ask your organisation's admin.", "https://platform.claude.com/settings/keys"],
            ["Make a new key", "Press Create key, name it DeezAI, choose an expiry and the workspace, then create it.", ""],
            ["Copy it now", "The key is shown only once. Copy it straight away; never email it or put it in Teams.", ""],
            ["Paste it into DeezAI", "Here, with Claude chosen: paste the key, tick the box to accept what is sent, Save, then Test. It is only asked while Online lookups is on.", ""],
        ],
        "warn": "Every answer costs a little from your credits. Set a spending limit in Billing.",
        "doc": "https://platform.claude.com/docs/en/get-api-key",
    },
    "openai": {
        "title": "How to get an OpenAI (ChatGPT) API key (about 5 minutes)", "who": "OpenAI",
        "steps": [
            ["Open the OpenAI Platform", "Go to platform.openai.com and sign up or sign in. A ChatGPT Plus subscription does not include the API: billing is separate.", "https://platform.openai.com/"],
            ["Add credit", "Open Settings, Billing and add a payment method and a little credit. Set a monthly limit while you are there.", "https://platform.openai.com/settings/organization/billing/overview"],
            ["Open API keys", "Open API keys in the menu on the left.", "https://platform.openai.com/api-keys"],
            ["Make a new key", "Press Create new secret key, name it DeezAI, keep the default project, then Create secret key.", ""],
            ["Copy it now", "You cannot see the key again after you close the box. Copy it straight away; never email it or put it in Teams.", ""],
            ["Paste it into DeezAI", "Here, with ChatGPT / GPT chosen: paste the key, tick the box, Save, then Test. It is only asked while Online lookups is on.", ""],
        ],
        "warn": "Pay per use. Keep the monthly limit low while you try it.",
        "doc": "https://platform.openai.com/docs/quickstart",
    },
    "grok": {
        "title": "How to get a Grok (xAI) API key (about 5 minutes)", "who": "xAI",
        "steps": [
            ["Open the xAI Console", "Go to console.x.ai (not grok.com) and sign up or sign in. An existing Grok or X account works.", "https://console.x.ai/"],
            ["Set up your team", "Keep the suggested team name (Personal) and continue. Keys and billing belong to the team shown at the top left.", ""],
            ["Add credits", "Choose a credits plan or skip for now; xAI's quickstart says to load credits before using the API.", ""],
            ["Open API Keys", "Open API Keys in the menu on the left.", "https://console.x.ai/team/default/api-keys"],
            ["Make and copy a key", "Press Create API Key, name it DeezAI, create it and copy it straight away. Treat this as the only time you see it.", ""],
            ["Paste it into DeezAI", "Here, with Grok chosen: paste the key, tick the box, Save, then Test. It is only asked while Online lookups is on.", ""],
        ],
        "warn": "Pay per use once any free credits are spent.",
        "doc": "https://docs.x.ai/docs/quickstart",
    },
    "gemini": {
        "title": "How to get a Gemini API key (about 3 minutes)", "who": "Google",
        "steps": [
            ["Open Google AI Studio", "Go to aistudio.google.com and sign in with a Google account.", "https://aistudio.google.com/"],
            ["Open API Keys", "Open Get API key (the API Keys page).", "https://aistudio.google.com/app/apikey"],
            ["Choose a project", "AI Studio makes a project for a new account. If you already use Google Cloud, import a project first. A work or university account may not be allowed to make keys: use a personal account.", ""],
            ["Make and copy a key", "Press Create API key, pick the project, and copy the key.", ""],
            ["Paste it into DeezAI", "Here, with Gemini chosen: paste the key, tick the box, Save, then Test. It is only asked while Online lookups is on.", ""],
        ],
        "warn": "On the free tier, Google may use what you send to improve its products. DeezAI sends your question, finding titles and AI program names, never files, notes, keys or passwords. Paid use keeps your data out of training.",
        "doc": "https://ai.google.dev/gemini-api/docs/api-key",
    },
    "lmstudio": {
        "title": "How to set up LM Studio (no key needed)", "who": "LM Studio",
        "steps": [
            ["Install LM Studio", "Download it from lmstudio.ai and install it. It runs models on this computer; nothing is sent anywhere.", "https://lmstudio.ai/"],
            ["Download a model", "In the Discover tab, search for a small model such as Gemma 3 1B or Llama 3.2 3B and download it.", ""],
            ["Start the local server", "Open the Developer tab, choose the model, and switch on Start server. It listens on port 1234 unless you change it.", ""],
            ["Connect DeezAI", "Here, with LM Studio chosen: the address is http://127.0.0.1:1234. Reload this card, pick the model from the list, Save, then Test.", ""],
        ],
        "warn": "Keep the server on this computer only: do not switch on serving on the network unless you mean to share it.",
        "doc": "https://lmstudio.ai/docs/developer/core/server",
    },
    "ollama": {
        "title": "How to set up Ollama (no key needed)", "who": "Ollama",
        "steps": [
            ["Follow the 5 steps", "The Offline helper in 5 steps box (in Helper's brain) installs Ollama, downloads a small model and makes it your helper, with a tick on each step.", ""],
            ["Or by hand", "Install from ollama.com/download, then in a terminal: ollama pull gemma3:1b. Reload this card and pick the model.", "https://ollama.com/download"],
        ],
        "warn": "Do not sign in to Ollama or choose models ending in cloud if you want everything to stay on this computer.",
        "doc": "https://docs.ollama.com/",
    },
}


SAFE_KEY = ("DeezAI keeps the key on this computer only and never shows it again; Forget the saved key removes it. "
            "If a key leaks, delete it on the provider's API keys page and make a new one.")


def key_guides():
    return KEY_GUIDES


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
            "consent": bool(d.get("consent")), "backup": d.get("backup") if isinstance(d.get("backup"), dict) else {}, "has_key": {k: bool(v) for k, v in keys.items()}, "_keys": keys}


def public():
    s = settings()
    s.pop("_keys")
    return {**s, "providers": PROVIDERS, "sent": SENT, "online": core.ONLINE, "small_models": SMALL_MODELS, "pull": PULL,
            "ollama_app": OLLAMA_APP, "disk": disk(), "ollama_check": ollama_check(),
            "specialists": {k: v for k, v in specialists().items() if k != "_built"}, "key_guides": KEY_GUIDES, "safe_key": SAFE_KEY,
            "ollama_using": ollama_model(s["model"], s["url"] if s["provider"] == "ollama" else None) if s["provider"] == "ollama" else ""}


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
                                             "consent": bool(b.get("consent")), "backup": settings().get("backup") or {},
                                             "saved": time.strftime("%Y-%m-%d %H:%M:%S")})
    key = clean_key(b.get("key"))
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


def _web_only(url):
    """Only http(s) addresses: never file:// or other schemes, whatever the settings say."""
    if not str(url).lower().startswith(("http://", "https://")):
        raise ValueError("only http(s) addresses are allowed")
    return url


_LOOPBACK = ("127.0.0.1", "localhost", "::1", "[::1]")
_DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # never send this computer's own addresses through a proxy


def _is_loopback(url):
    from urllib.parse import urlsplit
    return (urlsplit(str(url)).hostname or "").lower() in _LOOPBACK


def _open(req, timeout):
    """Local model servers are reached directly: a system or university proxy must never handle 127.0.0.1."""
    url = req.full_url if isinstance(req, urllib.request.Request) else req
    _web_only(url)
    if _is_loopback(url):
        return _DIRECT.open(req, timeout=timeout)  # nosec B310 - scheme checked by _web_only
    return urllib.request.urlopen(req, timeout=timeout)  # nosec B310 - scheme checked by _web_only


def _post(url, body, headers, limit=2_000_000, timeout=None):
    req = urllib.request.Request(_web_only(url), data=json.dumps(body).encode(), headers={"Content-Type": "application/json", **headers})
    with _open(req, timeout or TIMEOUT) as r:
        return json.loads(r.read(limit))


def _get(url, timeout=3):
    with _open(_web_only(url), timeout) as r:
        return json.loads(r.read(500_000))


PREFER = ("gemma3:1b", "llama3.2:1b", "llama3.2:3b", "qwen2.5:0.5b")


def ollama_model(model, url=None):
    """The model Ollama will really be asked with: the chosen one if it is downloaded, otherwise one that is.
    Stops 'model not found' when the chosen name (for example the old default llama3.2) was never downloaded."""
    try:
        have = [m["name"] for m in _get((url or ollama_url()).rstrip("/") + "/api/tags").get("models", [])]
    except Exception:
        return model or "llama3.2"
    if not have:
        return model or "llama3.2"
    want = (model or "").strip()
    for name in (want, want + ":latest"):
        if name and name in have:
            return name
    return next((m for m in PREFER if m in have), sorted(have)[0])


def ollama_check():
    """Why DeezAI can or cannot see Ollama, in plain words. Only looks at this computer."""
    import socket
    from urllib.parse import urlsplit
    u = urlsplit(ollama_url())
    host, port = u.hostname or "127.0.0.1", u.port or 11434
    try:
        d = _get(ollama_url() + "/api/tags")
        n = len(d.get("models", [])) if isinstance(d, dict) else 0
        return {"state": "ok", "message": f"Ollama is answering at {host}:{port} with {n} model{'' if n == 1 else 's'}."}
    except Exception as e:
        err = f"{type(e).__name__}"
    try:
        with socket.create_connection((host, port), timeout=2):
            listening = True
    except OSError:
        listening = False
    names = set()
    try:
        for pr in core.psutil.process_iter(["name"]):
            names.add((pr.info.get("name") or "").lower())
    except Exception:
        pass
    proc = any(nm.startswith("ollama") for nm in names)
    if listening:
        return {"state": "not_ollama", "message": f"Something is listening at {host}:{port} but it did not answer like Ollama ({err}). "
                "Close other model apps using that port, restart Ollama, then press Check again."}
    if proc:
        return {"state": "starting", "message": "The Ollama program is running but not answering yet. Wait 10 seconds and press Check again. "
                "If it stays like this, quit Ollama from its icon by the clock and open it again."}
    return {"state": "not_running", "message": f"Ollama is not running on this computer (nothing at {host}:{port}). "
            "Open Ollama from the Start menu or Applications, then press Check again. If DeezAI runs in a virtual machine, WSL or a "
            "shared server, install Ollama there instead: DeezAI only looks on the computer it runs on."}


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
MODEL_SWAP = {}            # provider -> (the model asked for, the one used instead), shown to the person


def _openai_pick(base, hdr, avoid=()):
    """For Mistral, OpenAI and Grok: a chat model this key can use, preferring small and fast ones."""
    try:
        req = urllib.request.Request(base + "/models", headers=hdr)
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # nosec B310 - fixed https address
            ms = json.loads(r.read(2_000_000)).get("data", [])
    except Exception:
        return None
    chat = []
    for m in ms:
        mid = str(m.get("id", ""))
        caps = m.get("capabilities") or {}
        if not mid or mid in (avoid if isinstance(avoid, (set, list, tuple)) else {avoid}) or (caps and caps.get("completion_chat") is False):
            continue
        if re.search(r"embed|moderation|ocr|tts|whisper|audio|image|dall|transcri|realtime|search|codestral-embed", mid):
            continue
        chat.append(mid)
    for want in (r"small.*latest", r"ministral.*latest", r"small", r"ministral|mini", r"nemo", r"medium.*latest", r"medium", r"latest", r"."):
        hit = sorted(x for x in chat if re.search(want, x))
        if hit:
            return hit[0]
    return None


def _gemini_pick(hdr, avoid=None, lite=False):
    """A text model the key can use: Flash by default, Flash-Lite first when the main one is busy."""
    try:
        req = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers=hdr)
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # nosec B310 - fixed https address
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


# Small models that run on most computers, for a free offline backup (sizes are the download, roughly).
# The stronger, optional Security helper: Cisco Foundation AI's cyber-security model, instruction-tuned, 4-bit.
# Cisco publishes the full model; this 4-bit GGUF copy of it is the one Ollama can download directly.
SECURITY_8B = {"name": "hf.co/mradermacher/Foundation-Sec-8B-Instruct-GGUF:Q4_K_M", "short": "Foundation-sec-8B-Instruct",
               "who": "Cisco Foundation AI (built on Meta's Llama 3.1 8B); 4-bit GGUF copy by mradermacher on Hugging Face",
               "size": "about 4.9 GB", "bytes": 4_921_000_000, "ram": "16 GB", "ram_gb": 15,
               "about": "Trained on cyber-security text from the start, then tuned to follow instructions. Better at CVEs, "
                        "MITRE ATT&CK, alerts and threat reports than a general 1B model; slower, and needs a 16 GB computer.",
               "card": "https://huggingface.co/fdtn-ai/Foundation-Sec-8B-Instruct"}

SMALL_MODELS = [
    {"name": "qwen2.5:0.5b", "size": "about 400 MB", "bytes": 400_000_000, "ram": "2 GB", "about": "Tiny and quick. Fine for short explanations; weaker on detail."},
    {"name": "gemma3:1b", "size": "about 800 MB", "bytes": 815_000_000, "ram": "4 GB", "about": "Google's small open model. A good balance for older laptops."},
    {"name": "llama3.2:1b", "size": "about 1.3 GB", "bytes": 1_300_000_000, "ram": "4 GB", "about": "Meta's small model. Clear, plain answers."},
    {"name": "llama3.2:3b", "size": "about 2 GB", "bytes": 2_000_000_000, "ram": "8 GB", "about": "Better answers; wants 8 GB of memory or more."},
]
OLLAMA_APP = {"size": "about 2 to 4 GB", "bytes": 4_000_000_000,
              "note": "The Linux download includes graphics-card libraries, so the program itself takes a few GB."}


def model_dir():
    """Where Ollama keeps models on this computer (or will, once installed)."""
    import sys
    env = os.environ.get("OLLAMA_MODELS")
    home = os.path.expanduser("~")
    cands = ([env] if env else []) + (
        [os.path.join(home, ".ollama", "models")] if sys.platform in ("win32", "darwin")
        else ["/usr/share/ollama/.ollama/models", "/var/lib/ollama/.ollama/models", os.path.join(home, ".ollama", "models")])
    for c in cands:
        if os.path.isdir(c):
            return c, True
    return cands[0], False


def disk():
    """Free space on the drive that holds (or will hold) the models. Sizes only; nothing is read."""
    import shutil
    path, exists = model_dir()
    probe = path
    while probe and not os.path.exists(probe):
        parent = os.path.dirname(probe)
        if parent == probe:
            break
        probe = parent
    try:
        u = shutil.disk_usage(probe or "/")
    except OSError:
        return {"path": path, "exists": exists, "free": None, "total": None}
    used = 0
    if exists:
        try:
            for root, _d, files in os.walk(path):
                used += sum(os.path.getsize(os.path.join(root, f)) for f in files)
        except OSError:
            pass
    return {"path": path, "exists": exists, "free": u.free, "total": u.total, "models_use": used}
LAST_ANSWER = {}          # provider -> time it last answered, for the dial
PULL = {"model": None, "status": "", "done": 0, "total": 0, "error": None, "finished": True}


def save_backup(b):
    """The helper that answers when the main one is busy, offline or out of credit."""
    pid = b.get("provider") or "builtin"
    if pid not in PROVIDERS:
        return {"ok": False, "message": "Unknown helper type."}
    p = PROVIDERS[pid]
    if p["where"] == "cloud":
        if b.get("consent") is not True:
            return {"ok": False, "message": f"Tick the box to accept what is sent to {p['name']} when it stands in."}
        if not settings()["has_key"].get(pid):
            return {"ok": False, "message": f"Save a key for {p['name']} first (pick it above, paste the key, Save), then choose it as the backup."}
    d = core._jload(_path("helper_brain.json"), {}) or {}
    d = d if isinstance(d, dict) else {}
    d["backup"] = {"provider": pid, "model": str(b.get("model") or p.get("model", ""))[:80].strip(), "consent": b.get("consent") is True}
    core._jdump(_path("helper_brain.json"), d)
    from . import perms
    perms.log("helper", p["where"] == "cloud", "Backup: " + p["name"], ("cloud: " + SENT) if p["where"] == "cloud" else "runs on this computer; nothing sent")
    return {"ok": True}


def ollama_url():
    s = settings()
    return (s["url"] if s["provider"] == "ollama" and s["url"] else PROVIDERS["ollama"]["url"]).rstrip("/")


def pull(name):
    """Start downloading one of SMALL_MODELS into Ollama on this computer. Only on the person's click."""
    if name not in {m["name"] for m in SMALL_MODELS} | {SECURITY_8B["name"]}:
        return {"ok": False, "message": "Only the listed small models can be downloaded from here."}
    if not PULL["finished"]:
        return {"ok": False, "message": f"Already downloading {PULL['model']}."}
    try:
        _get(ollama_url() + "/api/tags")
    except Exception:
        return {"ok": False, "message": "Ollama is not running on this computer. Install it from ollama.com, start it, then try again.",
                "need_ollama": True}
    m = next((x for x in SMALL_MODELS if x["name"] == name), SECURITY_8B)
    free = disk().get("free")
    if free is not None and free < m["bytes"] + 1_000_000_000:
        return {"ok": False, "message": f"Not enough room: {name} needs {m['size']} plus 1 GB spare, and the drive has "
                                        f"{free / 1e9:.1f} GB free. See 'Making more room' below."}
    PULL.update(model=name, status="starting", done=0, total=0, error=None, finished=False)
    import threading
    threading.Thread(target=_pull_run, args=(name,), daemon=True).start()
    from . import perms
    perms.log("download", True, name, "small helper model downloaded into Ollama on this computer")
    return {"ok": True}


def _pull_run(name):
    try:
        req = urllib.request.Request(_web_only(ollama_url()) + "/api/pull", data=json.dumps({"model": name, "stream": True}).encode(),
                                     headers={"Content-Type": "application/json"})
        with _open(req, 3600) as r:
            for line in r:
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if ev.get("error"):
                    PULL["error"] = str(ev["error"])[:200]
                    break
                PULL["status"] = str(ev.get("status", ""))[:80]
                if ev.get("total"):
                    PULL["total"], PULL["done"] = int(ev["total"]), int(ev.get("completed") or 0)
    except Exception as e:
        PULL["error"] = f"{type(e).__name__}: {e}"[:200]
    PULL["finished"] = True
    if not PULL["error"]:
        PULL["status"] = "success"

SYSTEM = "You are DeezAI's helper. Explain calmly and plainly to a non-technical person. Never suggest anything harmful."


def specialists():
    """DeezAI's three specialist helpers: whether they are switched on, which are built in Ollama, and from what."""
    from . import slmguide
    d = core._jload(_path("helper_specialists.json"), {}) if core.LOG_DIR else {}
    d = d if isinstance(d, dict) else {}
    try:
        have = [m["name"] for m in _get(ollama_url() + "/api/tags").get("models", [])]
    except Exception:
        have = None
    built = d.get("built") if isinstance(d.get("built"), dict) else {}
    out = []
    for area, sp in slmguide.SPECIALISTS.items():
        b = built.get(area) or {}
        there = have is not None and (sp["name"] in have or sp["name"] + ":latest" in have)
        out.append({"area": area, "name": sp["name"], "title": sp["title"], "built": there, "base": b.get("base", ""), "when": b.get("when", "")})
    try:
        ram = round(core.psutil.virtual_memory().total / 1e9, 1)
    except Exception:
        ram = None
    sec = dict(SECURITY_8B, have=bool(have) and SECURITY_8B["name"] in have, ram_ok=ram is None or ram >= SECURITY_8B["ram_gb"])
    return {"on": bool(d.get("on")), "ollama": have is not None, "list": out, "ram_gb": ram, "security_8b": sec,
            "bases": [m for m in (have or []) if not m.startswith("deezai-") and m != SECURITY_8B["name"]], "_built": built}


def build_specialists(base, areas=None):
    """Ask Ollama on this computer to make the three specialists from a model already downloaded. Only on the person's click."""
    from . import slmguide, perms
    sp = specialists()
    if not sp["ollama"]:
        return {"ok": False, "message": "Ollama is not running on this computer. Start it, then try again."}
    if base not in sp["bases"] and not (base == SECURITY_8B["name"] and sp["security_8b"]["have"]):
        return {"ok": False, "message": "Pick one of the models already downloaded in Ollama."}
    done, errs = [], []
    use = {}
    for area in (areas or list(slmguide.SPECIALISTS)):
        # a Rebuild keeps the Security helper on Cisco's model when that is downloaded
        use[area] = SECURITY_8B["name"] if (area == "security" and not areas and sp["security_8b"]["have"]) else base
    for area, frm in use.items():
        try:
            _post(ollama_url() + "/api/create", slmguide.create_body(area, frm), {}, timeout=300)
            done.append(area)
        except Exception as e:
            errs.append(f"{slmguide.SPECIALISTS[area]['name']}: {_err_detail(e)}")
    d = core._jload(_path("helper_specialists.json"), {}) or {}
    built = d.get("built") if isinstance(d.get("built"), dict) else {}
    for area in done:
        built[area] = {"base": use[area], "when": time.strftime("%Y-%m-%d %H:%M")}
    d.update(built=built, on=True if done else bool(d.get("on")))
    core._jdump(_path("helper_specialists.json"), d)
    perms.log("download", True, "DeezAI specialists", f"built in Ollama from {base}: {', '.join(done) or 'none'}")
    nice = lambda m: SECURITY_8B["short"] if m == SECURITY_8B["name"] else m
    return {"ok": not errs, "built": done, "message": ("Built " + ", ".join(f'{slmguide.SPECIALISTS[a]["name"]} from {nice(use[a])}' for a in done) + ". They are switched on."
                                                       if done and not errs else "; ".join(errs) or "Nothing was built.")}


def set_specialists(on):
    d = core._jload(_path("helper_specialists.json"), {}) or {}
    d["on"] = bool(on)
    core._jdump(_path("helper_specialists.json"), d)
    return {"ok": True}


def remove_specialists():
    from . import slmguide
    gone = []
    for sp in slmguide.SPECIALISTS.values():
        try:
            req = urllib.request.Request(_web_only(ollama_url() + "/api/delete"), data=json.dumps({"model": sp["name"]}).encode(),
                                         headers={"Content-Type": "application/json"}, method="DELETE")
            with _open(req, 30):
                gone.append(sp["name"])
        except Exception:
            pass
    core._jdump(_path("helper_specialists.json"), {"on": False, "built": {}})
    return {"ok": True, "removed": gone}


def _specialist_for(page):
    """The specialist model for this page, if they are on, built, and the helper uses Ollama."""
    if not page:
        return None
    s = settings()
    if s["provider"] != "ollama":
        return None
    sp = specialists()
    if not sp["on"]:
        return None
    from . import slmguide
    area = slmguide.area_for(page)
    hit = next((x for x in sp["list"] if x["area"] == area and x["built"]), None)
    return hit["name"] if hit else None


def clean_key(k):
    """A pasted key often brings a line break, a space, quotes or "Bearer " with it: any of these makes the provider refuse it."""
    k = re.sub(r"\s+", "", str(k or ""))
    k = k.strip("'\"`<>")
    return re.sub(r"^(?i:bearer)", "", k).strip("'\"`<>:=")


FIX = {   # what to do about each kind of failure, in plain words
    "refused": "Copy the key again from the provider's API keys page (the whole key, nothing else) and paste it here, then Save. "
               "Check your plan or credit is active there; a brand-new key can take a minute or two to start working.",
    "plan": "The key works, but the account has no plan or credit for the API yet. Mistral: a free chat plan is not enough; open "
            "admin.mistral.ai, Subscriptions, the API Plan tab, choose the free option and verify your phone (or Scale to pay as you go). Claude, OpenAI, Grok: add credit in Billing. "
            "Then press Test it again; you do not need a new key.",
    "429": "The provider says too many requests or no credit: wait a minute, or check your plan, limits and credit on its site.",
    "404": "The model name is not one this key can use: put the provider's default model back (Model name) and Save.",
    "reach": "DeezAI could not reach the provider over the internet. Check the connection; a firewall, school or work network, "
             "VPN, proxy or antivirus may block it. Try again on your home network.",
    "busy": "The provider is busy: try again in a minute.",
}


def fix_for(note):
    n = str(note or "")
    for k, words in (("reach", ("Could not reach", "timed out", "Timeout")), ("plan", ("402", "subscription", "no active plan")), ("refused", ("refused", "401", "403", "Unauthorized", "invalid")),
                     ("429", ("429", "too many", "credit")), ("404", ("not found", "404")), ("busy", ("busy", "503"))):
        if any(w.lower() in n.lower() for w in words):
            return FIX[k]
    return ""


def test_main():
    """Ask only the main helper, never the backup, so a failure shows its real reason."""
    s = settings()
    t0 = time.time()
    ans, who, note = _ask_one(s, s["provider"], s["model"], s["consent"],
                              "Reply with one short friendly sentence saying you are ready to help with DeezAI.", SYSTEM)
    note = (note or "").replace(" Built-in answer instead.", "")
    swap = MODEL_SWAP.pop(s["provider"], None)
    if ans is not None and swap and swap[0] == s["model"]:       # the chosen model name no longer works: keep the one that did
        d = core._jload(_path("helper_brain.json"), {}) or {}
        d["model"] = swap[1]
        core._jdump(_path("helper_brain.json"), d)
        note = f"{swap[0]} is not available to this key or plan, so DeezAI switched the model name to {swap[1]}."
    return {"ok": ans is not None, "answer": ans, "who": who, "note": note, "fix": fix_for(note) if note and ans is None else "",
            "seconds": round(time.time() - t0, 1), "backup": bool((s.get("backup") or {}).get("provider"))}


def _not_ready(s, pid, consent):
    """Why a helper cannot be asked right now, without asking it; None if nothing stops it."""
    p = PROVIDERS.get(pid) or PROVIDERS["builtin"]
    if pid == "builtin":
        return "built-in answers only"
    if p["where"] == "cloud":
        if not core.ONLINE:
            return "Online lookups are off"
        if not consent:
            return f"you have not agreed to send questions to {p['name']}"
        if not s["_keys"].get(pid):
            return f"no API key is saved for {p['name']}"
    return None


def who_answers(page=None):
    """Which AI will really answer on this page, and why: used to answer "who are you?" from the settings, not from a guess."""
    s = settings()
    spec = _specialist_for(page)
    main_p = PROVIDERS.get(s["provider"]) or PROVIDERS["builtin"]
    model = spec or s["model"]
    if s["provider"] == "ollama":
        model = ollama_model(model, s["url"])
    main = {"name": main_p["name"] + (f" · {model}" if model and s["provider"] != "builtin" else ""), "where": main_p["where"]}
    why = _not_ready(s, s["provider"], s["consent"])
    if not why:
        return {"answering": main, "main": main, "why": None, "backup": False}
    b = s.get("backup") or {}
    bp = PROVIDERS.get(b.get("provider") or "")
    if bp and b.get("provider") != "builtin" and not _not_ready(s, b["provider"], b.get("consent", False)):
        bm = ollama_model(b.get("model", ""), None) if b["provider"] == "ollama" else b.get("model", "")
        return {"answering": {"name": bp["name"] + (f" · {bm}" if bm else ""), "where": bp["where"]}, "main": main, "why": why, "backup": True}
    return {"answering": {"name": "DeezAI's built-in answers", "where": "local"}, "main": main, "why": why, "backup": False}


def ask(prompt, system=SYSTEM, page=None):
    """Returns (answer or None, who answered, error or None). The backup helper answers if the main one cannot.
    With the specialists switched on, the helper on each page is the specialist for that area."""
    s = settings()
    spec = _specialist_for(page)
    ans, who, note = _ask_one(s, s["provider"], spec or s["model"], s["consent"], prompt, system)
    if spec and ans is None:                                  # a specialist that fails falls back to the ordinary helper model
        ans, who, note = _ask_one(s, s["provider"], s["model"], s["consent"], prompt, system)
    b = s.get("backup") or {}
    bp = b.get("provider")
    useful = bp and bp != "builtin" and (bp != s["provider"] or (b.get("model") or "") != (s["model"] or ""))
    if ans is None and note and useful:
        a2, w2, n2 = _ask_one(s, b["provider"], b.get("model", ""), b.get("consent", False), prompt, system)
        if a2 is not None:
            return a2, w2 + " (backup)", "Main helper could not answer: " + note.split(". Built-in")[0] + ". The backup answered."
        return None, who, note.replace(" Built-in answer instead.", "") + f" Backup {w2} also failed: " + (n2 or "no answer").replace(" Built-in answer instead.", "") + " Built-in answer instead."
    return ans, who, note


def _ask_one(s, pid, model, consent, prompt, system):
    p = PROVIDERS.get(pid) or PROVIDERS["builtin"]
    url = s["url"] if pid == s["provider"] and s["url"] else p.get("url", "")
    if pid == "builtin":
        return None, p["name"], None
    if p["where"] == "cloud":
        if not core.ONLINE:
            return None, p["name"], "Online lookups are off, so the cloud helper was not asked. Built-in answer instead."
        if not consent:
            return None, p["name"], "Cloud helper chosen but not agreed to. Built-in answer instead."
        key = s["_keys"].get(pid)
        if not key:
            return None, p["name"], f"No API key saved for {p['name']}. Built-in answer instead."
    if pid == "ollama":
        model = ollama_model(model, url)
    who = f"{p['name']} · {model}" if model else p["name"]
    prompt = prompt.replace("{DZ_WHO}", f"{who}, {'running on this computer' if p['where'] == 'local' else 'a cloud AI'}")
    try:
        if pid == "ollama":
            d = _post(url.rstrip("/") + "/api/generate", {"model": model or "llama3.2", "prompt": system + "\n\n" + prompt, "stream": False}, {},
                      timeout=180)                    # a model on this computer may need time to load, above all an 8B one without a graphics card
            ans = d.get("response", "")
        elif pid in ("lmstudio", "openai", "grok", "mistral"):
            base = {"lmstudio": url.rstrip("/") + "/v1", "openai": "https://api.openai.com/v1", "grok": "https://api.x.ai/v1",
                    "mistral": "https://api.mistral.ai/v1"}[pid]
            hdr = {} if pid == "lmstudio" else {"Authorization": "Bearer " + s["_keys"][pid]}
            body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]}
            if model:
                body["model"] = model
            try:
                d = _post(base + "/chat/completions", body, hdr)
            except urllib.error.HTTPError as e:
                # a retired or misspelt model name (400/404), or one the free plan does not include (402):
                # ask the provider which chat models this key can see, and try a few, smallest first
                if pid == "lmstudio" or e.code not in (400, 402, 404):
                    raise
                tried, d, last = {model}, None, e
                for _ in range(4 if e.code == 402 else 1):
                    alt = _openai_pick(base, hdr, tried)
                    if not alt:
                        break
                    tried.add(alt)
                    body["model"] = alt
                    try:
                        d = _post(base + "/chat/completions", body, hdr)
                        break
                    except urllib.error.HTTPError as e2:
                        last = e2
                        if e2.code not in (400, 402, 404):
                            raise
                if d is None:
                    raise last
                who = f"{p['name']} · {alt}"
                MODEL_SWAP[pid] = (model, alt)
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
        msg = {401: "the API key was refused", 402: "your account has no active plan or credit for the API", 403: "access was refused (check the key and that the API is enabled)", 404: "that model name was not found",
               429: "the provider says too many requests or no credit",
               503: "the provider is busy right now; try again in a minute"}.get(e.code, f"error {e.code}")
        detail = _err_detail(e)
        if detail and ("API key" in detail or "API_KEY" in detail):
            msg = "the API key was refused"
        return None, who, f"{p['name']} did not answer: {msg}" + (f" ({detail})" if detail else "") + ". Built-in answer instead."
    except Exception as e:
        where = "is it running?" if p["where"] == "local" else "check the internet connection."
        why = str(getattr(e, "reason", "") or e)
        why = re.sub(r"(AIza|sk-|xai-)[\w-]{8,}", "[key]", why)[:140]
        if "CERTIFICATE_VERIFY_FAILED" in why:
            why = "the secure connection was not trusted: a work, school or antivirus filter may be checking secure connections"
        elif "timed out" in why.lower():
            why = "it took too long to answer"
        elif "getaddrinfo" in why or "Name or service not known" in why or "nodename" in why:
            why = "the address could not be found: no internet, or DNS is blocked"
        return None, who, f"Could not reach {p['name']} ({why or type(e).__name__}); {where} Built-in answer instead."
    ans = (ans or "").strip()[:4000]
    if ans:
        LAST_ANSWER[pid] = time.time()
    from .helper import HELPER_TOKENS
    HELPER_TOKENS["prompt"] += len(prompt) // 4
    HELPER_TOKENS["answer"] += len(ans) // 4
    return (ans or None), who, None


def in_use():
    """The helper's chosen AI (and backup), as entries for the AI-on-this-device dial."""
    s = settings()
    out = []
    for role, pid, model in (("helper", s["provider"], s["model"]), ("backup", (s.get("backup") or {}).get("provider"), (s.get("backup") or {}).get("model"))):
        if not pid or pid == "builtin" or pid not in PROVIDERS:
            continue
        p = PROVIDERS[pid]
        if p["where"] == "local":          # local servers already appear on the dial as programs
            continue
        recent = time.time() - LAST_ANSWER.get(pid, 0) < 120
        out.append({"name": f"{p['name']} (DeezAI {'helper' if role == 'helper' else 'backup helper'})", "kind": "cloud-helper",
                    "state": "active" if recent else "sleeping", "where": f"Cloud · model {model or p.get('model', '')} · asked only when you use Ask the helper"
                    + ("" if core.ONLINE else " · online lookups are off, so it is not being asked"),
                    "explain": f"The AI that answers DeezAI's helper questions. It runs on {p['name'].split(' (')[0]}'s servers, not on this computer. "
                               "Only what is listed in the helper's brain card is sent."})
    used = {e["name"].split(" (DeezAI")[0] for e in out}
    for pid, has in s["has_key"].items():
        p = PROVIDERS.get(pid)
        if has and p and p["where"] == "cloud" and p["name"] not in used:
            out.append({"name": f"{p['name']} (key saved)", "kind": "cloud-helper", "state": "installed",
                        "where": "Cloud · your API key is saved in DeezAI · not asked unless you choose it as the helper or backup",
                        "explain": f"A cloud AI you have connected to DeezAI with your own key. It runs on {p['name'].split(' (')[0]}'s servers."})
    return out
