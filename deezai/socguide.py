# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""CTF corner, "Red, blue & SOC" tab: what penetration testers, red, blue and purple teams and a SOC do,
the tools each uses, and example SOC dashboards, including AI-model threats and local-AI speed and quantisation.

Reference and awareness only. Every dashboard number is made-up example data, except the local-AI speeds,
which come from the same sizing formula as the Hardware lab calculator (hwlab.estimate).
"""
from . import hwlab

TEAMS = [
    {"id": "pentest", "name": "Penetration testers", "colour": "#F0857A",
     "what": "Hired to find as many weaknesses as possible in a set scope (a website, a network, an app) in a set time, then write a report with fixes.",
     "day": "Scoping call, written permission, testing, a report graded by risk, a retest after fixes.",
     "skills": "Networking, web apps, Linux and Windows, scripting, clear report writing."},
    {"id": "red", "name": "Red team", "colour": "#FF6B6B",
     "what": "Pretends to be a real attacker with a goal (reach the payroll data, say) and tries to get there quietly, to test whether the defenders notice.",
     "day": "Rules of engagement, recon, phishing or physical tests where agreed, stealthy movement, a debrief with the blue team.",
     "skills": "Everything a pentester knows, plus Active Directory attacks, evasion and command-and-control."},
    {"id": "blue", "name": "Blue team", "colour": "#4FB3F0",
     "what": "Defends: hardens systems, watches the logs, detects attacks and responds to incidents.",
     "day": "Patch and harden, tune detections, investigate alerts, run incident response, learn from each incident.",
     "skills": "Logs, networking, Windows and Linux internals, SIEM queries, calm under pressure."},
    {"id": "purple", "name": "Purple team", "colour": "#B79CFF",
     "what": "Red and blue working side by side: red runs one technique at a time, blue checks whether it was seen, and they fix the gap together.",
     "day": "Pick ATT&CK techniques, emulate them, check each detection, write or tune the rule, repeat.",
     "skills": "Both sides, and good notes."},
    {"id": "soc", "name": "SOC (security operations centre)", "colour": "#3FB4C2",
     "what": "The blue team's control room: people and tools watching alerts around the clock.",
     "day": "Tier 1 triages alerts; tier 2 investigates and responds; tier 3 hunts threats and builds detections; a SOC manager runs shifts and reporting.",
     "skills": "Tier 1 is a common first cyber job: curiosity, a methodical approach and good written notes count most."},
    {"id": "dfir", "name": "DFIR and threat intelligence", "colour": "#FECC02",
     "what": "Digital forensics and incident response works out exactly what happened on a machine; threat intelligence tracks who attacks and how.",
     "day": "Collect evidence, build timelines, write indicators; read reports, share indicators, brief the SOC.",
     "skills": "Windows artefacts, memory and disk forensics, careful evidence handling."},
]

PHASES = {
    "Penetration test": ["Scope and written permission", "Reconnaissance", "Scanning and enumeration", "Exploitation", "Post-exploitation (only as agreed)", "Report, fix, retest"],
    "Incident response (NIST SP 800-61)": ["Prepare", "Detect and analyse", "Contain", "Eradicate and recover", "Learn lessons"],
    "Cyber kill chain": ["Recon", "Weaponise", "Deliver", "Exploit", "Install", "Command and control", "Act on objectives"],
}

TOOLS = [
    {"team": "Red / pentest", "colour": "#FF6B6B", "items": [
        ["Nmap", "find hosts, ports and services", "https://nmap.org"],
        ["Burp Suite", "test websites through a proxy", "https://portswigger.net/burp"],
        ["Metasploit", "exploit framework for known flaws", "https://www.metasploit.com"],
        ["Impacket and NetExec", "talk to Windows and Active Directory", "https://github.com/fortra/impacket"],
        ["BloodHound", "draw attack paths through Active Directory", "https://github.com/SpecterOps/BloodHound"],
        ["Hashcat", "test password strength from hashes", "https://hashcat.net/hashcat/"],
        ["Sliver", "open-source command-and-control for red teams", "https://github.com/BishopFox/sliver"],
    ]},
    {"team": "Blue / SOC", "colour": "#4FB3F0", "items": [
        ["Wazuh", "free SIEM and endpoint agent: collects logs, raises alerts", "https://wazuh.com"],
        ["Security Onion", "all-in-one network and host monitoring", "https://securityonionsolutions.com"],
        ["Elastic (ELK)", "search and dashboards for logs", "https://www.elastic.co/security"],
        ["Splunk / Microsoft Sentinel", "the big commercial SIEMs (free training)", "https://www.splunk.com/en_us/training/free-courses/overview.html"],
        ["Suricata and Zeek", "network intrusion detection and traffic logs", "https://suricata.io"],
        ["Sysmon", "detailed Windows process and network logs", "https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon"],
        ["Sigma and YARA", "shareable detection rules for logs and files", "https://github.com/SigmaHQ/sigma"],
    ]},
    {"team": "DFIR / intel", "colour": "#FECC02", "items": [
        ["Velociraptor", "collect evidence from many machines at once", "https://docs.velociraptor.app"],
        ["Volatility 3", "memory forensics", "https://github.com/volatilityfoundation/volatility3"],
        ["TheHive", "case management for incidents", "https://strangebee.com/thehive/"],
        ["MISP", "share threat indicators", "https://www.misp-project.org"],
        ["CyberChef", "decode, decrypt and convert data", "https://gchq.github.io/CyberChef/"],
    ]},
    {"team": "Purple", "colour": "#B79CFF", "items": [
        ["MITRE ATT&CK", "the shared map of attacker techniques", "https://attack.mitre.org"],
        ["Atomic Red Team", "small, safe tests for each ATT&CK technique", "https://github.com/redcanaryco/atomic-red-team"],
        ["MITRE Caldera", "automated adversary emulation", "https://caldera.mitre.org"],
    ]},
]

FRAMEWORKS = [
    ["MITRE ATT&CK", "Attacker techniques, used by red and blue alike", "https://attack.mitre.org"],
    ["MITRE ATLAS", "The same idea for attacks on AI systems", "https://atlas.mitre.org"],
    ["OWASP Top 10 for LLM applications", "The main risks of apps built on language models", "https://genai.owasp.org/llm-top-10/"],
    ["NIST Cybersecurity Framework 2.0", "Govern, identify, protect, detect, respond, recover", "https://www.nist.gov/cyberframework"],
    ["NCSC CHECK and CREST", "UK schemes for approved penetration testers", "https://www.ncsc.gov.uk/information/check-penetration-testing"],
]

LEARN = [
    ["TryHackMe: SOC Level 1 and Jr Penetration Tester", "https://tryhackme.com/paths"],
    ["Hack The Box Academy", "https://academy.hackthebox.com"],
    ["Blue Team Labs Online", "https://blueteamlabs.online"],
    ["LetsDefend (SOC analyst practice)", "https://letsdefend.io"],
    ["CyberDefenders (blue team CTFs)", "https://cyberdefenders.org"],
    ["Wazuh documentation", "https://documentation.wazuh.com/current/index.html"],
]

RULES = ("Only test systems you own or have written permission to test. In the UK, unauthorised access is a crime under the "
         "Computer Misuse Act 1990, even 'just to look'. Practise in your own lab, CTFs and training platforms.")


def _perf():
    """Local-AI speed by model and quantisation on two cards, from the Hardware lab formula (upper bounds)."""
    cards = [("RTX 4090 (24 GB)", 24, 1008), ("RTX 5090 (32 GB)", 32, 1792)]
    rows = []
    for model, b in (("8B", 8), ("14B", 14), ("32B", 32)):
        for q, label in (("q4", "4-bit"), ("q8", "8-bit"), ("fp16", "FP16")):
            row = {"model": model, "quant": label}
            for name, vram, bw in cards:
                e = hwlab.estimate(b, q, 8192, vram_gb=vram, bw_gbs=bw)
                row[name] = {"tps": e["tokens_per_s"], "fit": e["fit"], "need_gb": e["need_gb"]}
            rows.append(row)
    return {"cards": [c[0] for c in cards], "rows": rows}


DASHBOARDS = [
    {"id": "soc", "title": "1. SOC overview", "who": "The tier 1 analyst's first screen.",
     "kpis": [["Alerts today", "1,284"], ["Need a human", "37"], ["Open incidents", "3"], ["Mean time to detect", "11 min"], ["Mean time to respond", "48 min"]],
     "bars": {"title": "Alerts by severity", "data": [["Critical", 4, "#BA0C2F"], ["High", 33, "#D9642B"], ["Medium", 212, "#B26B00"], ["Low", 1035, "#5A6867"]]},
     "spark": {"title": "Failed sign-ins per hour (24 h)", "data": [12, 9, 7, 6, 5, 6, 8, 14, 31, 40, 38, 36, 35, 41, 39, 44, 52, 160, 171, 58, 33, 22, 17, 13], "note": "The spike at 17:00-18:00 is a password-spraying attempt."},
     "table": {"title": "Top ATT&CK techniques this week", "head": ["Technique", "Alerts"],
               "rows": [["T1110 Brute force", 214], ["T1566 Phishing", 61], ["T1059 Command and scripting", 23], ["T1078 Valid accounts", 9], ["T1021 Remote services", 6]]}},
    {"id": "ai", "title": "2. AI threats", "who": "New in 2025-26: AI agents and local models are now something a SOC watches.",
     "kpis": [["Prompt-injection attempts", "18"], ["New local models", "4"], ["Agents with shell access", "3"], ["API keys exposed", "1"], ["Data to AI APIs", "2.3 GB"]],
     "bars": {"title": "Data sent to cloud AI services today (MB)", "data": [["dev-laptop-07", 1240, "#BA0C2F"], ["fin-pc-02", 610, "#D9642B"], ["hr-pc-01", 280, "#B26B00"], ["mkt-mac-03", 190, "#5A6867"]]},
     "spark": {"title": "GPU busy % with no known AI program (24 h)", "data": [0, 0, 0, 2, 88, 91, 90, 89, 0, 0, 3, 5, 4, 2, 0, 0, 1, 2, 0, 0, 0, 0, 0, 0], "note": "02:00-08:00 on a quiet PC: a hidden model or a cryptominer. Investigate."},
     "table": {"title": "Detections mapped to MITRE ATLAS and OWASP LLM Top 10", "head": ["Detection", "Maps to"],
               "rows": [["Instructions hidden in a web page an agent read", "LLM01 Prompt injection"], ["Agent ran a shell command it was not asked for", "LLM06 Excessive agency"],
                        ["Model file downloaded from an unknown source", "LLM03 Supply chain / AML.T0010"], ["Customer data pasted into a public chatbot", "LLM02 Sensitive information disclosure"],
                        ["API key for an AI service found in a commit", "Credential exposure"]]}},
    {"id": "perf", "title": "3. Local AI speed and quantisation", "who": "For whoever runs the lab's own AI: what fits, and how fast it writes.",
     "perf": True,
     "notes": ["4-bit roughly quarters the memory of FP16 and writes about three times faster, for a small loss in quality.",
               "When the model and its context do not fit in VRAM, speed collapses: watch the 'spills' cells.",
               "Prefill (reading a long prompt) is limited by compute, not bandwidth, so time-to-first-token needs its own panel."]},
]

BUILD = [
    {"title": "1. Collect the logs", "text": "Install Wazuh (one VM in your Proxmox lab). Add the Wazuh agent to Windows and Linux VMs, send OPNsense/pfSense logs by syslog, and Suricata's eve.json.",
     "links": [["Wazuh quickstart", "https://documentation.wazuh.com/current/quickstart.html"]]},
    {"title": "2. Add AI sources", "text": "DeezAI's findings (export from the dashboard), your LLM gateway or proxy logs, and the model servers' own metrics.",
     "cmd": "# llama.cpp server: start with --metrics, then Prometheus scrapes /metrics\nllama-server -m model.gguf --metrics --port 8080\n# vLLM serves Prometheus metrics at /metrics by default\ncurl -s localhost:8000/metrics | grep -i token\n# Ollama: tokens per second from one reply\ncurl -s localhost:11434/api/generate -d '{\"model\":\"llama3.2\",\"prompt\":\"hi\",\"stream\":false}' \\\n  | jq '.eval_count / .eval_duration * 1e9'"},
    {"title": "3. Store and graph", "text": "Prometheus for numbers (tokens/s, GPU use, VRAM), the Wazuh indexer for events, Grafana to draw both on one dashboard.",
     "links": [["Grafana", "https://grafana.com/docs/grafana/latest/getting-started/"], ["Prometheus", "https://prometheus.io/docs/introduction/first_steps/"]]},
    {"title": "4. Panels", "text": "Example queries (check the exact metric names on your own /metrics page):",
     "cmd": "# generation speed from vLLM (tokens per second)\nrate(vllm:generation_tokens_total[1m])\n# llama.cpp average generation speed\nllamacpp:predicted_tokens_seconds\n# GPU memory used (NVIDIA DCGM exporter)\nDCGM_FI_DEV_FB_USED"},
    {"title": "5. Detections for AI threats", "text": "Write rules for what the AI dashboard shows. A Sigma example: alert when someone downloads a new local model.",
     "cmd": "title: New local AI model downloaded\nlogsource: {product: linux, category: process_creation}\ndetection:\n  sel:\n    CommandLine|contains: ['ollama pull', 'huggingface-cli download', 'hf download']\n  condition: sel\nlevel: low\ntags: [attack.t1105]"},
    {"title": "6. Test it purple-style", "text": "Run an Atomic Red Team test or a harmless prompt-injection test page against your own agent, and check the alert appears on the dashboard within a minute."},
]


def report():
    return {"teams": TEAMS, "phases": PHASES, "tools": TOOLS, "frameworks": FRAMEWORKS, "learn": LEARN, "rules": RULES,
            "dashboards": DASHBOARDS, "perf": _perf(), "build": BUILD}
