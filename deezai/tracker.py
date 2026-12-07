# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""AI tracker: your AI over time, AI being trained on this computer, and whether your data trains AI.

1. Inventory over time: every AI app, local model and AI extension, with first seen, version changes,
   last active and when it went away. The first look is the starting point; changes after it are reported.
2. Training on this computer: processes that look like a model being trained or fine-tuned
   (an ML framework or trainer plus training words in the command), with GPU memory where readable.
3. Training on your data: for each AI service, whether you have switched off "use my data for training",
   where that switch lives, and a reminder to re-check because providers change these settings.
Read-only and local. Nothing is sent anywhere; command lines are shortened and secrets masked.
"""
import re
import time

from .core import psutil
from . import core
from .core import add, header, now, _jdump, _jload

MAX_ITEMS, MAX_EVENTS, MAX_VERSIONS = 2000, 500, 20
RECHECK_DAYS = 90

FRAMEWORKS = {"torch": "PyTorch", "torchrun": "PyTorch", "tensorflow": "TensorFlow", "keras": "Keras", "jax": "JAX",
              "transformers": "Hugging Face Transformers", "accelerate": "Hugging Face Accelerate", "deepspeed": "DeepSpeed",
              "peft": "PEFT (LoRA)", "trl": "TRL", "unsloth": "Unsloth", "axolotl": "Axolotl", "llamafactory": "LLaMA-Factory",
              "llama-factory": "LLaMA-Factory", "mlx_lm": "Apple MLX", "lightning": "PyTorch Lightning",
              "sentence_transformers": "Sentence Transformers", "ollama": "Ollama"}
TRAIN_WORDS = re.compile(r"(?<![a-z])(train(er|ing)?|finetun\w*|fine[-_]tun\w*|q?lora|sft|dpo|orpo|rlhf|pretrain\w*|do_train)(?![a-z])")
SECRET = re.compile(r"((?:key|token|secret|password|passwd|pwd)[=: ]+)\S+", re.I)

# Where each service keeps its "use my data for training" switch. Providers move these: the app says when you last checked.
TRAINING_SETTINGS = {
    "ChatGPT": {"match": ("chatgpt", "openai"), "where": "Settings > Data controls > turn off 'Improve the model for everyone'",
                "help": "https://help.openai.com"},
    "Claude": {"match": ("claude",), "where": "Settings > Privacy > turn off 'Help improve Claude'",
               "help": "https://privacy.claude.com"},
    "Google Gemini": {"match": ("gemini",), "where": "Activity > turn off 'Keep activity' (Gemini Apps Activity)",
                      "help": "https://myactivity.google.com/product/gemini"},
    "Microsoft Copilot": {"match": ("microsoft copilot", "microsoft / github copilot", "copilot (windows", "copilot app"),
                          "where": "Profile > Privacy > turn off model training on text and on voice",
                          "help": "https://support.microsoft.com"},
    "GitHub Copilot": {"match": ("github copilot", "microsoft / github copilot"), "where": "github.com Settings > Copilot > Features > "
                       "'Allow GitHub to use my data for AI model training' > Disabled (on by default for Free/Pro/Pro+ since April 2026)",
                       "help": "https://github.com/settings/copilot/features"},
    "Meta AI": {"match": ("meta ai", "whatsapp", "instagram", "facebook", "messenger"),
                "where": "No simple switch. In the UK/EU, use the objection form in Meta's Privacy Centre",
                "help": "https://www.facebook.com/privacy/center"},
    "Cursor": {"match": ("cursor",), "where": "Cursor Settings > General > turn on Privacy Mode", "help": "https://cursor.com/privacy"},
    "DeepSeek": {"match": ("deepseek",), "where": "Settings > Profile > turn off 'Improve the model for everyone'",
                 "help": "https://chat.deepseek.com"},
    "Perplexity": {"match": ("perplexity",), "where": "Settings > turn off 'AI data retention'", "help": "https://www.perplexity.ai"},
}
STATUSES = ("off", "on", "unknown")       # off = your data is NOT used for training


def tracker_path():
    import os
    return os.path.join(core.LOG_DIR or ".", "tracker.json")


def load():
    t = _jload(tracker_path(), {})
    t.setdefault("items", {})
    t.setdefault("events", [])
    t.setdefault("training", {})
    return t


def _save(t):
    t["events"] = t["events"][-MAX_EVENTS:]
    if len(t["items"]) > MAX_ITEMS:                      # drop the longest-gone first
        for k, _ in sorted(t["items"].items(), key=lambda kv: kv[1].get("last_seen", ""))[:len(t["items"]) - MAX_ITEMS]:
            del t["items"][k]
    _jdump(tracker_path(), t)


def _split_version(ext_id):
    m = re.match(r"^(.*?)[-@](\d+(?:\.\d+)+[\w.-]*)$", ext_id or "")
    return (m.group(1), m.group(2)) if m else (ext_id, None)


def inventory():
    """Everything AI that is installed right now: {key: {label, kind, version, detail}}."""
    from .agents import installed_agents, local_models
    from .inapp import editor_extensions, browser_extensions
    out = {}
    for a in installed_agents():
        out["app:" + a["name"]] = {"label": a["name"], "kind": "AI app", "version": None, "detail": a.get("where", "")}
    for m in local_models():
        out[f"model:{m['source']}:{m['name']}"] = {"label": m["name"], "kind": "Local model", "version": None,
                                                   "detail": m["source"] + (f", {m['size_gb']} GB" if m.get("size_gb") else "")}
    for e in editor_extensions() + browser_extensions():
        base, ver = _split_version(e.get("id", ""))
        out[f"ext:{e.get('where', '')}:{base}"] = {"label": f"{e.get('ai', base)} in {e.get('where', '')}", "kind": "AI extension",
                                                  "version": ver, "detail": base}
    return out


def snapshot(active=(), current=None, when=None):
    """Compare what is installed now with what was seen before; record changes. Returns the changes."""
    when = when or now()
    current = inventory() if current is None else current
    t = load()
    first_look = not t["items"]
    changes = []
    for key, it in current.items():
        old = t["items"].get(key)
        if old is None or old.get("gone"):
            t["items"][key] = {"label": it["label"], "kind": it["kind"], "first_seen": when, "last_seen": when, "gone": False,
                               "versions": [{"v": it["version"], "seen": when}] if it["version"] else [], "detail": it["detail"],
                               "last_active": None}
            if not first_look:
                changes.append({"time": when, "type": "back" if old else "new", "label": it["label"], "kind": it["kind"]})
        else:
            old["last_seen"] = when
            old["detail"] = it["detail"]
            if it["version"] and (not old["versions"] or old["versions"][-1]["v"] != it["version"]):
                prev = old["versions"][-1]["v"] if old["versions"] else None
                old["versions"] = (old["versions"] + [{"v": it["version"], "seen": when}])[-MAX_VERSIONS:]
                if prev:
                    changes.append({"time": when, "type": "updated", "label": it["label"], "kind": it["kind"],
                                    "detail": f"{prev} -> {it['version']}"})
    for key, old in t["items"].items():
        if key not in current and not old.get("gone"):
            old["gone"] = True
            old["gone_at"] = when
            changes.append({"time": when, "type": "removed", "label": old["label"], "kind": old["kind"]})
    names = {str(a).lower() for a in active}
    for old in t["items"].values():
        if old["label"].lower() in names:
            old["last_active"] = when
    if first_look:
        t["events"].append({"time": when, "type": "start", "label": f"Started tracking {len(current)} AI items", "kind": ""})
    t["events"].extend(changes)
    _save(t)
    return changes


def training_jobs():
    """Processes that look like an AI model being trained or fine-tuned on this computer."""
    gpu_mem = {}
    try:
        from .gpu import gauge
        for s in gauge().get("sources", []):
            for p in s.get("processes", []):
                gpu_mem[p["pid"]] = p.get("mem_mb")
    except Exception:
        pass
    me = psutil.Process().pid
    jobs = []
    for p in psutil.process_iter(["pid", "name", "cmdline", "create_time"]):
        try:
            if p.info["pid"] == me or not p.info["cmdline"]:
                continue
            cmd = " ".join(p.info["cmdline"])[:4000]
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        low = cmd.lower()
        fw = next((label for k, label in FRAMEWORKS.items() if re.search(rf"(?<![a-z]){re.escape(k)}(?![a-z])", low)), None)
        if not fw:
            continue
        if fw == "Ollama":                                     # 'ollama create' builds a custom model; other Ollama use is not training
            if " create " not in f" {low} ":
                continue
        elif not TRAIN_WORDS.search(low):
            continue
        if "deezai" in low:
            continue
        started = time.strftime("%Y-%m-%d %H:%M", time.localtime(p.info["create_time"])) if p.info.get("create_time") else "?"
        jobs.append({"pid": p.info["pid"], "program": p.info["name"], "framework": fw, "started": started,
                     "gpu_mb": gpu_mem.get(p.info["pid"]), "command": SECRET.sub(r"\1***", cmd)[:160]})
    return jobs


def services_in_use(t=None):
    """Which training-settings services match AI seen on this device."""
    t = t or load()
    labels = " | ".join(i["label"].lower() for i in t["items"].values() if not i.get("gone"))
    return [s for s, info in TRAINING_SETTINGS.items() if any(m in labels for m in info["match"])]


def set_training(service, status, note="", when=None):
    if service not in TRAINING_SETTINGS or status not in STATUSES:
        raise ValueError("unknown service or status")
    t = load()
    t["training"][service] = {"status": status, "checked": when or now(), "note": str(note)[:200]}
    _save(t)
    return t["training"][service]


def _days_since(stamp):
    try:
        return (time.time() - time.mktime(time.strptime(stamp[:10], "%Y-%m-%d"))) / 86400
    except (TypeError, ValueError):
        return None


def report():
    t = load()
    used = services_in_use(t)
    training = []
    for s, info in TRAINING_SETTINGS.items():
        rec = t["training"].get(s, {})
        age = _days_since(rec.get("checked"))
        training.append({"service": s, "seen_here": s in used, "status": rec.get("status", "unknown"), "checked": rec.get("checked"),
                         "recheck": bool(age is not None and age > RECHECK_DAYS), "where": info["where"], "help": info["help"]})
    training.sort(key=lambda r: (not r["seen_here"], r["service"]))
    items = sorted(t["items"].values(), key=lambda i: (i.get("gone", False), i["kind"], i["label"].lower()))
    return {"items": items, "events": t["events"][-60:][::-1], "training": training, "jobs": training_jobs()}


def check_tracker(quiet=False, active=()):
    if not quiet:
        header("12. AI tracker")
    changes = snapshot(active=active)
    for c in changes:
        if c["type"] in ("new", "back"):
            add("tracker", "MEDIUM", f"New AI on this device: {c['label']}", f"{c['kind']} first seen {c['time']}")
        elif c["type"] == "updated":
            add("tracker", "LOW", f"AI updated: {c['label']}", c.get("detail", ""))
        else:
            add("tracker", "LOW", f"AI removed: {c['label']}", f"{c['kind']} no longer found")
    for j in training_jobs():
        add("tracker", "MEDIUM", f"An AI model is being trained on this computer ({j['framework']})",
            f"program {j['program']} PID {j['pid']} since {j['started']}" + (f"; {j['gpu_mb']:.0f} MB GPU memory" if j.get("gpu_mb") else "")
            + f"; command: {j['command']}")
    r = report()
    for row in r["training"]:
        if not row["seen_here"]:
            continue
        if row["status"] == "unknown":
            add("tracker", "LOW", f"Does {row['service']} train on your data?", f"Check: {row['where']}. Then record it in the AI tracker.")
        elif row["status"] == "on":
            add("tracker", "MEDIUM", f"{row['service']} may use your data for training", f"You recorded it as on. To stop it: {row['where']}")
        elif row["recheck"]:
            add("tracker", "LOW", f"Re-check {row['service']}'s training setting", f"Last checked {row['checked']}; providers change these settings.")
    if not quiet:
        print(f"  Tracking {sum(1 for i in r['items'] if not i.get('gone'))} AI items; {len(r['jobs'])} training job(s) running")
    return r
