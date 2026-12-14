# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Where everything is in DeezAI: one list used by the search (Ctrl+K) and by the helper.

Each entry: title, address, how to get there from the bar at the top, what it is, and extra words people might use.
"""
import re

D, S, H = "Dashboard ▾", "Security lab ▾", "Hardware lab ▾"
T = "Code tutorials ▾"

SITE = [
    # Dashboard (the main page)
    ("Verdict and today's findings", "/#verdictCard", "Dashboard, at the top", "Needs a look, Worth knowing, For info, Acknowledged", "findings alerts verdict acknowledge acknowledged"),
    ("AI agents", "/#agents", "Dashboard, side menu › AI agents", "Every AI agent: Active, Sleeping or In stasis; Allow or Hold back", "agent agents allow hold"),
    ("Holding area and Freeze", "/#holding", "Dashboard, side menu › Holding area", "Anything that looks unsafe, with its evidence; Freeze and Unfreeze", "freeze unfreeze unsafe suspicious quarantine"),
    ("Agent message board and tripwires", "/#board", "Dashboard, side menu › Agent message board", "Tripwires and messages AI agents leave", "tripwire probe probing ports message"),
    ("Free and paid AI", "/#paid", "Dashboard, side menu › Free and paid AI", "Which AI services bill per use, with daily limits", "cost bill paid free limit"),
    ("Fingerprints: what AI programs take", "/#touched", "Dashboard, side menu › Fingerprints", "Which kinds of folders AI programs read", "files folders take read data"),
    ("AI tracker", "/#tracker", "Dashboard, side menu › AI tracker", "What AI programs talk to", "connections tracker cloud talk"),
    ("VM programs and ISO downloads", "/cloud#hypervisors", f"{H} › VMs, ISOs & Proxmox lab", "VirtualBox, VMware, Hyper-V, UTM, QEMU, Vagrant, Proxmox, Packet Tracer; every ISO in one place", "vm virtualbox vmware hyper-v utm qemu vagrant packet tracer iso download ubuntu debian windows"),
    ("Containers tutorial (Docker, Podman)", "/cloud#containers", f"{H} › Containers (Docker) tutorial", "Hands-on: images, Dockerfile, networks, volumes, Compose, save and load, Portainer", "docker container containers podman compose dockerfile volume portainer image"),
    ("AI agent in a box (OpenClaw)", "/cloud#c-agent", f"{H} › Containers › AI agent in a box", "Try OpenClaw (was Clawdbot / Moltbot) safely in Docker inside a practice VM: loopback control page, SSH tunnel, security audit, prompt injection demo", "openclaw clawdbot moltbot agent ai agent sandbox prompt injection box docker"),
    ("Cloud computing tutorial", "/cloud#cloud", f"{H} › Cloud computing tutorial", "IaaS, PaaS, SaaS; a private cloud on Proxmox: templates, clones, hotplug, live migration, HA, API", "cloud iaas paas saas cloud-init template clone migrate migration hotplug ha api aws azure gcp"),
    ("Household", "/#household", "Dashboard, side menu › Household", "Paired household devices", "family household pair"),
    ("AI-made content", "/#aicontent", "Dashboard, side menu › AI-made content", "Is a picture or file AI-made?", "ai made image content label"),
    ("Nearby devices", "/#nearby", "Dashboard, side menu › Nearby devices", "Bluetooth and home network devices (home only)", "bluetooth lan network scan devices"),
    ("Ask the helper", "/#helper", "Dashboard, the Helper button", "Plain-English answers", "helper ask chat"),
    ("Helper's brain (offline helper in 5 steps)", "/#brain", "Dashboard, side menu › Helper's brain", "Choose the helper's AI: built in, Ollama, LM Studio or a cloud AI; set up an offline model; pick a cloud AI for step-by-step instructions to get its API key", "brain ollama model lm studio gemini claude openai grok backup offline api key cloud"),
    ("Cookies and site permissions", "/#cookies", "Dashboard, side menu › Cookies", "Cookies and which sites may use camera, microphone, location", "cookies camera microphone location"),
    ("Permissions log", "/#permlog", "Dashboard, side menu › Permissions log", "Every permission you gave DeezAI", "permission log consent"),
    ("Full screen", "/", "Bottom bar on every page: ⏻ then Full screen (Alt+Shift+F)", "Hide the browser bars; Esc leaves it; F11 keeps it across pages", "full screen fullscreen f11 browser bars kiosk hide"),
    ("Favourites", "/", "Bottom bar on every page (★), and ☆ beside ⧉ on each window", "Star the windows you use most; they, their tabs and menu buttons get gold stars", "favourites favorites star bookmark pin"),
    ("Airplane mode", "/#airplane", "Dashboard, top bar", "School, university, work and exam rules: choose what is switched off", "airplane exam school university away"),
    ("Outputs", "/outputs", f"{D} › Outputs", "Everything you ran: spot checks, analyses, screenshots", "outputs reports runs screenshots"),
    ("Data lab", "/lab", f"{D} › Data lab", "Analyse data: clusters, regression, trees, unusual rows", "data analysis cluster regression"),
    ("Computer statistics", "/stats", f"{D} › Computer statistics", "CPU, GPU, memory, temperatures, BIOS; server watch and cloud status", "cpu gpu memory temperature bios server aws azure"),
    ("Code editors and AI agent managers", "/code", f"{D} › Code editors", "Editors with AI found on this computer, learning with the agent in VS Code, editors in the browser, AI agent managers", "code editor vs code cursor windsurf copilot ai editor agent manager"),
    ("Bash tutorial with Active Directory", "/tutorials#bash", f"{T} › Bash", "Bash course to an AD-style organisation: users, groups, backup, cron", "bash code editor active directory ad users groups cron backup restore script vs code"),
    ("Python security tutorial (LabWatch)", "/tutorials#python", f"{T} › Code tutorials", "Learn Python on Windows with VS Code: read a log for suspicious requests, SHA-256 file integrity, secrets and salted hashes, safe CSV and HTML reports, your own lab only", "python py venv pip vs code windows labwatch log regex regular expression hash sha256 integrity baseline secrets getpass pbkdf2 csv html escape xss sql injection path traversal socket port tutorial"),
    ("HTML and CSS security tutorial", "/tutorials#htmlcss", f"{T} › Code tutorials", "Style the LabWatch report: page skeleton, selectors, box model, flexbox and grid, contrast and dark mode, print, Content Security Policy, clickjacking and CSS injection (recognise and defend)", "html css style stylesheet selector cascade specificity box model flexbox grid layout responsive dark mode contrast wcag accessibility print csp content security policy clickjacking iframe frame-ancestors css injection tutorial"),
    ("SCADA and ladder logic tutorial", "/tutorials#scada", f"{T} › Code tutorials", "How PLCs, HMIs and SCADA work and how to defend them: ladder logic and structured text, traffic lights and a water tank with live demos, main and control circuits, PLC makers, OpenPLC lab, Modbus, segmentation, hardening, incident drill", "scada plc hmi rtu ics ot ladder logic structured text iec 61131-3 openplc node-red modbus dnp3 opc ua purdue traffic lights tank contactor emergency stop normally closed fail-safe interlock timer ton counter ctu siemens allen-bradley rockwell schneider modicon mitsubishi omron abb beckhoff wago unitronics stuxnet triton frostygoop tutorial"),
    ("C# security tutorial (LogonCheck)", "/tutorials#csharp", f"{T} › Code tutorials", "Learn C# on Windows with VS Code and .NET 10: object-oriented analysis, class diagrams, classes, collections, inheritance, safe file reading, PBKDF2 password hashing, debugging", "c# csharp dotnet .net 10 vs code windows logoncheck class object oop uml class diagram inheritance abstract list dictionary exception try catch file pbkdf2 password hash fixedtimeequals 4624 4625 event log brute force debugging breakpoint tutorial"),
    ("JavaScript security tutorial (password and link checker)", "/tutorials#javascript", f"{T} › Code tutorials", "Learn JavaScript on Windows with VS Code and Node.js: input, conditions, loops, arrays, secure random numbers, 2D arrays, functions and objects, and checking links with new URL()", "javascript js node nodejs node.js npm vs code windows password checker passphrase strength reused common password credential stuffing math.random crypto randomint randombytes 2d array access grid least privilege url phishing punycode xn-- look-alike http https readline module mjs tutorial"),
    ("AI security tutorial (LabMate)", "/tutorials#ai", f"{T} › Code tutorials", "Build AI safely in Python with Ollama: prompts, JSON answers, RAG, agents and tools, multi-agent and MCP, prompt injection, guard rails, sandboxes, training a tiny model and LoRA fine-tuning", "ai artificial intelligence llm model ollama gemma python labmate prompt token context window temperature json schema rag retrieval embeddings vector cosine agent agents bot chatbot assistant tool calling function calling multi-agent planner checker mcp model context protocol prompt injection indirect injection owasp llm guard rail guardrails sandbox docker container network none read-only least privilege human in the loop evaluation eval training train neural network numpy loss gradient epoch overfitting data poisoning fine-tune fine-tuning lora peft transformers qwen safetensors modelfile tutorial"),
    ("Router, internet provider and VPN", "/router", f"{D} › Router, provider & VPN", "Router check, UniFi, VPN and DNS leaks", "router isp provider vpn dns unifi wifi"),
    ("Cryptography and encryption standards", "/crypto", f"{D} › Cryptography & encryption standards", "Post-quantum, RSA-4096, P-384, SHA-384; check a public key", "crypto encryption rsa aes sha quantum key certificate"),
    ("Host and accounts", "/hosting", f"{D} › Host & accounts", "Share DeezAI: accounts, roles, hosting on a Pi, VM or server", "host hosting accounts users roles share server"),
    ("Index", "/index", "Index lab (bar at the top)", "Everything DeezAI says on one full-screen wheel: a wedge for each letter A to Z, then Glossary (meanings of terms), Diagrams (charts and diagram guides: UML class, object, use case, activity, sequence, state diagrams, flowcharts, draw.io), Charts and plots (bar, line, scatter, histogram, box plot, heat map, pie, network graph for data mining), Code snippets (Bash and lab commands), Web links, Examples and All entries, with a search box in the middle", "index sphere globe riemann rolodex rolladex wheel spokes letters alphabet search find links web directory contents glossary subjects"),
    ("Is DeezAI safe?", "/trust", f"{D} › Is DeezAI safe?", "DeezAI checks its own code and files", "trust safe self check code"),
    ("Screensaver (tennis)", "/", "Any page: wait a few minutes, press Alt+Shift+T, or ⏻ › Screensaver in the bottom bar", "An old-style tennis game; scroll or press M to choose automatic, 1 player (left or right) or 2 players; Esc to close; turn it on or off, or change the wait, from ⏻ in the bottom bar or its own bar", "screensaver tennis pong game idle play retro arcade power two player 1 player showcase"),
    ("Reading list", "/reading", f"{D} › Reading list, or the spider web on the dashboard", "Articles, recipes and manuals you saved, sorted into slats (venetian blinds); read, keep or remove", "reading list read later articles news recipes manuals saved bookmarks slats blinds web"),
    ("Notepad and safe paste", "/notes", "Dashboard, side menu › Notepad & safe paste", "Private notes; cover personal data before pasting", "notes notepad paste"),
    # Security lab
    ("Security lab", "/security", f"{S} › Security lab", "Security tools on this computer, CVE watch, OWASP for LLMs, key vault", "security tools antivirus defender cve vault owasp"),
    ("Cybersecurity AI guide", "/security#cyberai", f"{S} › Security lab", "Cybersecurity AI tools and what is lawful", "cyber ai lawful tools"),
    ("Security analytics", "/secmine", f"{S} › Security analytics", "Suspicious domains, links and emails; behaviour; alert priority", "phishing domain dga email links analytics"),
    ("CTF corner", "/ctf#start", f"{S} › CTF corner", "Capture the flag: people and scams, toolbox, file inspector, Sandbox", "ctf capture flag sandbox scams decoder hash"),
    ("Red, blue and SOC (Wazuh dashboards)", "/ctf#soc", f"{S} › Red, blue & SOC", "Teams, SOC tiers, Wazuh dashboards", "wazuh soc siem red blue purple team dashboards"),
    ("Pentest hardware: how it works and defences", "/ctf#hak5", f"{S} › Pentest hardware", "Attack gadgets and the ten defences", "pentest hak5 rubber ducky usb defences"),
    ("Kali Linux and VMs", "/ctf#kali", f"{S} › Kali Linux & VMs", "Install Kali; Vagrant; your saved download links", "kali linux vagrant"),
    # Hardware lab
    ("Hardware lab", "/hardware", "Hardware lab (green RAM-stick button at the top)", "XR, AI chips, boards, IoT, ICS, home labs", "hardware"),
    ("XR headsets", "/hardware#xr", f"{H} › XR headsets", "What headsets' AI sees and hears; XR threats", "xr vr ar headset quest vision"),
    ("Compute silicon and AI limits calculator", "/hardware#silicon", f"{H} › Compute silicon & AI limits", "GPU, CPU, NPU cards; which models fit", "gpu cpu npu silicon chip calculator vram"),
    ("Raspberry Pi, Pico and HATs", "/hardware#boards", f"{H} › Pi, Pico & HATs", "Boards, add-ons and their security", "raspberry pi pico arduino hat board"),
    ("Power supplies and PoE", "/hardware#power", f"{H} › Power supplies", "What phones, laptops, PCs and lab boards need, USB-C Power Delivery, ATX rails, PoE classes, and safe fault-finding", "power supply psu charger usb-c power delivery pd epr pps barrel volts amps watts atx 12v rail 24-pin 12v-2x6 80 plus ups poe poe+ 802.3af 802.3at 802.3bt raspberry pi undervoltage multimeter fault find tester green wire fuse"),
    ("Connectors and cables", "/hardware#connectors", f"{H} › Connectors", "Every common plug and socket with a drawing: USB-A, B, C, RJ45, RJ11, fibre, coax, HDMI, VGA, serial, kettle lead and more", "connector connectors plug socket cable male female usb-a usb-b usb-c micro mini lightning thunderbolt rj45 rj11 ethernet phone fibre lc sc sfp coax f-type bnc sma n-type aerial hdmi displayport dvi vga scart jack xlr rca toslink optical serial rs-232 de-9 db-25 parallel ps/2 firewire sata molex m.2 sd card uk plug iec c13 c14 kettle lead cloverleaf figure-8 c19 commando barrel atx header dupont jst terminal m12 rs-485 modbus"),
    ("Cabinets and racks", "/hardware#racks", f"{H} › Cabinets & racks", "19-inch racks from 1U to 47U: sizes, what goes in (switches, servers, KVM, console servers, serial to network, radio and satellite, PDUs, UPS), dual A and B power, planning, heat, weight and security", "rack cabinet 19 inch rack unit 1u 2u 5u 42u 47u rittal vx it ts it apc netshelter vertiv eaton schroff server cabinet wall cabinet open frame two post patch panel switch router firewall kvm ip kvm console server serial device server rs232 rs485 modbus media converter fibre radio repeater satellite modem satcom gnss time server ntp pdu c13 c19 ups ats automatic transfer switch dual power a b feed redundant power supply blanking panel hot aisle cold aisle airflow cage nut bmc idrac ilo ipmi out-of-band"),
    ("Node-RED on a Raspberry Pi", "/hardware#nodered", f"{H} › Node-RED", "Install, flows, Dashboard 2.0, secure it, remote access, example flow", "node-red nodered flow dashboard"),
    ("RF and everyday IoT", "/hardware#iot", f"{H} › RF & everyday IoT", "Smart home and radio devices", "iot rf smart home zigbee"),
    ("How IoT and ICS get hacked", "/hardware#iothack", f"{H} › IoT & ICS hacking", "Who, what, why, where, when, how; incidents; home check", "iot ics hacked mirai stuxnet attack"),
    ("ICS, SCADA and PLCs", "/hardware#ics", f"{H} › ICS, SCADA & PLCs", "Industrial controllers and hardening", "ics scada plc industrial"),
    ("Proxmox lab and clustering", "/cloud#proxmox", f"{H} › VMs, ISOs & Proxmox lab", "Build a lab: nodes, storage, networking, pvecm, QDevice, HA", "proxmox cluster pvecm qdevice ha hypervisor lab"),
    ("Firewall lab (OPNsense, pfSense)", "/hardware#fw", f"{H} › Firewall lab (also under {S})",
     "The firewall list: OPNsense and pfSense compared, VLANs, Suricata IDS/IPS, WireGuard, logs to Wazuh", "firewall firewalls opnsense pfsense vlan suricata ids ips wireguard"),
    ("Small models: guard rails and teaching", "/hardware#slm", f"{H} › Small models & guard rails", "Why small AI models make mistakes, ten guard rails, how to teach and fine-tune them, guard models, DeezAI's specialist helpers", "small model guard rails guardrails hallucination fine-tune finetune lora train teach specialist modelfile llama guard shieldgemma granite guardian unsloth"),
    ("Pentest hardware field guide", "/hardware#hak5", f"{H} › Pentest hardware field guide", "Know USB, network and Wi-Fi attack gadgets when you see them", "pentest hak5 gadget usb wifi pineapple field guide"),
]

STOP = set("a an the is are was where what how do does can i my me to of in on for and or it this that find show open which deezai app page list see get go there".split())


def _words(text):
    return {w for w in re.findall(r"[a-z0-9][a-z0-9\-]+", str(text).lower()) if w not in STOP}


def find(question, n=3):
    """The DeezAI pages that best match a question, best first."""
    q = _words(question)
    q |= {w[:-1] for w in q if w.endswith("s") and len(w) > 4}           # firewalls -> firewall
    if not q:
        return []
    scored = []
    for title, url, how, about, words in SITE:
        t, k, a = _words(title), _words(words), _words(about)
        score = 3 * len(q & t) + 2 * len(q & k) + len(q & a)
        if score:
            scored.append((score, {"title": title, "url": url, "how": how, "about": about}))
    scored.sort(key=lambda x: -x[0])
    best = scored[0][0] if scored else 0
    return [s for sc, s in scored[:n] if sc * 2 >= best]          # drop weak matches next to a strong one


def asks_where(question):
    return bool(re.search(r"\b(where|find|how do i (get|open|go)|which page|which menu|open the|go to|located)\b", str(question).lower()))


def answer(question):
    """A built-in answer to 'where is …' questions, or None."""
    hits = find(question)
    if not hits or not asks_where(question):
        return None
    first = hits[0]
    text = f"{first['title']}: {first['how']}. {first['about']}."
    if len(hits) > 1:
        text += " Also: " + "; ".join(f"{h['title']} ({h['how']})" for h in hits[1:]) + "."
    return text


def for_prompt(question):
    hits = find(question, 5)
    if not hits:
        return ""
    return ("DeezAI pages that may answer this (use these exact names and menu paths if asked where something is):\n"
            + "\n".join(f"- {h['title']}: {h['how']} ({h['url']}). {h['about']}" for h in hits) + "\n")


def search_index():
    """[title, address, description] for the dashboard search."""
    return [[t, u, f"{a} · {h}"] for t, u, h, a, _ in SITE]
