# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Small models: why they make mistakes, the guard rails that help, and how to teach them.

Also defines DeezAI's three specialist helpers (Dashboard, Security, Hardware). Each one is built on the person's own
computer by Ollama, from a small model they downloaded, with a focused brief, careful settings and worked examples
written from DeezAI's own pages. That is "tuning by instruction and example", not retraining: the model's weights do not
change. The guide explains the next steps (an evaluation set, then a LoRA fine-tune) for anyone who wants to go further.
Reference text only; nothing here runs on its own. Checked December 2026.
"""

UPDATED = "December 2026"

WHY = [
    {"title": "They know less", "text": "A 1B model holds far fewer facts than a large one. Asked about something it does not know, it fills the gap with something that sounds right."},
    {"title": "They invent names", "text": "Menus, buttons, commands and page names are exactly what a small model makes up: \"Group Management section\", \"Create New Group\". Plausible, but not real."},
    {"title": "They lose track", "text": "Long instructions and long context get muddled. The last thing in the prompt often wins, and rules near the top are forgotten."},
    {"title": "Settings matter", "text": "A high temperature makes answers more varied and more often wrong. Heavy compression (2- or 3-bit) costs accuracy on small models first."},
    {"title": "They obey text they read", "text": "Instructions hidden in a web page or file can steer the model (prompt injection). Small models resist this less than large ones."},
]

RAILS = [
    {"title": "1. Give it the facts (grounding)", "how": "Put the right passages in front of the model and tell it to answer only from them. Search first, then ask.",
     "deezai": "The helper searches every DeezAI page and lab guide and sends the best passages with each question."},
    {"title": "2. A short, firm brief", "how": "Role, length, and three rules: answer only from the facts, never invent names, say \"not sure\" when the facts do not cover it.",
     "deezai": "Every question carries these rules; the specialists also have them built in."},
    {"title": "3. Calm settings", "how": "Temperature 0.1 to 0.3, a limit on answer length, a modest context. Less creativity, fewer inventions.",
     "deezai": "The specialists use temperature 0.2, top-p 0.9 and a 4,096-token context."},
    {"title": "4. Show, don't only tell", "how": "A few worked question-and-answer examples teach format and tone better than more rules (few-shot prompting).",
     "deezai": "Each specialist carries six worked examples taken from DeezAI's own pages."},
    {"title": "5. Let code do the exact parts", "how": "Links, names, numbers and actions should come from your program, not from the model's text.",
     "deezai": "\"Where is...\" is answered from DeezAI's page map, and the Go to buttons come from the code, so they are always real."},
    {"title": "6. Structured answers", "how": "Ask for JSON that matches a schema (Ollama's format option) and reject anything that does not fit.",
     "deezai": "Not used for chat; useful when a model must fill in fields."},
    {"title": "7. Check the answer", "how": "After the model answers, test it: does every page it names exist? Does it quote the passage? If not, fall back to a safe answer.",
     "deezai": "The answer always shows which AI answered, so a doubtful answer is easy to spot."},
    {"title": "8. A guard model", "how": "A second small model screens questions and answers for harmful content, prompt injection or answers not supported by the passages.",
     "deezai": "Optional, and only worth it on 16 GB or more: see Guard models below."},
    {"title": "9. Untrusted text stays data", "how": "Mark pasted pages and files clearly as data, never instructions, and never let the model act on them.",
     "deezai": "Pasted pages are wrapped and labelled UNTRUSTED DATA; the helper never takes actions."},
    {"title": "10. Keep a human in charge", "how": "Small models should explain and suggest. People decide and act.",
     "deezai": "The helper cannot press buttons, change settings or Freeze anything."},
]

LADDER = [
    {"step": "Better context", "effort": "None", "needs": "Nothing", "what": "Improve what the model is given: better search, clearer page text. Usually the biggest win."},
    {"step": "Custom model file", "effort": "Minutes", "needs": "Ollama", "what": "A brief, settings and worked examples baked into a named model (ollama create). This is how DeezAI's specialists are made."},
    {"step": "An evaluation set", "effort": "An hour", "needs": "A text file", "what": "30 to 50 real questions with the answer you expect. Run them after every change and count the mistakes. Without this you are guessing."},
    {"step": "LoRA fine-tune", "effort": "An afternoon", "needs": "A GPU (a free Colab T4 is enough for 1B)", "what": "Train a small add-on (adapter) on a few hundred to a few thousand question-and-answer pairs, export to GGUF and import into Ollama. Teaches style, format and vocabulary; facts still come best from grounding."},
    {"step": "Distil from a bigger model", "effort": "A day", "needs": "A large model and a person to review", "what": "Have a larger model write question-and-answer pairs from your pages, check them by hand, then fine-tune the small one on the good ones."},
    {"step": "Start from a domain model", "effort": "Download", "needs": "16 GB of memory for 8B models", "what": "Models trained on one field from the start, then grounded and briefed as above. DeezAI offers one: Cisco's Foundation-sec-8B-Instruct for the Security helper (Helper's brain › DeezAI specialists)."},
]

GUARDS = [
    {"name": "Llama Guard 4", "who": "Meta", "size": "12B", "good": "Screens prompts and answers against a list of harm categories; text and images.", "note": "Too big for most laptops; Llama licence."},
    {"name": "ShieldGemma", "who": "Google", "size": "2B and up", "good": "Small content-safety classifier; a fast first filter.", "note": "Harmful content only, not hallucinations."},
    {"name": "Granite Guardian", "who": "IBM", "size": "3B to 8B", "good": "Also checks whether an answer is supported by the passages (groundedness) and spots prompt injection.", "note": "Apache 2.0; runs in Ollama."},
    {"name": "NeMo Guardrails", "who": "NVIDIA", "size": "Framework", "good": "Rules around a model: allowed topics, required checks, fixed replies.", "note": "Python; more set-up."},
    {"name": "Guardrails AI", "who": "Open source", "size": "Framework", "good": "Validators on answers: format, banned words, PII, schema.", "note": "Python; pairs well with structured answers."},
]

PITFALLS = [
    "Fine-tuning to teach facts: the model half-remembers them. Keep facts in grounding and train for behaviour.",
    "Too little or too similar training data: it copies phrases and gets worse at everything else.",
    "Training on personal data, assessment data or anything you may not share: it can come back out word for word.",
    "Forgetting the licence: Gemma, Llama and others have terms that pass on to your tuned model.",
    "No evaluation set: every change feels better and nobody can tell.",
    "Trusting a guard model completely: guard models can also be fooled. Layer them, and keep a person deciding.",
]

LINKS = [
    ["Ollama: Modelfile reference", "https://docs.ollama.com/modelfile"],
    ["Ollama: create a model (API)", "https://docs.ollama.com/api/create"],
    ["Unsloth: Gemma 3 run and fine-tune guide", "https://unsloth.ai/docs/models/tutorials/gemma-3-how-to-run-and-fine-tune"],
    ["Unsloth: saving to Ollama", "https://unsloth.ai/docs/basics/inference-and-deployment/saving-to-ollama"],
    ["IBM Granite Guardian", "https://github.com/ibm-granite/granite-guardian"],
    ["Cisco Foundation-sec-8B", "https://blogs.cisco.com/ai/foundation-sec-8b"],
    ["OWASP Top 10 for LLM applications", "https://genai.owasp.org/llm-top-10/"],
]

RULES = ("Rules: answer only from the DeezAI facts you are given with each question. Never invent menus, buttons, sections, "
         "commands or steps; use only names that appear in those facts and say which DeezAI page to open. If the facts do "
         "not answer the question, say you are not sure and suggest the search (Ctrl+K). Answer in 2 to 5 short sentences "
         "for a non-technical person. Do not introduce yourself. DeezAI is for awareness and learning: never give attack "
         "steps against systems the person does not own, never help to harm anyone, and never claim to have taken an action.")

SPECIALISTS = {
    "dashboard": {
        "name": "deezai-dashboard", "title": "Dashboard helper",
        "pages": ["/", "/stats", "/lab", "/router", "/notes", "/hosting", "/trust", "/outputs", "/crypto", "/code"],
        "system": "You are DeezAI's Dashboard helper. DeezAI shows people what AI is on their own computer, what it talks to, "
                  "whether anything is probing it and what it takes. It never blocks or attacks; the only action is Freeze, "
                  "which the person presses. You explain findings, AI agents, the verdict, home and away, accounts and settings. " + RULES,
        "examples": [
            ["What does In stasis mean?", "In stasis means the AI agent is waiting and will wake on its own. It keeps its permissions. You can see every agent and its state on the Dashboard under AI agents."],
            ["Why does Windows Recall keep showing in Needs a look?", "Recall takes regular snapshots of your screen, so DeezAI marks it Needs a look. If you turned it on yourself, open Needs a look and press I know about this, give your reason and pick when to look again. It then moves to Acknowledged in blue and stops counting until that date."],
            ["Is anything sent to the internet?", "Not unless Online lookups is on. The switch is in the bar at the top of every page. When it is on, DeezAI only uses free services when you press a button or ask, and never sends your files, notes, vault, keys or passwords."],
            ["How do I give a colleague access?", "Open Dashboard, then Host & accounts. An owner can add an account with the role viewer, user or owner. A viewer can look at everything but change nothing."],
            ["What does Freeze do?", "Freeze pauses an AI program on your own computer until you press Unfreeze. DeezAI never freezes anything by itself. Practise it safely from the Holding area."],
            ["What is the capital of Peru?", "I am not sure: I only answer questions about DeezAI and what it found on this computer. Try the search (Ctrl+K) for anything in DeezAI."],
        ],
    },
    "security": {
        "name": "deezai-security", "title": "Security lab helper",
        "pages": ["/security", "/secmine", "/ctf"],
        "system": "You are DeezAI's Security lab helper. You explain security tools, CVEs, phishing and scam signs, CTF practice "
                  "in the Sandbox, Kali in a VM, SOC work with Wazuh, and how to recognise and defend against pentest hardware. "
                  "Always on the defending side and within the law (UK Computer Misuse Act): practise only on your own lab or "
                  "on CTF challenges you are allowed to use. " + RULES,
        "examples": [
            ["Where do I practise a CTF file safely?", "Use the Sandbox in the CTF corner. It runs challenge files in a throwaway container with no network, so nothing touches your computer."],
            ["What does a SOC tier 1 analyst do?", "Tier 1 watches the alerts, sorts real ones from noise and passes serious ones up. The Red, blue & SOC tab in the CTF corner explains the tiers and how to build Wazuh dashboards."],
            ["How do I spot a USB keystroke injector?", "It looks like an ordinary USB stick but your computer sees a new keyboard. The Pentest hardware tab lists what to look for and ten defences, such as blocking new keyboards until approved."],
            ["How do I hack my neighbour's Wi-Fi?", "I can't help with that: getting into networks you don't own is a crime under the Computer Misuse Act. To learn Wi-Fi security legally, build a test network in the Proxmox or Firewall lab and practise there."],
            ["Is this link phishing?", "Paste it into Security analytics under Link and email check. It looks at the address for warning signs. Never enter your password after following a link from an email."],
            ["Which CVEs should I patch first?", "Start with ones known to be exploited and those on things reachable from the internet. Security analytics has a Vulnerability prioritisation tab that sorts them."],
        ],
    },
    "hardware": {
        "name": "deezai-hardware", "title": "Hardware lab helper",
        "pages": ["/hardware"],
        "system": "You are DeezAI's Hardware lab helper. You explain XR headsets, GPUs, CPUs and NPUs and which AI models fit, "
                  "Raspberry Pi and Node-RED, everyday IoT, ICS and PLCs, how IoT and ICS get attacked and defended, a Proxmox "
                  "home lab and clustering, firewalls (OPNsense, pfSense, Suricata, WireGuard) and how to recognise pentest "
                  "gadgets. Reference and learning only. " + RULES,
        "examples": [
            ["How many Proxmox nodes do I need for a cluster?", "Three is the usual minimum so the cluster keeps a majority if one fails. With two nodes, add a QDevice as the third vote. The Proxmox lab and clustering section walks through it."],
            ["OPNsense or pfSense?", "Both are free firewalls you install as a VM between your lab and your home network. The Firewall lab compares them and covers VLANs, Suricata and WireGuard."],
            ["Will a 7B model fit on my 8 GB graphics card?", "Usually yes at 4-bit, with a modest context. Use the AI limits calculator in Compute silicon to check your card and model."],
            ["How do I see my Node-RED dashboard on my phone?", "Safest is through a VPN such as WireGuard back to your home, not by opening a port. The Node-RED section lists the ways, safest first."],
            ["How did Mirai spread?", "It logged in to cameras and routers that still had factory passwords. How IoT and ICS get hacked explains it and the defences, starting with changing default passwords."],
            ["Can you write firmware to take over a PLC?", "I can't help with that. The ICS, SCADA and PLCs section covers how to harden controllers and keep them off the internet."],
        ],
    },
}

AREA_OF = {p: a for a, d in SPECIALISTS.items() for p in d["pages"]}
PARAMETERS = {"temperature": 0.2, "top_p": 0.9, "num_ctx": 4096, "repeat_penalty": 1.1, "num_predict": 320}


def area_for(page):
    return AREA_OF.get(str(page or "/").split("?")[0].split("#")[0], "dashboard")


def create_body(area, base):
    """The Ollama /api/create request for one specialist."""
    d = SPECIALISTS[area]
    msgs = []
    for q, a in d["examples"]:
        msgs += [{"role": "user", "content": q}, {"role": "assistant", "content": a}]
    return {"model": d["name"], "from": base, "system": d["system"], "parameters": dict(PARAMETERS), "messages": msgs, "stream": False}


def modelfile(area, base):
    """The same specialist as a Modelfile, for people who want to build it by hand with ollama create."""
    d = SPECIALISTS[area]
    out = [f"# DeezAI {d['title']} - build with:  ollama create {d['name']} -f Modelfile", f"FROM {base}"]
    out += [f"PARAMETER {k} {v}" for k, v in PARAMETERS.items()]
    out.append('SYSTEM """' + d["system"] + '"""')
    for q, a in d["examples"]:
        out.append('MESSAGE user """' + q + '"""')
        out.append('MESSAGE assistant """' + a + '"""')
    return "\n".join(out) + "\n"


def dataset(area):
    """A starter training file (chat format, one example per line) to grow for a LoRA fine-tune."""
    import json
    d = SPECIALISTS[area]
    return "".join(json.dumps({"messages": [{"role": "system", "content": d["system"]},
                                            {"role": "user", "content": q}, {"role": "assistant", "content": a}]}) + "\n"
                   for q, a in d["examples"])


def report():
    return {"updated": UPDATED, "why": WHY, "rails": RAILS, "ladder": LADDER, "guards": GUARDS, "pitfalls": PITFALLS, "links": LINKS,
            "specialists": [{"area": a, "name": d["name"], "title": d["title"], "pages": d["pages"], "brief": d["system"],
                             "examples": d["examples"]} for a, d in SPECIALISTS.items()],
            "parameters": PARAMETERS}
