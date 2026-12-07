# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""AI inside other apps: editor extensions, browser extensions, and everyday apps with built-in AI (read-only).

Limits, said plainly in the findings: AI built into an app (e.g. Meta AI in WhatsApp) shares the app's
encrypted traffic, so DeezAI can see the app and its AI feature, not whether the AI is being used right now.
"""
import glob
import json
import os
import platform
import re

from .core import psutil
from .core import add, header

HOME = os.path.expanduser("~")

EDITOR_EXT = {  # extension id prefix -> label
    "github.copilot-chat": "GitHub Copilot Chat", "github.copilot": "GitHub Copilot", "anthropic.claude-code": "Claude Code",
    "saoudrizwan.claude-dev": "Cline (AI agent)", "rooveterinaryinc.roo-cline": "Roo Code (AI agent)", "continue.continue": "Continue",
    "codeium.codeium": "Codeium / Windsurf", "tabnine.tabnine-vscode": "Tabnine", "amazonwebservices.amazon-q-vscode": "Amazon Q",
    "google.geminicodeassist": "Gemini Code Assist", "sourcegraph.cody-ai": "Cody", "openai.chatgpt": "ChatGPT / Codex",
    "ms-toolsai.vscode-ai": "Azure AI", "kilocode.kilo-code": "Kilo Code (AI agent)", "supermaven.supermaven": "Supermaven",
}
JETBRAINS_PLUGINS = {"ml-llm": "JetBrains AI Assistant", "fullline": "JetBrains full-line AI completion", "github-copilot": "GitHub Copilot",
                     "codeium": "Codeium", "tabnine": "Tabnine", "junie": "JetBrains Junie (AI agent)", "amazon-q": "Amazon Q"}
BROWSER_AI_WORDS = ["chatgpt", "claude", "gemini", "copilot", "perplexity", "grammarly", "monica", "sider", "maxai", "harpa",
                    "merlin", "wiseone", "compose ai", "ai assistant", "gpt", "llm", "ai agent", "ai writer", "ai summar"]
APPS_WITH_AI = {  # process name (lower, without .exe) -> (app, built-in AI, what it can see)
    "whatsapp": ("WhatsApp", "Meta AI", "chats you share with Meta AI"), "whatsapp.root": ("WhatsApp", "Meta AI", "chats you share with Meta AI"),
    "messenger": ("Messenger", "Meta AI", "chats you share with Meta AI"), "facebook": ("Facebook", "Meta AI", "posts and chats you share with Meta AI"),
    "instagram": ("Instagram", "Meta AI", "chats you share with Meta AI"),
    "winword": ("Word", "Microsoft 365 Copilot", "the open document"), "excel": ("Excel", "Microsoft 365 Copilot", "the open workbook"),
    "powerpnt": ("PowerPoint", "Microsoft 365 Copilot", "the open presentation"), "outlook": ("Outlook", "Microsoft 365 Copilot", "your e-mail"),
    "olk": ("Outlook (new)", "Microsoft 365 Copilot", "your e-mail"), "ms-teams": ("Microsoft Teams", "Copilot in Teams", "meetings, chats and transcripts"),
    "teams": ("Microsoft Teams", "Copilot in Teams", "meetings, chats and transcripts"), "msedge": ("Microsoft Edge", "Copilot sidebar", "the page you are viewing"),
    "chrome": ("Google Chrome", "Gemini in Chrome", "the page you are viewing"), "slack": ("Slack", "Slack AI", "channels and messages"),
    "zoom": ("Zoom", "Zoom AI Companion", "meetings and transcripts"), "notion": ("Notion", "Notion AI", "your pages"),
    "acrobat": ("Adobe Acrobat", "AI Assistant", "the open PDF"), "acrord32": ("Adobe Acrobat Reader", "AI Assistant", "the open PDF"),
    "grammarly": ("Grammarly", "Grammarly AI", "what you type in other apps"), "code": ("VS Code", "AI extensions (see below)", "your code"),
    "snapchat": ("Snapchat", "My AI", "chats with My AI"), "discord": ("Discord", "AI apps and bots", "servers you join"),
    "photoshop": ("Photoshop", "Adobe Firefly", "the open image"), "spotify": ("Spotify", "AI DJ", "your listening"),
}


def _editor_dirs():
    if platform.system() == "Windows":
        roots = [os.environ.get("USERPROFILE", HOME)]
    else:
        roots = [HOME]
    out = []
    for r in roots:
        for d in (".vscode", ".vscode-insiders", ".cursor", ".windsurf", ".vscode-oss", ".vscode-server"):
            p = os.path.join(r, d, "extensions")
            if os.path.isdir(p):
                out.append((d.strip(".").replace("-oss", " (OSS)"), p))
    return out


def editor_extensions():
    found = []
    for editor, path in _editor_dirs():
        try:
            names = os.listdir(path)
        except OSError:
            continue
        for n in names:
            low = n.lower()
            for prefix, label in EDITOR_EXT.items():
                if low.startswith(prefix):
                    found.append({"where": editor.title(), "ai": label, "id": n, "kind": "coding-agent"})
                    break
    jb_roots = [os.path.join(HOME, ".local", "share", "JetBrains"), os.path.join(HOME, "Library", "Application Support", "JetBrains"),
                os.path.join(os.environ.get("APPDATA", ""), "JetBrains")]
    for root in jb_roots:
        for plug in glob.glob(os.path.join(root, "*", "plugins", "*"))[:2000] + glob.glob(os.path.join(root, "*", "*"))[:2000]:
            low = os.path.basename(plug).lower()
            for key, label in JETBRAINS_PLUGINS.items():
                if key in low:
                    found.append({"where": "JetBrains " + os.path.basename(os.path.dirname(os.path.dirname(plug))), "ai": label,
                                  "id": os.path.basename(plug), "kind": "coding-agent"})
                    break
    return _dedupe(found)


def _browser_ext_dirs():
    sysname = platform.system()
    if sysname == "Windows":
        la = os.environ.get("LOCALAPPDATA", "")
        bases = {"Chrome": os.path.join(la, "Google", "Chrome", "User Data"), "Edge": os.path.join(la, "Microsoft", "Edge", "User Data"),
                 "Brave": os.path.join(la, "BraveSoftware", "Brave-Browser", "User Data")}
    elif sysname == "Darwin":
        s = os.path.join(HOME, "Library", "Application Support")
        bases = {"Chrome": os.path.join(s, "Google", "Chrome"), "Edge": os.path.join(s, "Microsoft Edge"),
                 "Brave": os.path.join(s, "BraveSoftware", "Brave-Browser")}
    else:
        c = os.path.join(HOME, ".config")
        bases = {"Chrome": os.path.join(c, "google-chrome"), "Chromium": os.path.join(c, "chromium"),
                 "Edge": os.path.join(c, "microsoft-edge"), "Brave": os.path.join(c, "BraveSoftware", "Brave-Browser")}
    for browser, base in bases.items():
        for prof in glob.glob(os.path.join(base, "*", "Extensions"))[:20]:
            yield browser, prof


def _manifest_name(ext_dir):
    for ver in sorted(glob.glob(os.path.join(ext_dir, "*")))[-1:]:
        try:
            m = json.load(open(os.path.join(ver, "manifest.json"), encoding="utf-8-sig"))
        except (OSError, ValueError):
            return None
        name = str(m.get("name", ""))
        mm = re.match(r"__MSG_(\w+)__", name)
        if mm:
            loc = m.get("default_locale", "en")
            try:
                msgs = json.load(open(os.path.join(ver, "_locales", loc, "messages.json"), encoding="utf-8-sig"))
                name = next((v.get("message", "") for k, v in msgs.items() if k.lower() == mm.group(1).lower()), name)
            except (OSError, ValueError):
                pass
        return {"name": name[:80], "perms": [p for p in (m.get("permissions", []) + m.get("host_permissions", []))
                                            if isinstance(p, str)][:30]}
    return None


def browser_extensions():
    found = []
    for browser, ext_root in _browser_ext_dirs():
        try:
            ids = os.listdir(ext_root)[:500]
        except OSError:
            continue
        for ext_id in ids:
            info = _manifest_name(os.path.join(ext_root, ext_id))
            if not info:
                continue
            low = info["name"].lower()
            if any(w in low for w in BROWSER_AI_WORDS):
                reads_all = any(p in ("<all_urls>", "*://*/*", "http://*/*", "https://*/*", "tabs") for p in info["perms"])
                found.append({"where": browser, "ai": info["name"], "id": ext_id, "kind": "assistant",
                              "reads_all_pages": reads_all})
    return _dedupe(found)


def apps_with_ai():
    found = {}
    for p in psutil.process_iter(["name"]):
        try:
            n = (p.info["name"] or "").lower()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        n = n[:-4] if n.endswith(".exe") else n
        if n in APPS_WITH_AI and n not in found:
            app, ai, sees = APPS_WITH_AI[n]
            found[n] = {"app": app, "ai": ai, "sees": sees}
    return list(found.values())


def _dedupe(items):
    seen, out = set(), []
    for i in items:
        k = (i["where"], i["ai"])
        if k not in seen:
            seen.add(k)
            out.append(i)
    return out


def check_inapp():
    header("10. AI inside your apps")
    eds, brs, apps = editor_extensions(), browser_extensions(), apps_with_ai()
    for e in eds:
        add("inapp", "MEDIUM", f"{e['ai']} in {e['where']}", f"editor extension {e['id']}; can read the projects you open and may run commands")
    for b in brs:
        add("inapp", "MEDIUM" if b["reads_all_pages"] else "LOW", f"AI browser extension: {b['ai']} ({b['where']})",
            ("can read every page you visit" if b["reads_all_pages"] else "limited to some sites") + f"; id {b['id']}")
    for a in apps:
        add("inapp", "LOW", f"{a['app']} is running with built-in {a['ai']}",
            f"its AI can see {a['sees']}; DeezAI cannot tell when you are using the AI inside the app")
    if not (eds or brs or apps):
        print("  No AI found inside editors, browsers or everyday apps.")
    return {"editors": eds, "browsers": brs, "apps": apps}


_CPU = {}


def apps_in_use(threshold=0.3):
    """Apps with built-in AI that used CPU since the last call (a sign they are in use, not just open)."""
    out, seen = [], set()
    for p in psutil.process_iter(["pid", "name"]):
        try:
            n = (p.info["name"] or "").lower()
            n = n[:-4] if n.endswith(".exe") else n
            if n not in APPS_WITH_AI:
                continue
            t = sum(p.cpu_times()[:2])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        prev = _CPU.get(p.info["pid"])
        _CPU[p.info["pid"]] = t
        seen.add(p.info["pid"])
        if prev is not None and t - prev >= threshold:
            out.append(APPS_WITH_AI[n][0])
    for pid in [k for k in _CPU if k not in seen]:     # bounded: forget processes that ended
        _CPU.pop(pid, None)
    return sorted(set(out))
