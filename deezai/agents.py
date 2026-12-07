# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""AI programs on this device: running, installed, their state, the owner's choices, local models."""
import datetime as dt
import os
import platform
import time
from .core import psutil

from . import core
from .core import LEVEL_WORDS, RISK, _jdump, _jload, add, col, header, now
from .helper import EXPLAIN
from .holding import hold
from .online import load_whoiswho
from .signatures import match_signature


def scan_processes():
    header("1. AI software running on this device")
    me = os.getpid()
    ai_pids = {}
    for p in psutil.process_iter(["pid", "name", "exe", "cmdline", "username", "create_time"]):
        try:
            if p.info["pid"] == me:
                continue
            cmd = " ".join(p.info["cmdline"] or [])
            text = f"{p.info['name'] or ''} {p.info['exe'] or ''} {cmd}".lower()
            hits = match_signature(text)
            if not hits:
                continue
            # pick the riskiest match
            label, cat = sorted(hits, key=lambda h: ["HIGH", "MEDIUM", "LOW"].index(RISK[h[1]]))[0]
            ai_pids[p.info["pid"]] = label
            started = dt.datetime.fromtimestamp(p.info["create_time"]).strftime("%H:%M %d-%b")
            if cat == "recon":
                hold("local", label, "a network scanning or hacking tool is running",
                     f"PID {p.info['pid']} {p.info['exe'] or p.info['name']}", pids=[p.info["pid"]])
            add("processes", RISK[cat], f"{label}  ({cat})",
                f"PID {p.info['pid']}  user={p.info['username']}  started {started}  "
                f"exe={p.info['exe'] or p.info['name']}")
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    if not ai_pids:
        print("  " + col("No known AI software found running.", "OK"))
    return ai_pids


# --------------------------------------------------------------------------
# Agent states: Active / Sleeping / In stasis, plus the person's choices
# (Allow = quiet; Hold back for now = alert the moment it wakes). Read-only:
# DeezAI never pauses, resumes or stops anything itself.
# --------------------------------------------------------------------------
def choices_path():
    return os.path.join(core.LOG_DIR or ".", "choices.json")


def load_choices():
    return _jload(choices_path(), {})


def save_choice(name, choice):
    c = load_choices()
    if choice in ("allow", "hold"):
        c[name] = {"choice": choice, "time": now()}
    else:
        c.pop(name, None)
    _jdump(choices_path(), c)
    return c


def agent_states(sample=0.6):
    """Every AI program now, with state: active (using CPU), sleeping (idle,
    waiting to wake), stasis (suspended/frozen by the system or a debugger)."""
    procs = []
    for p in psutil.process_iter(["pid", "name", "exe", "cmdline", "username", "create_time"]):
        try:
            if p.info["pid"] == os.getpid():
                continue
            text = f"{p.info['name'] or ''} {p.info['exe'] or ''} {' '.join(p.info['cmdline'] or [])}".lower()
            hits = match_signature(text)
            if hits:
                label, cat = sorted(hits, key=lambda h: ["HIGH", "MEDIUM", "LOW"].index(RISK[h[1]]))[0]
                p.cpu_percent(None)
                procs.append((p, label, cat))
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            pass
    time.sleep(sample)
    agents = {}
    for p, label, cat in procs:
        try:
            status = p.status()
            cpu = p.cpu_percent(None)
            state = ("stasis" if status in (psutil.STATUS_STOPPED, getattr(psutil, "STATUS_TRACING_STOP", "x"))
                     else "active" if cpu >= 1.0 else "sleeping")
            a = agents.setdefault(label, {"name": label, "kind": cat, "level": LEVEL_WORDS[RISK[cat]],
                                          "state": "sleeping", "pids": [], "cpu": 0.0,
                                          "since": dt.datetime.fromtimestamp(p.info["create_time"]).strftime("%H:%M %d %b"),
                                          "user": p.info["username"]})
            a["pids"].append(p.pid)
            a["cpu"] = round(a["cpu"] + cpu, 1)
            rank = {"active": 2, "stasis": 1, "sleeping": 0}
            if rank[state] > rank[a["state"]]:
                a["state"] = state
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    ch = load_choices()
    from .codetype import for_pid
    for a in agents.values():
        kinds = [for_pid(pid) for pid in a["pids"][:6]]
        known = [k for k in kinds if k[0] != "Unknown"]
        main = [k for k in known if k[0] != "Shell script"] or known
        best = max(main, key=main.count) if main else ("Unknown", "")
        a["code"] = best[0]
        a["code_detail"] = best[1]
        a["choice"] = ch.get(a["name"], {}).get("choice")
        a["explain"] = EXPLAIN.get(a["kind"], "")
    return sorted(agents.values(), key=lambda a: ({"active": 0, "sleeping": 1, "stasis": 2}[a["state"]], a["name"]))


_last_states = {}


def check_held_back(agents):
    """Alert when an agent the person held back wakes up or resumes."""
    for a in agents:
        prev = _last_states.get(a["name"])
        if a["choice"] == "hold" and a["state"] == "active" and prev in (None, "sleeping", "stasis"):
            add("agents", "HIGH", f"Held-back agent is now active: {a['name']}",
                f"was {prev or 'not seen'}; PIDs {a['pids'][:5]}  - you chose 'Hold back for now'")
            hold("local", a["name"], "a held-back agent woke up", f"state {prev or 'new'} -> active", pids=a["pids"])
        if a["kind"] == "recon":
            hold("local", a["name"], "a network scanning or hacking tool is running", f"kind=recon", pids=a["pids"])
        _last_states[a["name"]] = a["state"]


def proc_name(pid):
    try:
        return psutil.Process(pid).name()
    except Exception:
        return "?"


def get_connections():
    try:
        return psutil.net_connections(kind="inet")
    except psutil.AccessDenied:
        # macOS without sudo: fall back to per-process
        conns = []
        for p in psutil.process_iter():
            try:
                for c in p.net_connections(kind="inet"):
                    conns.append(c._replace(pid=p.pid) if hasattr(c, "_replace") else c)
            except Exception:
                pass
        return conns


def _ai_label(pid):
    try:
        p = psutil.Process(pid)
        hits = match_signature(f"{p.name()} {p.exe() or ''} {' '.join(p.cmdline())}".lower())
        return hits[0][0] if hits else None
    except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
        return None


# --------------------------------------------------------------------------
# The owner, installed AI agents, AI models on this device, and the
# Hugging Face "who's who" (opt-in online refresh of known models).
# --------------------------------------------------------------------------
def owner_name():
    import getpass
    user = getpass.getuser()
    try:
        import pwd
        full = pwd.getpwnam(user).pw_gecos.split(",")[0].strip()
        if full:
            return full.split()[0]
    except Exception:
        pass
    return user.replace(".", " ").split()[0].title() if user else "there"


def greeting():
    h = dt.datetime.now().hour
    part = "Good morning" if h < 12 else "Good afternoon" if h < 18 else "Good evening"
    return f"{part}, {owner_name()}"


def installed_agents():
    """AI apps/agents installed on this device (running or not), from a shallow look at app folders."""
    import shutil
    home = os.path.expanduser("~")
    roots = []
    sysname = platform.system()
    if sysname == "Darwin":
        roots = ["/Applications", os.path.join(home, "Applications")]
    elif sysname == "Windows":
        la = os.environ.get("LOCALAPPDATA", "")
        roots = [os.path.join(la, "Programs"), la, os.environ.get("ProgramFiles", ""), os.environ.get("ProgramFiles(x86)", ""),
                 os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs")]
    else:
        roots = ["/usr/share/applications", os.path.join(home, ".local", "share", "applications"), "/opt",
                 "/var/lib/flatpak/app", "/snap"]
    found = {}
    for r in roots:
        try:
            for name in os.listdir(r):
                for label, cat in match_signature(name.lower().replace(".desktop", "").replace(".app", "")):
                    if cat not in ("recon", "automation"):
                        found.setdefault(label, {"name": label, "kind": cat, "where": os.path.join(r, name)})
        except OSError:
            continue
    extra = os.pathsep.join(["/usr/local/bin", "/usr/bin", "/snap/bin", os.path.join(home, ".local", "bin")])
    for binary in ("ollama", "aider", "codex", "claude", "cursor", "lms", "llama-server", "interpreter", "gemini", "copilot"):
        p = shutil.which(binary) or (shutil.which(binary, path=extra) if sysname != "Windows" else None)
        if p:
            for label, cat in match_signature(binary):
                found.setdefault(label, {"name": label, "kind": cat, "where": p})
    for label, info in local_servers().items():                 # a model server answering on this computer counts too
        a = found.setdefault(label, {"name": label, "kind": "local-llm", "where": ""})
        a["serving"] = info["models"]
        a["where"] = (a["where"] + " · " if a["where"] else "") + f"answering at {info['url']}"
    return sorted(found.values(), key=lambda a: a["name"])


def local_servers():
    """Ollama / LM Studio servers answering on this computer, with the models they offer (same check as the helper's brain)."""
    try:
        from .brains import local_models as _lm, PROVIDERS
    except Exception:
        return {}
    out = {}
    for pid, models in (_lm() or {}).items():
        if models is not None:
            label = {"ollama": "Ollama local LLM", "lmstudio": "LM Studio local LLM"}[pid]
            out[label] = {"url": PROVIDERS[pid]["url"], "models": models}
    return out


def local_models():
    """AI model files downloaded on this device (Hugging Face cache, Ollama, LM Studio, GPT4All)."""
    home = os.path.expanduser("~")
    out = []

    def size_gb(path):
        total = 0
        for dp, _, fs in os.walk(path):
            for f in fs:
                try:
                    total += os.path.getsize(os.path.join(dp, f))
                except OSError:
                    pass
        return round(total / 1e9, 2)
    hf = os.environ.get("HF_HUB_CACHE") or os.path.join(os.environ.get("HF_HOME", os.path.join(home, ".cache", "huggingface")), "hub")
    try:
        for d in os.listdir(hf):
            if d.startswith("models--"):
                out.append({"name": d[8:].replace("--", "/"), "source": "Hugging Face cache", "size_gb": size_gb(os.path.join(hf, d))})
    except OSError:
        pass
    seen = set()
    for base in ([os.environ["OLLAMA_MODELS"]] if os.environ.get("OLLAMA_MODELS") else []) + [
            os.path.join(home, ".ollama", "models"), "/usr/share/ollama/.ollama/models", "/var/lib/ollama/.ollama/models"]:
        for dp, _, fs in os.walk(os.path.join(base, "manifests")):
            for f in fs:
                n = f"{os.path.basename(dp)}:{f}"
                if n not in seen:
                    seen.add(n)
                    out.append({"name": n, "source": "Ollama", "size_gb": None})
    for label, info in local_servers().items():               # the service's folder may be unreadable; ask it instead
        src = label.split(" local")[0]
        for n in info["models"]:
            full = n if ":" in n or src != "Ollama" else n + ":latest"
            if full not in seen and n not in seen:
                seen.add(full)
                out.append({"name": full, "source": src, "size_gb": None})
    for lm in (os.path.join(home, ".lmstudio", "models"), os.path.join(home, ".cache", "lm-studio", "models"),
               os.path.join(home, ".local", "share", "nomic.ai", "GPT4All"),
               os.path.join(os.environ.get("LOCALAPPDATA", home), "nomic.ai", "GPT4All")):
        for dp, _, fs in os.walk(lm):
            for f in fs:
                if f.lower().endswith((".gguf", ".safetensors", ".bin")):
                    try:
                        sz = round(os.path.getsize(os.path.join(dp, f)) / 1e9, 2)
                    except OSError:
                        sz = None
                    out.append({"name": f, "source": "LM Studio" if "lm" in lm.lower() else "GPT4All", "size_gb": sz})
    ww = load_whoiswho().get("models", {})
    for m in out:
        key = m["name"].split(":")[0].lower()
        hit = next((v for k, v in ww.items() if k.lower().endswith(key) or key in k.lower()), None)
        if hit:
            m["who"] = hit
    return out
