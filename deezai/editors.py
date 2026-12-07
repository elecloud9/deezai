# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Code editors and AI agent managers on this computer: what is installed or running, what kind it is,
which AI features or extensions it has, and where to get it or learn more (read-only).

Nothing is opened or changed. Links point to each project's own site.
"""
import glob
import os
import platform
import shutil
import socket

from .core import psutil

HOME = os.path.expanduser("~")
WIN = platform.system() == "Windows"
LA = os.environ.get("LOCALAPPDATA", "")
PF = [os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")]

# kind: ai-editor | code-editor | ide | terminal | text | notebook | web
EDITORS = [
    {"id": "vscode", "name": "Visual Studio Code", "kind": "code-editor", "ai": "GitHub Copilot built in; AI extensions", "url": "https://code.visualstudio.com",
     "open": "vscode://", "cmd": ["code"], "proc": ["code", "code.exe"], "paths": [f"{LA}\\Programs\\Microsoft VS Code\\Code.exe", "/usr/share/code/code", "/snap/bin/code"]},
    {"id": "vscodium", "name": "VSCodium", "kind": "code-editor", "ai": "AI only through extensions you add", "url": "https://vscodium.com",
     "cmd": ["codium"], "proc": ["codium", "vscodium.exe"], "paths": [f"{LA}\\Programs\\VSCodium\\VSCodium.exe", "/usr/share/codium/codium"]},
    {"id": "cursor", "name": "Cursor", "kind": "ai-editor", "ai": "AI agent can edit files and run commands", "url": "https://cursor.com",
     "open": "cursor://", "cmd": ["cursor"], "proc": ["cursor", "cursor.exe"], "paths": [f"{LA}\\Programs\\cursor\\Cursor.exe", "/opt/Cursor", "/usr/share/cursor"]},
    {"id": "windsurf", "name": "Windsurf", "kind": "ai-editor", "ai": "AI agent (Cascade) can edit files and run commands", "url": "https://windsurf.com",
     "open": "windsurf://", "cmd": ["windsurf"], "proc": ["windsurf", "windsurf.exe"], "paths": [f"{LA}\\Programs\\Windsurf\\Windsurf.exe", "/usr/share/windsurf"]},
    {"id": "zed", "name": "Zed", "kind": "code-editor", "ai": "Built-in AI assistant and agent panel", "url": "https://zed.dev",
     "cmd": ["zed", "zeditor"], "proc": ["zed", "zed-editor", "zed.exe"], "paths": [f"{HOME}/.local/zed.app", f"{LA}\\Programs\\Zed\\Zed.exe"]},
    {"id": "kiro", "name": "Kiro (AWS)", "kind": "ai-editor", "ai": "Spec-driven AI agent", "url": "https://kiro.dev",
     "cmd": ["kiro"], "proc": ["kiro", "kiro.exe"], "paths": [f"{LA}\\Programs\\Kiro\\Kiro.exe", "/usr/share/kiro"]},
    {"id": "antigravity", "name": "Google Antigravity", "kind": "ai-editor", "ai": "Agents that plan, code and use a browser", "url": "https://antigravity.google",
     "cmd": ["antigravity"], "proc": ["antigravity", "antigravity.exe"], "paths": [f"{LA}\\Programs\\Antigravity\\Antigravity.exe", "/usr/share/antigravity"]},
    {"id": "sublime", "name": "Sublime Text", "kind": "code-editor", "ai": "None built in", "url": "https://www.sublimetext.com",
     "cmd": ["subl"], "proc": ["sublime_text", "sublime_text.exe"], "paths": [f"{PF[0]}\\Sublime Text\\sublime_text.exe", "/opt/sublime_text"]},
    {"id": "notepadpp", "name": "Notepad++", "kind": "code-editor", "ai": "None built in", "url": "https://notepad-plus-plus.org",
     "proc": ["notepad++.exe"], "paths": [f"{PF[0]}\\Notepad++\\notepad++.exe", f"{PF[1]}\\Notepad++\\notepad++.exe"]},
    {"id": "jetbrains", "name": "JetBrains IDEs (IntelliJ, PyCharm, WebStorm …)", "kind": "ide", "ai": "JetBrains AI Assistant and Junie agent (optional)",
     "url": "https://www.jetbrains.com", "cmd": ["idea", "pycharm", "webstorm", "clion", "goland", "rider"],
     "proc": ["idea", "idea64.exe", "pycharm", "pycharm64.exe", "webstorm", "webstorm64.exe", "clion", "goland", "rider", "rider64.exe"],
     "paths": [f"{PF[0]}\\JetBrains", f"{HOME}/.local/share/JetBrains/Toolbox", "/opt/jetbrains"]},
    {"id": "vs", "name": "Visual Studio", "kind": "ide", "ai": "GitHub Copilot built in", "url": "https://visualstudio.microsoft.com",
     "proc": ["devenv.exe"], "paths": [f"{PF[0]}\\Microsoft Visual Studio"]},
    {"id": "androidstudio", "name": "Android Studio", "kind": "ide", "ai": "Gemini in Android Studio", "url": "https://developer.android.com/studio",
     "cmd": ["studio", "android-studio"], "proc": ["studio64.exe", "studio"], "paths": [f"{PF[0]}\\Android\\Android Studio", "/opt/android-studio", "/snap/bin/android-studio"]},
    {"id": "eclipse", "name": "Eclipse", "kind": "ide", "ai": "AI through plug-ins", "url": "https://eclipseide.org", "cmd": ["eclipse"], "proc": ["eclipse", "eclipse.exe"], "paths": []},
    {"id": "jupyter", "name": "Jupyter (Lab / Notebook)", "kind": "notebook", "ai": "Jupyter AI extension (optional)", "url": "https://jupyter.org",
     "cmd": ["jupyter", "jupyter-lab"], "proc": ["jupyter-lab", "jupyter-notebook"], "paths": []},
    {"id": "neovim", "name": "Neovim", "kind": "terminal", "ai": "AI through plug-ins", "url": "https://neovim.io", "cmd": ["nvim"], "proc": ["nvim", "nvim.exe"], "paths": []},
    {"id": "vim", "name": "Vim", "kind": "terminal", "ai": "AI through plug-ins", "url": "https://www.vim.org", "cmd": ["vim"], "proc": ["vim", "vim.exe"], "paths": []},
    {"id": "emacs", "name": "Emacs", "kind": "terminal", "ai": "AI through packages (e.g. gptel)", "url": "https://www.gnu.org/software/emacs/", "cmd": ["emacs"], "proc": ["emacs", "emacs.exe"], "paths": []},
    {"id": "helix", "name": "Helix", "kind": "terminal", "ai": "None built in", "url": "https://helix-editor.com", "cmd": ["hx", "helix"], "proc": ["hx", "helix"], "paths": []},
    {"id": "nano", "name": "nano", "kind": "terminal", "ai": "None", "url": "https://www.nano-editor.org", "cmd": ["nano"], "proc": ["nano"], "paths": []},
    {"id": "notepad", "name": "Notepad (Windows)", "kind": "text", "ai": "Copilot rewrite/summarise in recent Windows 11 builds", "url": "https://apps.microsoft.com/detail/9msmlrh6lzf3",
     "proc": ["notepad.exe"], "paths": [r"C:\Windows\System32\notepad.exe"], "win": True},
    {"id": "xed", "name": "Xed (Linux Mint text editor)", "kind": "text", "ai": "None", "url": "https://github.com/linuxmint/xed", "cmd": ["xed"], "proc": ["xed"], "paths": []},
    {"id": "gedit", "name": "Text Editor / gedit (GNOME)", "kind": "text", "ai": "None", "url": "https://apps.gnome.org/TextEditor/",
     "cmd": ["gnome-text-editor", "gedit"], "proc": ["gnome-text-editor", "gedit"], "paths": []},
    {"id": "kate", "name": "Kate (KDE)", "kind": "code-editor", "ai": "None built in", "url": "https://kate-editor.org", "cmd": ["kate"], "proc": ["kate"], "paths": []},
    {"id": "mousepad", "name": "Mousepad (Xfce)", "kind": "text", "ai": "None", "url": "https://docs.xfce.org/apps/mousepad/start", "cmd": ["mousepad"], "proc": ["mousepad"], "paths": []},
]
WEB_EDITORS = [
    {"name": "vscode.dev", "url": "https://vscode.dev", "what": "VS Code in your browser. Nothing to install; opens files from your computer only when you choose them."},
    {"name": "github.dev", "url": "https://github.dev", "what": "VS Code for a GitHub repository: press . on any repo page."},
]
KINDS = {"ai-editor": "AI-first editor", "code-editor": "Code editor", "ide": "IDE (full development suite)", "terminal": "Terminal editor",
         "text": "Plain text editor", "notebook": "Notebook", "web": "Web editor"}

# Agent managers: tools that run, schedule or coordinate many AI agents.
MANAGERS = [
    {"id": "paperclip", "name": "Paperclip", "kind": "Agent company / orchestrator", "url": "https://github.com/paperclipai/paperclip",
     "what": "Open-source Node.js server and dashboard that runs a team of AI agents with goals, budgets, org charts and tickets.",
     "watch": "Agents get API keys and budgets and keep working on a heartbeat. Check budgets, and which tools each agent may use.",
     "cmd": ["paperclipai"], "sig": ["paperclipai"]},
    {"id": "n8n", "name": "n8n", "kind": "Workflow automation with AI agent nodes", "url": "https://n8n.io",
     "what": "Visual workflows that connect apps and AI models. Often self-hosted on a VPS; listens on port 5678 by default.",
     "watch": "Workflows can act on email, files and accounts. Keep port 5678 off the internet (put it behind a proxy with HTTPS and a login).",
     "cmd": ["n8n"], "sig": ["n8n"], "port": 5678},
    {"id": "openclaw", "name": "OpenClaw (was Clawdbot / Moltbot)", "kind": "Personal autonomous agent", "url": "https://openclaw.ai",
     "what": "Self-hosted agent that connects a chosen AI model to your apps, files and messages and acts on them.",
     "watch": "Security researchers warn about broad permissions and prompt injection. Give it the fewest accounts and files you can.",
     "cmd": ["openclaw"], "sig": ["openclaw", "clawdbot", "moltbot"]},
    {"id": "lifeos", "name": "LifeOS", "kind": "Personal AI 'life operating system'", "url": "https://github.com/danielmiessler/LifeOS",
     "what": "A harness installed into your coding agent (Claude Code, Codex, Cursor …) that keeps context about you, your goals and routines. Several projects share the name.",
     "watch": "It stores a lot of personal context. Keep it on an encrypted drive and check what it sends to AI services.",
     "cmd": ["lifeos"], "sig": ["lifeos"]},
    {"id": "tmux", "name": "Multiple panes and windows (tmux-based)", "kind": "Parallel agents in terminal panes", "url": "https://github.com/tmux/tmux/wiki",
     "what": "Tools such as dmux, ccmux, tmux-ide, workmux, Claude Squad and git-paw run several coding agents side by side, each in its own pane and git worktree.",
     "watch": "Each pane is a separate agent with your permissions. Avoid 'skip permissions' or 'yolo' modes unless the pane runs in a sandbox.",
     "cmd": ["tmux", "dmux", "ccmux", "tmux-ide", "workmux", "claude-squad", "git-paw"], "sig": ["dmux", "ccmux", "tmux-ide", "workmux", "claude-squad", "git-paw", "tumuxi", "tenex"]},
    {"id": "flowise", "name": "Flowise / Langflow / Dify", "kind": "Visual AI app builders", "url": "https://flowiseai.com",
     "what": "Drag-and-drop builders for chatbots and agents; usually run as a local web server or on a VPS.",
     "watch": "Each publishes a web page and an API. Protect them with a login before exposing them.",
     "cmd": ["flowise", "langflow"], "sig": ["flowise", "langflow", "dify"]},
    {"id": "vps", "name": "Your own server (VPS)", "kind": "Where agent managers often run", "url": "https://docs.n8n.io/hosting/",
     "what": "Many people run n8n, OpenClaw or Paperclip on a rented virtual private server so it works 24/7.",
     "watch": "A VPS is on the internet: use SSH keys, a firewall, HTTPS, and never leave admin ports (5678, 3000, 8080) open. DeezAI can watch it too if you install it there.",
     "cmd": [], "sig": []},
]


def _running():
    names, cmds = set(), []
    for p in psutil.process_iter(["name", "cmdline"]):
        try:
            names.add((p.info["name"] or "").lower())
            cmds.append(" ".join(p.info["cmdline"] or []).lower())
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return names, cmds


def _port_open(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return True
    except OSError:
        return False


def report():
    names, cmds = _running()
    try:
        from .inapp import editor_extensions
        exts = editor_extensions()
    except Exception:  # extension folders vary a lot; the page still works without them
        exts = []
    out = []
    for e in EDITORS:
        if e.get("win") and not WIN:
            continue
        found = [c for c in e.get("cmd", []) if shutil.which(c)] + [p for p in e.get("paths", []) if p and (os.path.exists(p) or glob.glob(p))]
        running = any(p in names for p in e.get("proc", []))
        ai_ext = sorted({x.get("ai") or x.get("label") or "" for x in exts if e["name"].split()[0].lower() in str(x.get("where", "")).lower()} - {""})
        out.append({"id": e["id"], "name": e["name"], "kind": e["kind"], "kind_label": KINDS[e["kind"]], "ai": e["ai"], "url": e["url"],
                    "open": e.get("open"), "installed": bool(found) or running, "running": running, "ai_extensions": ai_ext})
    mgrs = []
    for m in MANAGERS:
        cli = [c for c in m["cmd"] if shutil.which(c)]
        run = [s for s in m["sig"] if any(s in c for c in cmds)]
        port = m.get("port")
        mgrs.append({k: m[k] for k in ("id", "name", "kind", "url", "what", "watch")} |
                    {"installed": bool(cli), "running": bool(run), "port": port, "port_open": _port_open(port) if port else None,
                     "found": sorted(set(cli + run))})
    return {"editors": out, "web": WEB_EDITORS, "managers": mgrs, "kinds": KINDS}
