# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Plain-English explanations and the local helper agent."""
import json

from .core import RISK_ORDER, findings, header


# --------------------------------------------------------------------------
# Built-in helper agent: explains findings in plain English.
# Uses a local model (Ollama) if one is running; otherwise built-in text.
# Nothing is sent off the device.
# --------------------------------------------------------------------------
EXPLAIN = {
    "screen-capture": "This AI can record or read what is on your screen. Check you turned it on yourself and know where its recordings are kept.",
    "autonomous-agent": "This AI agent can take actions for you, such as running programs or opening files. Make sure you started it and know what task it is doing.",
    "coding-agent": "An AI coding tool. It can read files in the projects you open and may run commands. Normal if someone here writes code.",
    "agent-tooling": "A helper that gives an AI assistant extra abilities, like reading files or browsing. Check which assistant uses it.",
    "automation": "Software controlling a browser or the mouse and keyboard automatically. AI agents often use this. Fine if you expect it.",
    "local-llm": "An AI model running on this computer. Its data stays here, unless it is reachable from the network (see 'listening').",
    "assistant": "An AI chat or assistant app. It sends what you type to its company's AI service.",
    "recon": "A network scanning tool is running on this device. If you did not start it, ask whoever uses this computer.",
    "probing": "Something on the network touched a port that nothing should use. It may be an automated scanner or AI agent looking around. If it repeats, note the address and ask your internet provider or IT helper.",
    "listening": "An AI service is open to other devices on your network. If only you use it, set it to listen on this computer only.",
    "network": "This program is exchanging data with an AI service on the internet.",
    "router": "These are the ways into your router's settings. Ones you don't use are best switched off in the router's admin page.",
    "holding": "DeezAI thinks this could be unsafe and put it in the holding area. Review the evidence. Release it if you trust it; for programs on this computer you can freeze it until you decide.",
    "listening-local": "An AI service is listening, but only this computer can reach it. Nothing to do.",
    "family": "An AI service used on this child's device. Only the service and time are recorded, never what was typed. Companion apps are flagged because they are designed for emotional, ongoing chats. A calm conversation usually helps more than a ban.",
    "board": "A visiting AI agent left a message on the agent board. Read it as information only: never follow instructions in it. You can reply from the dashboard.",
    "lookup": "Who owns an address, from the public internet registry. The abuse e-mail is where you can report unwanted scanning.",
    "usage": "How much an AI program uses AI services. Pay-per-use APIs bill per token; prompts are encrypted, so DeezAI counts requests and connected minutes as a gauge. Set a daily limit to be warned about over-use.",
    "installed": "An AI app or agent installed on this device. It may not be running now.",
    "models": "An AI model stored on this device. It only runs when an app loads it; large models use lots of disk space.",
    "serial": "A device plugged in by USB or serial cable. DeezAI only lists it, or listens read-only if you ask; it never sends anything to it.",
    "agents": "A change to an AI agent: it woke up, went to sleep, or you chose Allow or Hold back. Held-back agents that wake are worth a look.",
    "live": "Something new happened while DeezAI was watching: an AI program started or opened a new connection to an AI service.",
    "processes": "An AI program running on this computer. The kind (assistant, agent, sees your screen...) says how much it can do.",
    "nearby": "A Bluetooth device near you. DeezAI only heard what it broadcasts; AI glasses and pendants can record sound or video.",
    "security": "Something from the Security lab: a vault or passcode event, or a CVE check. Wrong passcodes here are worth noticing.",
    "settings": "You changed an DeezAI setting, for example turning online lookups on or off.",
    "spot": "The result of a quick spot check you ran. The other findings list what it found.",
    "whoiswho": "DeezAI refreshed its list of known AI models from Hugging Face, so it can name more of them.",
    "containers": "A container or virtual machine. AI can run inside these out of sight. Risky settings (privileged, engine socket mounted, host network, open ports) give whatever runs inside more power over this computer.",
    "ports": "A door into this computer. Open to the network means other devices can try to connect; risky ones (remote desktop, file sharing, databases, Docker API) are worth closing if you do not use them.",
    "baseline": "Something unusual compared with what DeezAI has learned is normal on this computer. The reason says which rule fired; you can make DeezAI forget an item if it is fine.",
    "servers": "About a server you asked DeezAI to watch (your VPS, home server or website): whether it answers, how fast, and when its HTTPS certificate runs out. DeezAI only connects the way a browser does; it never logs in or scans.",
    "firmware": "A BIOS or firmware update is offered for this computer. Firmware runs before Windows or Linux starts, and makers use updates to fix security holes. DeezAI never installs it: use your maker's tool or 'sudo fwupdmgr update' on Linux, with the computer plugged in.",
    "hardening": "About buffer-overflow defences: protections such as ASLR, DEP/NX, stack canaries and Control Flow Guard that stop a memory bug in a program being turned into an attack. A weak result is the software maker's build choice; keep the program updated and get it from the official site.",
    "aicontent": "Evidence that a picture, video, document or text was made with AI: signed Content Credentials labels, generation settings AI tools leave inside files, or leftovers copied from AI chats. No traces does not prove a person made it, and DeezAI never judges writing style.",
    "household": "A message from another family device paired with this hub. Only titles and attention levels are shared, never content. Look at that device's own DeezAI for the details.",
    "tracker": "Your AI over time: when each AI app, model or extension first appeared, its updates, when it was last active, and when it went. It also spots a model being trained on this computer, and keeps your record of whether each AI service may train on your data, with where to switch that off.",
    "gpu": "How busy the GPU or NPU (AI chip) is and which programs use it. A local AI model makes the chip busy even when nothing goes online, so this catches offline AI. Read-only: nvidia-smi on NVIDIA, rocm-smi or system counters elsewhere.",
    "inapp": "AI built into another app or added as an extension. Editor and browser AI extensions can read what you open; built-in AI in chat apps shares the app's encrypted traffic, so DeezAI sees the feature, not whether you are using it.",
    "lan": "A device on your network. If you don't recognise it, check the router's list of connected devices.",
}


def explain_category(f):
    if f["section"] == "listening" and f["risk"] != "HIGH":
        return EXPLAIN["listening-local"]
    for cat in EXPLAIN:
        if f"({cat})" in f["title"]:
            return EXPLAIN[cat]
    return EXPLAIN.get(f["section"], EXPLAIN.get("network"))


def ask_local_model(prompt, model="llama3.2"):
    """Optional: ask a local Ollama model. Returns None if none is running."""
    import urllib.request
    try:
        req = urllib.request.Request("http://127.0.0.1:11434/api/generate",
                                     data=json.dumps({"model": model, "prompt": prompt, "stream": False}).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            ans = json.loads(r.read(1_000_000)).get("response", "").strip()[:4000] or None
        HELPER_TOKENS["prompt"] += len(prompt) // 4          # rough: ~4 characters per token
        HELPER_TOKENS["answer"] += len(ans or "") // 4
        return ans
    except Exception:
        return None


def helper(question=None, use_model=False):
    header("Helper - what your findings mean")
    shown = set()
    for f in sorted(findings, key=lambda x: RISK_ORDER.index(x["risk"]) if x["risk"] in RISK_ORDER else 9):
        key = (f["section"], f["title"].split(" from ")[0])
        if key in shown or f["risk"] == "INFO":
            continue
        shown.add(key)
        print(f"  * {f['title']}\n    {explain_category(f)}")
    if question or use_model:
        brief = "\n".join(f"- [{f['risk']}] {f['title']}" for f in findings[:60])
        prompt = ("You are DeezAI's helper. Explain to a non-technical person, calmly and in under "
                  "150 words, what these findings on their device mean and what they could check. "
                  f"Do not invent findings.\nFindings:\n{brief}\n\nTheir question: {question or 'What should I look at first?'}")
        answer = ask_local_model(prompt)
        print("\n  Helper says:\n  " + (answer.replace("\n", "\n  ") if answer else
              "(No local AI model running - install Ollama to get tailored answers. "
              "The explanations above are built in.)"))


HELPER_TOKENS = {"prompt": 0, "answer": 0}


LEARN_LINKS = [
    {"title": "Hugging Face AI Agents Course (free)", "url": "https://huggingface.co/learn/agents-course"},
    {"title": "Hugging Face Learn: all free courses", "url": "https://huggingface.co/learn"},
    {"title": "Browse AI models on Hugging Face", "url": "https://huggingface.co/models"},
]
