# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The Index's Glossary, Diagrams, Code snippets and Examples (#90).

Gathered only from DeezAI's own pages (deezai/web) and its own lab reference data, never from findings, notes, the
vault or anything else on the computer. Policy for free online help: the Index links to other sites and never
copies their text. Meanings, descriptions and examples here are DeezAI's own short words, and every code snippet
comes from DeezAI's own tutorials and lab guides.
"""
import html
import importlib
import json
import os
import re

from . import appindex

WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")

# ---------------------------------------------------------------------------------------------------------------
# Glossary: the short forms and terms DeezAI's pages use, in plain English, each pointing to where DeezAI covers it.
# Add a line to add a word. Keep meanings to one or two short sentences, in DeezAI's own words.
GLOSSARY = [
    ("Access control list (ACL)", "A list on a file, folder or network port saying who may do what with it.", "/tutorials#orgs"),
    ("Active Directory (AD)", "Microsoft's directory of a company's users, computers and groups, and the rules for them.", "/tutorials#orgs"),
    ("AES", "The standard way to scramble data with a secret key. AES-256 uses a 256-bit key and is the usual strong choice.", "/crypto#keys"),
    ("AGDLP", "A Microsoft rule for permissions: Accounts go in Global groups, those go in Domain Local groups, which get the Permissions.", "/tutorials#orgs"),
    ("Agent (AI agent)", "An AI program that does tasks on its own, such as opening files, running commands or browsing, not only chatting.", "/#agents"),
    ("Airplane mode", "In DeezAI, one switch that stops everything that could reach the internet until you turn it off.", "/#airplane"),
    ("API", "A doorway one program offers so other programs can ask it for things. AI services are usually reached through an API with a key.", "/#brain"),
    ("API key", "A long secret code that lets a program use a paid service in your name. Treat it like a password.", "/#brain"),
    ("ARM", "A family of power-saving processors used in phones, Raspberry Pis and newer laptops.", "/hardware#silicon"),
    ("Augmented reality (AR)", "Pictures laid over your real view, through glasses or a phone camera.", "/hardware#xr"),
    ("Backup", "A second copy of your files kept somewhere else, so one mistake or attack does not lose them.", "/tutorials#orgadmin"),
    ("Bash", "The program that reads commands typed into a Linux terminal. A Bash script is a file of those commands.", "/tutorials#bash"),
    ("BIOS / UEFI", "The small program that starts a computer before the operating system loads.", "/hardware#silicon"),
    ("Bluetooth Low Energy (BLE)", "A low-power kind of Bluetooth used by trackers, watches and smart-home sensors.", "/hardware#iot"),
    ("Botnet", "Many hacked computers or gadgets controlled together, often to flood websites with traffic.", "/hardware#iothack"),
    ("Capture the flag (CTF)", "A security game: solve puzzles and find hidden 'flags' to score points, legally and safely.", "/ctf#start"),
    ("Cloud computing", "Renting computers, storage and services from a provider's data centre instead of owning the machines.", "/cloud#cloud"),
    ("Container", "A program packed with everything it needs, run apart from the rest of the computer. Lighter than a virtual machine.", "/cloud#containers"),
    ("Cookie", "A small note a website stores in your browser, to remember a sign-in, a setting or you.", "/#cookies"),
    ("CPU", "The main processor: the part of the computer that runs programs one instruction at a time, very fast.", "/stats"),
    ("Cron", "The Linux timer that runs a command on a schedule, for example a backup every night.", "/tutorials#bash"),
    ("CSV", "A plain text table: one row per line, with commas between the columns. Spreadsheets open it.", "/lab"),
    ("CUDA", "NVIDIA's way for programs to use its graphics cards for maths, which most AI tools rely on.", "/hardware#silicon"),
    ("CVE", "A public ID number for a known security flaw, such as CVE-2024-1234, so everyone means the same one.", "/security"),
    ("CVSS", "A score from 0 to 10 for how bad a security flaw is.", "/security"),
    ("Data mining", "Finding patterns in large amounts of data, for example spotting unusual logins.", "/secmine"),
    ("DDoS", "Flooding a website or network with so much traffic from many places that it stops working.", "/hardware#iothack"),
    ("DHCP", "The service on your router that hands each device an IP address when it joins the network.", "/router"),
    ("Digital forensics (DFIR)", "Working out what happened after an attack, from logs, disks and memory, and cleaning up.", "/ctf#soc"),
    ("DMZ", "A separate part of a network for servers the internet can reach, kept apart from everything else.", "/hardware#fw"),
    ("DNS", "The internet's phone book: it turns names like example.org into IP addresses.", "/router"),
    ("Docker", "A popular program for building and running containers.", "/cloud#containers"),
    ("EDR", "Endpoint detection and response: security software on each computer that watches for attacks and can react.", "/ctf#soc"),
    ("Encryption", "Scrambling data so only someone with the right key can read it.", "/crypto"),
    ("ESP32", "A cheap, tiny Wi-Fi and Bluetooth computer chip used in many smart gadgets and hobby projects.", "/hardware#boards"),
    ("Fingerprints (in DeezAI)", "The trail an AI program leaves: the files, folders and addresses it has touched.", "/#touched"),
    ("Firewall", "A gatekeeper that allows or blocks network traffic by rules.", "/hardware#fw"),
    ("Firmware", "The software built into a device, such as a router or camera, that runs its hardware.", "/hardware#iot"),
    ("Freeze (in DeezAI)", "Pausing an AI program on your own computer when you press Freeze, until you press Unfreeze.", "/#holding"),
    ("GDPR", "The UK and EU law on personal data: what organisations may collect, keep and share about you.", "/trust"),
    ("GPIO", "The rows of pins on a Raspberry Pi or Pico that switch lights, read buttons and talk to sensors.", "/hardware#boards"),
    ("GPU", "The graphics processor. It does many small sums at once, which is why AI models run fast on it.", "/hardware#silicon"),
    ("Group Policy", "Windows rules set once for many computers or users, such as password length or screen lock time.", "/tutorials#orgs"),
    ("Guard rails", "Rules wrapped around an AI model so it refuses or redirects unsafe requests.", "/hardware#slm"),
    ("Hash", "A short fingerprint of a file or text. Change one letter and the hash changes completely.", "/cloud#verify"),
    ("HAT", "An add-on board that sits on top of a Raspberry Pi's pins, such as a sensor or display board.", "/hardware#boards"),
    ("HBM", "Very fast memory stacked right beside a data-centre GPU.", "/hardware#silicon"),
    ("Hypervisor", "The program that runs virtual machines, such as VirtualBox, VMware or Proxmox.", "/cloud#hypervisors"),
    ("ICS", "Industrial control systems: the computers that run factories, water works and power grids.", "/hardware#ics"),
    ("IDS / IPS", "Intrusion detection (warns about attacks) and intrusion prevention (also blocks them) on a network.", "/hardware#fw"),
    ("Infrastructure as a service (IaaS)", "Renting virtual machines, storage and networks from a cloud and running your own software on them.", "/cloud#cloud"),
    ("IoT", "The internet of things: everyday gadgets on the network, such as cameras, plugs and doorbells.", "/hardware#iot"),
    ("IP address", "A device's number on a network, such as 192.168.56.10, so traffic can find it.", "/router"),
    ("ISO", "A single file holding a whole disc, used to install an operating system in a VM.", "/cloud#isos"),
    ("JTAG / UART", "Test and debug connections on circuit boards. Researchers use them to read a device's firmware.", "/hardware#iothack"),
    ("Kali Linux", "A Linux made for security testing, with many tools ready to use. Run it in a VM.", "/ctf#kali"),
    ("Key size", "How long an encryption key is, in bits. Longer is harder to break.", "/crypto#keys"),
    ("Kubernetes", "A system that runs and looks after many containers across many machines.", "/cloud#cloud"),
    ("LAN / WAN", "Local area network (your home or office) and wide area network (the internet side of your router).", "/router"),
    ("Large language model (LLM)", "An AI model trained on huge amounts of text that writes and answers in words.", "/#paid"),
    ("Least privilege", "Giving each person or program only the access it needs, and no more.", "/tutorials#orgs"),
    ("Linux", "A free operating system family. Ubuntu, Debian and Kali are kinds of Linux.", "/tutorials#bash"),
    ("Local model", "An AI model that runs on your own computer, so your words do not leave it.", "/#brain"),
    ("Log", "A running record a program or system keeps of what happened and when.", "/ctf#soc"),
    ("LoRA", "Long Range radio: slow but reaches kilometres on little power, used by sensors. (Also, in AI, a small add-on that adjusts a model.)", "/hardware#iot"),
    ("LXC", "Linux containers, which Proxmox can run beside full virtual machines.", "/cloud#proxmox"),
    ("MAC address", "A network card's own hardware ID, used on the local network.", "/router"),
    ("Malware", "Software made to harm, spy or take control, such as viruses and ransomware.", "/security"),
    ("Metadata", "Data about data: names, times, sizes and addresses, not the content itself. DeezAI looks only at metadata.", "/trust"),
    ("MFA", "Multi-factor authentication: a password plus a second proof, such as a code on your phone.", "/hosting"),
    ("MITRE ATT&CK", "A public catalogue of the ways attackers work, used to describe and spot attacks.", "/ctf#soc"),
    ("Modbus", "An old, simple language industrial machines use to talk. It has no passwords of its own.", "/hardware#ics"),
    ("MQTT", "A light messaging system smart-home and IoT devices use to send readings.", "/hardware#nodered"),
    ("NAS", "Network-attached storage: a box of disks on your network for shared files and backups.", "/hardware#iot"),
    ("NAT", "How your router lets many home devices share one internet address.", "/router"),
    ("NCSC", "The UK's National Cyber Security Centre, which publishes free, trusted security advice.", "/security"),
    ("NIST", "The US standards body whose security and encryption standards much of the world follows.", "/crypto#keys"),
    ("Node-RED", "A tool for connecting devices and services by drawing flows in the browser.", "/hardware#nodered"),
    ("NPU", "A neural processing unit: a chip part made to run AI models using little power.", "/hardware#silicon"),
    ("Online lookups (in DeezAI)", "The switch that allows DeezAI to use free online services when you ask. Off by default.", "/trust"),
    ("Open source", "Software whose code anyone may read, and usually change and share.", "/trust"),
    ("Organisational unit (OU)", "A folder in Active Directory for grouping users and computers so rules can apply to them.", "/tutorials#orgs"),
    ("OSINT", "Open-source intelligence: what can be learned from public sources.", "/ctf#people"),
    ("OT", "Operational technology: the machines and controllers in industry, as opposed to office IT.", "/hardware#ics"),
    ("OWASP", "A charity that publishes free guides on web and AI security, such as the Top 10 risks.", "/security#cyberai"),
    ("Packet capture (PCAP)", "A recording of network traffic that can be studied later.", "/ctf#start"),
    ("Password manager", "An app that makes and remembers a different strong password for every site.", "/hosting"),
    ("Penetration test (pentest)", "A permitted attack on your own systems to find weaknesses before others do.", "/ctf#hak5"),
    ("Permissions (file)", "Who may read, write or run a file. On Linux: read (r), write (w) and execute (x).", "/tutorials#bash"),
    ("Phishing", "A message pretending to be someone trusted, to trick you into a click, a password or a payment.", "/ctf#people"),
    ("PLC", "Programmable logic controller: the small rugged computer that runs a machine in a factory or plant.", "/hardware#ics"),
    ("Port", "A numbered door on a computer for one kind of network service, such as 443 for secure web pages.", "/router"),
    ("Post-quantum cryptography", "New kinds of encryption designed to stay safe even against future quantum computers.", "/crypto"),
    ("PowerShell", "Windows' command language and terminal, used to manage computers and Active Directory.", "/tutorials#orgs"),
    ("Prompt injection", "Hidden instructions in a page, file or message that try to make an AI do something its user did not ask.", "/security#cyberai"),
    ("Proxmox VE", "A free system for running many virtual machines and containers on your own servers.", "/cloud#proxmox"),
    ("Quantisation", "Shrinking an AI model by storing its numbers with fewer bits, so it needs less memory.", "/hardware#calc"),
    ("RAM", "The computer's working memory. It is fast and is emptied when the power goes off.", "/stats"),
    ("Ransomware", "Malware that locks your files and demands payment.", "/security"),
    ("Raspberry Pi", "A small, cheap computer the size of a card, popular for learning and home projects.", "/hardware#boards"),
    ("Red team / blue team", "Attackers (red) and defenders (blue) in a practice exercise. A SOC is the blue team's daily home.", "/ctf#soc"),
    ("RFID / NFC", "Short-range radio tags used in door cards, bank cards and phone payments.", "/hardware#iot"),
    ("Router", "The box that joins your home network to the internet and directs traffic between them.", "/router"),
    ("RSA", "A widely used public-key method for encryption and signatures. Keys should be 3072 bits or more today.", "/crypto#keys"),
    ("RSS", "A feed a website publishes so a reader app can collect its new articles. DeezAI's Reading list uses them.", "/reading"),
    ("Sandbox", "A sealed space where a program can run without touching the rest of the computer.", "/ctf#start"),
    ("SCADA", "The control and monitoring software for spread-out industrial sites, such as pipelines and power grids.", "/hardware#ics"),
    ("Script", "A text file of commands a program runs from top to bottom.", "/tutorials#bash"),
    ("SDR", "Software-defined radio: a cheap receiver that, with software, can listen across many radio bands.", "/hardware#iot"),
    ("Shebang", "The first line of a script, such as #!/bin/bash, that says which program should run it.", "/tutorials#bash"),
    ("SHA-256", "A widely used hash. Download pages often list it so you can check a file arrived unchanged.", "/cloud#verify"),
    ("SIEM", "Security information and event management: one place that gathers logs and raises alerts.", "/ctf#soc"),
    ("Sigma rule", "A shared, plain-text way to describe what a suspicious log entry looks like, for any SIEM.", "/ctf#soc"),
    ("Small language model (SLM)", "A compact AI model small enough to run on a laptop or a Raspberry Pi.", "/hardware#slm"),
    ("SOC", "Security operations centre: the team, or room, that watches alerts and responds to attacks.", "/ctf#soc"),
    ("Social engineering", "Tricking people, rather than computers, into giving access or information.", "/ctf#people"),
    ("Software as a service (SaaS)", "Using a finished program over the internet, such as webmail, instead of installing it.", "/cloud#cloud"),
    ("SSH", "A secure way to log in to and control another computer over the network, by typing commands.", "/cloud#proxmox"),
    ("Stasis (in DeezAI)", "An AI agent that is waiting and will wake on its own. It keeps its permissions.", "/#agents"),
    ("sudo", "Run one Linux command as the administrator (root). It asks for your password.", "/tutorials#bash"),
    ("Threat intelligence", "Shared knowledge about current attackers, their tools and the signs they leave.", "/secmine"),
    ("TLS", "The encryption behind the padlock in your browser (https).", "/crypto#keys"),
    ("Token (AI)", "A piece of a word that an AI model reads or writes. Limits and prices are counted in tokens.", "/#paid"),
    ("TOPS", "Trillions of operations per second: a rough measure of how much AI work a chip can do.", "/hardware#silicon"),
    ("Tripwire (in DeezAI)", "A decoy file or address that should never be touched. If something touches it, DeezAI tells you.", "/#board"),
    ("Two-factor authentication (2FA)", "See MFA: a password plus a second proof.", "/hosting"),
    ("Ubuntu", "A popular, friendly Linux. The Bash tutorial uses it.", "/tutorials#bash"),
    ("USB", "The common plug for devices. A strange USB stick can pretend to be a keyboard and type commands.", "/hardware#hak5"),
    ("Virtual machine (VM)", "A whole pretend computer running inside your real one, safe to break and reset.", "/cloud#hypervisors"),
    ("VLAN", "A way to split one physical network into separate networks, such as one for cameras and one for laptops.", "/hardware#fw"),
    ("VPN", "An encrypted tunnel for your internet traffic to another network or a provider's server.", "/router"),
    ("VRAM", "The graphics card's own memory. It limits how big an AI model the card can run.", "/hardware#calc"),
    ("Vulnerability", "A weakness in software or setup that an attacker could use.", "/security"),
    ("Wazuh", "A free security monitoring platform with dashboards: a home SOC.", "/ctf#soc"),
    ("WPA2 / WPA3", "The security standards for Wi-Fi passwords and encryption. WPA3 is the newer and stronger.", "/hardware#iot"),
    ("WSL", "Windows Subsystem for Linux: run Linux, such as Ubuntu or Kali, inside Windows.", "/ctf#kali"),
    ("XR / VR", "Extended reality covers virtual reality (a whole made-up world) and mixed or augmented reality.", "/hardware#xr"),
    ("YARA rule", "A pattern that describes what a piece of malware looks like, so tools can find it.", "/ctf#soc"),
    ("Zero-day", "A flaw attackers use before the maker has a fix.", "/security"),
    ("Context window", "How much text an AI model can see at once: your question, the conversation so far and any documents, counted in tokens.", "/tutorials#ai"),
    ("Cosine similarity", "A score for how alike two embeddings are: 1 means the same direction (same meaning), 0 means unrelated.", "/tutorials#ai"),
    ("Data poisoning", "Slipping wrong or mislabelled examples into training data so a model learns to miss an attack or misbehave.", "/tutorials#ai"),
    ("Embedding", "Text turned into a list of numbers that captures its meaning, so similar texts get similar numbers. Used to search notes (RAG).", "/tutorials#ai"),
    ("Epoch", "One pass through all the training data while training a model.", "/tutorials#ai"),
    ("Evaluation set (AI)", "Made-up cases with known right answers, run after every change to measure an AI app instead of guessing.", "/tutorials#ai"),
    ("Fine-tuning", "Training an existing model a little more on your own examples, so it gets better at one job.", "/tutorials#ai"),
    ("GGUF", "A file format for AI models used by llama.cpp and Ollama, often in a smaller (quantised) form.", "/tutorials#ai"),
    ("Gradient", "In training, which way and how much to nudge each weight to make the model less wrong.", "/tutorials#ai"),
    ("Guard rail (AI)", "A check in code around an AI model: on what goes in, what comes out, which tools it may use and how much it may spend.", "/tutorials#ai"),
    ("Hallucination (AI)", "When a model states something false with confidence, such as a made-up name, fact or command.", "/tutorials#ai"),
    ("Human in the loop", "A person must approve before an AI agent takes an action that changes something.", "/tutorials#ai"),
    ("Indirect prompt injection", "Instructions hidden in a document, web page or email that an AI reads, trying to make it act for the attacker.", "/tutorials#ai"),
    ("LLM (large language model)", "An AI model trained on huge amounts of text to predict the next token; the engine behind chat assistants.", "/tutorials#ai"),
    ("Loss (training)", "One number for how wrong a model's answers are; training tries to make it smaller.", "/tutorials#ai"),
    ("Low-rank adaptation (LoRA)", "A cheap way to fine-tune: the model stays frozen and a small add-on (about 0.1% of the weights) is trained.", "/tutorials#ai"),
    ("MCP (Model Context Protocol)", "A standard way to offer tools and data to AI apps. An MCP server runs with your rights, so install only trusted ones.", "/tutorials#ai"),
    ("Multi-agent system", "Several AI agents with different roles, such as a planner, workers and a checker, handing work to each other.", "/tutorials#ai"),
    ("Ollama", "A free program that downloads and runs AI models on your own computer, with a local API on port 11434.", "/tutorials#ai"),
    ("Overfitting", "When a model learns its training examples by heart instead of the pattern, so it does badly on new ones.", "/tutorials#ai"),
    ("RAG (retrieval-augmented generation)", "Finding the notes closest to a question and giving only those to an AI model, so it answers from them with sources.", "/tutorials#ai"),
    ("Safetensors", "A safe file format for model weights: it holds only numbers, unlike pickle files, which can run code when loaded.", "/tutorials#ai"),
    ("Temperature (AI)", "A setting for how adventurous a model's answers are: 0 is the most predictable, higher is more varied.", "/tutorials#ai"),
    ("Token", "A piece of a word. AI models read and write tokens, and limits and costs are counted in them.", "/tutorials#ai"),
    ("Tool calling", "When an AI model asks your program to run a named function with arguments; your program decides whether to.", "/tutorials#ai"),
    ('Rack unit (U)', 'The height measure for 19-inch rack kit: 1U is 44.45 mm (1.75 inches). A 2U server is twice as tall; a full cabinet is often 42U.', '/hardware#racks'),
    ('19-inch rack', 'The standard frame for servers and network kit: front panels 482.6 mm (19 inches) wide, heights counted in rack units.', '/hardware#racks'),
    ('PDU (power distribution unit)', "A rack's power strip, across 1U or upright at the back. Metered ones show the load; switched ones turn outlets off remotely.", '/hardware#racks'),
    ('UPS (uninterruptible power supply)', 'A battery unit that keeps kit running through power cuts, long enough to finish work or shut down safely.', '/hardware#racks'),
    ('ATS (automatic transfer switch)', 'Feeds a device that has one power unit from two supplies, switching to the second in milliseconds if the first fails.', '/hardware#racks'),
    ('A and B power feeds', "Two separate supplies to a rack, so one failed circuit, strip or UPS doesn't stop anything. Each kept under half its rating.", '/hardware#racks'),
    ('KVM switch', 'One keyboard, video screen and mouse shared by many computers. An IP KVM does the same over the network.', '/hardware#racks'),
    ('Console server', "A box of serial ports wired to switches' and routers' setup (console) ports, so you can reach them over the network.", '/hardware#racks'),
    ('Serial device server', 'Turns RS-232, RS-422 or RS-485 serial ports into network connections, so older serial kit can be reached over Ethernet.', '/hardware#racks'),
    ('RS-232 and RS-485', 'Serial links. RS-232 joins two devices over short cables; RS-485 joins many over long ones, as in factories (Modbus RTU).', '/hardware#racks'),
    ('Media converter', 'A small box that joins copper network cable (RJ45) to fibre, to go further or keep buildings electrically separate.', '/hardware#racks'),
    ('Patch panel', "A row of numbered sockets where a building's fixed cables end, so short patch leads can connect them to a switch.", '/hardware#racks'),
    ('Blanking panel', "A plain plate that fills an empty space in a rack, so hot air from the back can't loop round to the front.", '/hardware#racks'),
    ('Hot aisle and cold aisle', 'Racks in rows facing each other, so cool air comes in at the fronts and hot air leaves at the backs into a separate aisle.', '/hardware#racks'),
    ('Cage nut', "A square nut in a spring cage that clips into a rack's square holes, so equipment can be screwed in anywhere.", '/hardware#racks'),
    ('BMC (iDRAC, iLO, IPMI)', "A server's separate management chip and port: it can power the server on and off and show its screen. Never put it online.", '/hardware#racks'),
    ('Out-of-band management', 'Reaching devices by a separate path (a management network or a 4G modem) that still works when the main network is down.', '/hardware#racks'),
    ('SFP module', 'A small plug-in socket module for a switch or router, giving it a fibre or copper port of the speed you choose.', '/hardware#racks'),
    ('Satellite modem', "A rack unit that talks to a satellite dish outside over coax, giving an internet or private link where there's no fibre.", '/hardware#racks'),
    ('GNSS time server', "Takes exact time from GPS or Galileo through a roof antenna and shares it over the network, so every log's time agrees.", '/hardware#racks'),
    ('NTP (Network Time Protocol)', 'How computers set their clocks from a time server over the network. Matching times make logs comparable.', '/hardware#racks'),
]

# ---------------------------------------------------------------------------------------------------------------
# Diagrams: every chart, drawing and picture-like table DeezAI shows, and what it tells you. (page url, what it shows)
DIAGRAMS = [
    ("AI on this device dial", "/", "The rotary dial: one hole per AI program, placed by state (active, sleeping, in stasis, installed, cloud)."),
    ("Reading list news web", "/", "A spider's web: one spoke per reading list slat, with unread news as dots near the middle."),
    ("Function cube", "/", "The Dashboard's front view: today's jobs on the faces of a cube, with an abacus of counts."),
    ("GPU activity sparkline", "/#tracker", "A small line showing how busy the graphics card has been."),
    ("Usage meter", "/#meter", "Minutes each AI app or agent was in use, as bars."),
    ("Usage over time chart", "/stats", "Computer statistics: processor, memory, disk and network use over time, one line each."),
    ("Router client sparklines", "/router#rt", "Upload and download for each device on the router, as tiny lines."),
    ("Explore two columns (scatter plot)", "/lab#analyse", "Data lab: each dot is a row of your data, placed by two columns you pick."),
    ("Correlation grid", "/lab#analyse", "Data lab: how each pair of columns moves together. Teal rise together, amber move opposite."),
    ("Org chart", "/tutorials#orgs", "The made-up company in the Bash and Active Directory tutorial: departments, teams and people."),
    ("Data-mining uses map", "/secmine#p-map", "Where each data-mining method is used in cyber security, and where it is in DeezAI."),
    ("Proxmox words and public cloud words", "/cloud#k-map", "A two-column map from what you call something in your Proxmox lab to its name in a public cloud."),
    ("Container cheat sheet", "/cloud#c-cheat", "The everyday Docker and Podman commands on one card."),
    ("How pentest hardware families fit together", "/ctf#hak5", "The flow from getting in, to listening, to taking control, with the defence for each family."),
    ("How an attack on industry unfolds", "/hardware#iothack", "The usual stages, from getting into office IT to reaching the machines, and where to stop each one."),
    ("Compute silicon and AI limits", "/hardware#silicon", "CPU, GPU and NPU side by side, and which model sizes each can run."),
    ("AI limits calculator", "/hardware#calc", "How much memory a model needs at each size and precision."),
    ("Index wheel", "/index", "This wheel: a wedge for every letter, then the sections inside each letter."),
]

# Examples: reference data keys that hold worked or real-world examples, and the page each sits on
EXAMPLE_KEYS = ("example", "examples")
_HOME = {"hwlab": "/hardware", "slmguide": "/hardware#slm"}


def _page(name):
    """One of DeezAI's own page files, by name (never any other file)."""
    if name not in appindex.PAGES:
        return ""
    try:
        with open(os.path.join(WEB, name + ".html"), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def _lang(code):
    if re.search(r"\b(Get|Set|New|Add|Import|Move|Remove)-[A-Z]", code):
        return "PowerShell"
    if re.search(r"^\s*(title|detection|logsource):", code, re.M):
        return "YAML (Sigma rule)"
    if re.search(r"\brate\(|_total\b|\[1m\]", code):
        return "PromQL"
    if code.lstrip().startswith(("wsl ", "winget ")):
        return "Windows terminal"
    return "Bash"


# The tutorials on the Code editors page (#73): (JSON block id, section, language). Add a line for each new tutorial.
TUTORIALS = [("btData", "/tutorials#bash", "Bash"), ("pyData", "/tutorials#python", "Python"), ("cssData", "/tutorials#htmlcss", "HTML and CSS"), ("scadaData", "/tutorials#scada", "SCADA"), ("csData", "/tutorials#csharp", "C#"), ("jsData", "/tutorials#javascript", "JavaScript"), ("aiData", "/tutorials#ai", "Python (AI)")]


def _tutorials():
    out = []
    for block, url, lang in TUTORIALS:
        out += _tutorial(block, url, lang)
    return out


def _block_lang(label, lang):
    """The language of one tutorial block, from its heading: PowerShell commands, a made-up data file, or the tutorial's own language."""
    if "PowerShell" in label:
        return "PowerShell"
    if "Modelfile" in label:
        return "Ollama Modelfile"
    if label.startswith("File: ") and re.search(r"\.(log|txt|csv|jsonl?|md)\b", label):
        return "Text"
    if ".cs " in label or label.endswith(".cs") or ".cs (" in label:
        return "C#"
    if ".mjs" in label:
        return "JavaScript (Node.js)"
    if "Mermaid" in label:
        return "Mermaid (for draw.io)"
    if ".css" in label:
        return "CSS"
    if ".html" in label:
        return "HTML"
    if "Console" in label:
        return "JavaScript (browser console)"
    if "developer tools" in label:
        return "Developer tools"
    if "structured text" in label.lower() or label.endswith(".st (structured text)"):
        return "Structured text (IEC 61131-3)"
    if "PSM" in label or ".py" in label:
        return "Python"
    if "Ubuntu" in label:
        return "Bash"
    return lang


def _tutorial(block, url, lang):
    """Every code block in one tutorial on the Code editors page."""
    m = re.search(r'<script type="application/json" id="%s">(.*?)</script>' % re.escape(block), _page("tutorials"), re.S)
    try:
        steps = json.loads(m.group(1)) if m else []
    except ValueError:
        return []
    out = []
    for s in steps:
        blocks = [b for b in s.get("body", []) if b and b[0] == "code"]
        for n, b in enumerate(blocks, 1):
            label = b[1] if len(b) > 1 else ""
            lines = b[2] if len(b) > 2 else []
            code = "\n".join(str(row[0]) for row in lines if row)
            if not code.strip():
                continue
            name = s["title"] + (f": {label[6:]}" if label.startswith("File: ") else f" ({n})" if len(blocks) > 1 else "")
            out.append({"term": name, "kind": "code", "url": url, "what": f"{s.get('part', '')}. {s.get('goal', '')}".strip(". "),
                        "code": code, "lang": _block_lang(label, lang)})
    return out


def _page_blocks():
    """The command blocks (<pre>) written into DeezAI's pages, named by the heading above them."""
    out = []
    for name, url in appindex.PAGES.items():
        text = _page(name)
        for m in re.finditer(r"<pre\b([^>]*)>(.*?)</pre>", text, re.S):
            attrs, body = m.group(1), m.group(2)
            if re.search(r'\bid="', attrs) or "hidden" in attrs:
                continue                                     # an output box the page fills in, not a snippet
            code = html.unescape(re.sub(r"<[^>]+>", "", body)).strip("\n")
            if not code.strip() or code.lstrip().startswith("# your"):
                continue
            before = text[:m.start()]
            sec = re.findall(r'<section[^>]*\bid="([^"]+)"', before)
            heads = re.findall(r"<h[23][^>]*>(.*?)</h[23]>", before, re.S)
            head = html.unescape(re.sub(r"<[^>]+>", "", heads[-1])).strip() if heads else appindex.NAMES.get(url, url)
            first = next((ln.split("#")[0].strip() for ln in code.splitlines() if ln.split("#")[0].strip()), "")
            u = url if not sec else (f"/#{sec[-1]}" if url == "/" else f"{url}#{sec[-1]}")
            out.append({"term": f"{head}: {first[:48]}" if first else head, "kind": "code", "url": u, "what": head,
                        "code": code, "lang": _lang(code)})
    return out


def _named(x):
    return next((str(x[k]) for k in ("title", "step", "name", "label") if isinstance(x.get(k), str) and x[k]), "")


def _commands(x, url, ctx, out):
    """Every command in the lab guides, named by its own title or the nearest named thing above it."""
    if isinstance(x, dict):
        here = _named(x) or ctx
        cmd = x.get("cmd")
        if isinstance(cmd, str) and cmd.strip():
            if isinstance(x.get("args"), str):                 # the org tool: a sub-command with its arguments
                out.append({"term": f"manage_org.sh {cmd}", "kind": "code", "url": "/tutorials#orgadmin",
                            "what": str(x.get("what", ""))[:200] + (f" Active Directory: {x['ad']}." if x.get("ad") else ""),
                            "code": f"sudo manage_org.sh {cmd} {x['args']}".strip(), "lang": "Bash"})
            else:
                what = next((str(x[k]) for k in ("text", "what", "how") if isinstance(x.get(k), str) and x[k]), "")
                out.append({"term": here or cmd.splitlines()[0][:48], "kind": "code", "url": url, "what": what[:200],
                            "code": cmd.strip("\n"), "lang": _lang(cmd)})
        for k, v in x.items():
            _commands(v, url, here, out)
    elif isinstance(x, (list, tuple)):
        for v in x:
            _commands(v, url, ctx, out)


def _examples(x, url, ctx, out):
    if isinstance(x, dict):
        here = _named(x) or ctx
        for k in EXAMPLE_KEYS:
            v = x.get(k)
            if isinstance(v, str) and v:
                out.append({"term": (here or v)[:80], "kind": "example", "url": url, "what": v[:260]})
            elif isinstance(v, list):
                for e in v:
                    if isinstance(e, (list, tuple)) and len(e) == 2 and all(isinstance(t, str) for t in e):
                        out.append({"term": e[0], "kind": "example", "url": url, "what": e[1][:260]})      # a worked question and its answer
                    elif isinstance(e, dict) and "params_b" in e:
                        out.append({"term": f"A {e['params_b']:g}B model's memory", "kind": "example", "url": "/hardware#calc",
                                    "what": f"About {e.get('q4_gb')} GB at 4-bit and {e.get('fp16_gb')} GB at 16-bit (FP16)."})
        for k, v in x.items():
            if k not in EXAMPLE_KEYS:
                _examples(v, url, here, out)
    elif isinstance(x, (list, tuple)):
        for v in x:
            _examples(v, url, ctx, out)


def _reference(walk):
    """Walk every lab guide that search reads, with each part's own page."""
    out = []
    for mod, fn, args, where, leave in appindex.DATA:
        try:
            data = getattr(importlib.import_module("deezai." + mod), fn)(*args)
        except Exception:
            continue                                            # a missing guide must not break the Index
        for key, value in (data.items() if isinstance(data, dict) else []):
            target = where.get(key) or where.get("*")
            if key in leave or not target:
                continue
            walk(value, target, "", out)
    return out


def entries():
    """Every glossary word, diagram, code snippet and example, as Index entries (term, kind, url, what, code)."""
    out = [{"term": t, "kind": "glossary", "url": u, "what": w} for t, w, u in GLOSSARY]
    out += [{"term": t, "kind": "diagram", "url": u, "what": w} for t, u, w in DIAGRAMS]
    seen, code = set(), []
    for e in _tutorials() + _page_blocks() + _reference(_commands):
        sig = " ".join(e["code"].split())
        if sig not in seen:                                     # the SOC guide appears twice in the data: keep one copy
            seen.add(sig)
            code.append(e)
    out += code
    ex, seen = _reference(_examples), set()
    out += [e for e in ex if not (e["term"] in seen or seen.add(e["term"]))]
    return out
