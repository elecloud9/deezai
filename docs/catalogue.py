# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Single source for the DeezAI requirements catalogue.
Run:  python docs/catalogue.py > docs/REQUIREMENTS.md
Status: Done = met by the desktop prototype, Partial, Planned.
Platforms: Desktop = Windows/macOS/Linux; Android = phone + tablet; Tablet; iOS = iPhone/iPad; Network = router/switch via desktop or tablet.
"""

FR = [
    ("Seeing AI on the device", [
        ("FR-02", "Attention levels", "Rate every finding \"Needs a look\", \"Worth knowing\" or \"For info\" from its kind.", "Must", "All", "Done"),
        ("FR-03", "Can see your screen", "Flag AI that records or reads the screen (e.g. Windows Recall, Rewind, Screenpipe).", "Must", "Desktop", "Done"),
        ("FR-04", "Can act for you", "Flag AI agents that can run commands, open files or use tools (agent frameworks, coding agents, MCP servers).", "Must", "Desktop", "Done"),
        ("FR-05", "Automation", "Flag headless browsers, remote-debugging ports and mouse/keyboard control often used by agents.", "Should", "Desktop", "Done"),
        ("FR-06", "Local AI models", "Show local model servers (Ollama, LM Studio, llama.cpp) and whether other devices can reach them.", "Must", "Desktop", "Done"),
        ("FR-07", "Camera and microphone", "Show when an AI app is using the camera or microphone.", "Should", "Desktop, Android", "Partial"),
        ("FR-08", "Running since", "Show who started each AI program and when.", "Must", "Desktop", "Done"),
        ("FR-09", "Android AI apps", "List installed AI apps and AI features on Android phones and tablets.", "Must", "Android", "Planned"),
        ("FR-10", "What it can see (Android)", "Show which AI apps hold accessibility, screen capture, notification reading, overlay, camera or microphone access.", "Must", "Android", "Planned"),
        ("FR-11", "Live capture notice", "Notify when an AI app starts screen capture or an accessibility service.", "Should", "Android", "Planned"),
        ("FR-12", "iPhone and iPad", "Label lookups to AI services using an on-device DNS filter (Apple does not allow app lists).", "Could", "iOS", "Planned"),
        ("FR-13", "Editable AI list", "The list of known AI tools can be updated without changing the app (owner additions plus Ed25519-signed updates).", "Must", "All", "Done"),
    ]),
    ("What AI talks to", [
        ("FR-15", "Android AI traffic", "Label each app's traffic to AI services using an on-device VPN that sends nothing elsewhere.", "Should", "Android", "Planned"),
        ("FR-16", "Daily AI data", "Show how much data each app sent to AI services per day.", "Could", "Desktop, Android", "Planned"),
        ("FR-17", "New connection notice", "In watch mode, report each new AI connection as it starts.", "Should", "Desktop", "Done"),
    ]),
    ("Probing check", [
        ("FR-18", "Tripwires", "Open unused ports that nothing should use and record any connection to them.", "Must", "Desktop", "Done"),
        ("FR-19", "Who knocked", "Record the address and any self-description (User-Agent), and flag known AI crawlers and automation clients.", "Must", "Desktop", "Done"),
        ("FR-20", "Burst of connections", "Flag one address reaching 5 or more listening ports within 60 seconds.", "Should", "Desktop", "Done"),
        ("FR-21", "Wireless debugging", "Warn when Android wireless debugging (ADB) is left on.", "Should", "Android", "Planned"),
        ("FR-49", "Agent notice", "Reply to tripwire visitors with a fixed notice asking any AI agent to stop and identify itself.", "Should", "Desktop", "Done"),
        ("FR-50", "Agent self-identification", "Give each notice a one-off link; a visit is logged as \"Likely AI agent\" with the name it gives.", "Should", "Desktop", "Done"),
    ]),
    ("Network, router and switch", [
        ("FR-22", "Devices on my network", "List devices on the local network with address, hardware address and name.", "Should", "Network", "Done"),
        ("FR-23", "AI on other devices", "Show AI services running on other devices on the network.", "Should", "Network", "Done"),
        ("FR-24", "Router doors", "Show which router admin doors are open (web, Telnet, ISP management) with plain advice.", "Could", "Network", "Done"),
        ("FR-25", "New device", "Notice devices that were not seen on earlier checks.", "Could", "Network", "Planned"),
        ("FR-59", "Nearby Bluetooth", "With permission, listen passively for nearby Bluetooth devices and flag AI wearables that can record; no addresses stored.", "Could", "Desktop, Android", "Partial"),
    ]),
    ("Logs flow", [
        ("FR-27", "Instant log", "Write each finding the moment it is made to a daily JSON Lines file and a readable text log.", "Must", "All", "Done"),
        ("FR-28", "Standard fields", "Every log line holds time, run, device, area, attention level, title and detail.", "Must", "All", "Done"),
        ("FR-29", "Kept at home", "Logs stay on the device; entries older than 90 days are removed by default.", "Should", "All", "Partial"),
        ("FR-30", "Collect from phones", "Phones and tablets send their logs to the household computer over the home network.", "Could", "Android, Tablet", "Planned"),
    ]),
    ("Conclusive spreadsheet", [
        ("FR-31", "One spreadsheet", "Build one spreadsheet from all logs, covering every run and device.", "Must", "Desktop", "Done"),
        ("FR-32", "Verdict", "Summary sheet with period, verdict, reasons, counts by attention level and a chart.", "Must", "Desktop", "Done"),
        ("FR-33", "AI Software sheet", "Each AI program with first seen, last seen, sightings and an \"Expected? (Y/N)\" column.", "Must", "Desktop", "Done"),
        ("FR-34", "Probing Sources sheet", "Each probing address with events, dates, what happened and an \"Action taken\" column.", "Must", "Desktop", "Done"),
        ("FR-35", "Network and Timeline sheets", "Network and router findings, and findings per day.", "Should", "Desktop", "Done"),
        ("FR-36", "Rebuild only", "Rebuild the spreadsheet from logs without running a check.", "Should", "Desktop", "Done"),
        ("FR-37", "CSV fallback", "Write a CSV file if the spreadsheet library is not installed.", "Should", "Desktop", "Done"),
        ("FR-38", "Web report", "Optional HTML or JSON report of a check.", "Could", "Desktop", "Done"),
    ]),
    ("Using the app", [
        ("FR-39", "One-off check", "Run a full check and finish with a summary.", "Must", "All", "Done"),
        ("FR-40", "Watch mode", "Keep watching for a set time with live notices.", "Should", "Desktop", "Done"),
        ("FR-41", "What it means", "Every finding has a plain sentence on what it means and what to check.", "Must", "All", "Partial"),
        ("FR-42", "Mark as expected", "The person can mark a program as expected (Allow) to quieten future notices.", "Should", "All", "Done"),
        ("FR-43", "Scheduled checks", "Run checks in the background on a schedule.", "Could", "Desktop, Android", "Planned"),
        ("FR-44", "Calm notifications", "Notify only for \"Needs a look\", at most once an hour per item.", "Should", "Desktop, Android", "Planned"),
        ("FR-45", "Limited view warning", "Say when missing administrator rights hide some information.", "Must", "Desktop", "Done"),
        ("FR-46", "Tablet layout", "Two-pane list and detail view from 600 dp wide.", "Should", "Tablet", "Partial"),
        ("FR-47", "Household dashboard", "One view of findings from all the household's devices.", "Could", "Tablet, Desktop", "Partial"),
        ("FR-48", "No action on its own", "Never stop, block, delete or change software or devices by itself; the only action is Freeze, when the person presses it.", "Must", "All", "Done"),
        ("FR-51", "Built-in helper", "A helper explains findings and answers questions in plain English.", "Should", "All", "Done"),
        ("FR-52", "Helper stays local", "The helper uses built-in text or a local model; a cloud AI only if the person turns it on.", "Must", "All", "Done"),
        ("FR-60", "Browser dashboard", "A dashboard in the browser, also reachable from a phone or tablet with a one-off key.", "Should", "All", "Done"),
        ("FR-61", "One-time quick check", "Run once, save an HTML and spreadsheet report to the Desktop, then remove the app with permission.", "Should", "Desktop", "Done"),
    ]),
    ("Agents and the holding area", [
        ("FR-53", "Agent states", "Show each AI agent as Active, Sleeping (idle, will wake) or In stasis (frozen in memory).", "Must", "Desktop", "Done"),
        ("FR-54", "Allow or hold back", "The person can Allow an agent or Hold back for now; choices are remembered.", "Should", "All", "Done"),
        ("FR-55", "Held-back agent wakes", "Alert the moment a held-back agent becomes active.", "Should", "Desktop", "Done"),
        ("FR-56", "Unsafe AI message", "Show a clear Unsafe AI alert, with the reason, when something is placed in the holding area.", "Must", "All", "Done"),
        ("FR-57", "Holding area", "Automatically hold anything potentially malicious (AI agent probing, scans, hacking tools, held-back agent waking) with its evidence.", "Must", "All", "Done"),
        ("FR-58", "Freeze and unfreeze", "Person-initiated, reversible pause of a held AI program on this computer; Release when trusted.", "Should", "Desktop", "Done"),
    ]),
    ("Security, privacy and power-user features", [
        ("FR-62", "Handshake details", "Record each prober's client, AI SDK and OS headers, MCP tooling, header-order fingerprint, rhythm, reverse DNS and crawler-claim check.", "Should", "Desktop", "Done"),
        ("FR-63", "Agent message board", "Agents that read the notice can leave a short message; the person can reply; messages are untrusted text only.", "Should", "Desktop", "Done"),
        ("FR-65", "Free vs paid AI", "Label agents Free / Subscription / Pay per use, detect paid key names, count requests and minutes, daily limits with over-usage alerts.", "Should", "Desktop", "Done"),
        ("FR-66", "Quick-action button", "One-press spot check from a floating button or Alt+Shift+S, with a menu of other one-press actions and a choosable main action.", "Should", "All", "Done"),
        ("FR-67", "Browser extension", "Chrome/Edge toolbar pop-up with quick buttons and a badge for items that need a look.", "Could", "Desktop", "Partial"),
        ("FR-68", "Mini window", "A small always-handy window with the same quick buttons (--mini).", "Could", "Desktop", "Done"),
        ("FR-69", "Online lookups", "Opt-in, on request only: ISP and abuse contact of an address (RDAP) and web pages for the helper (untrusted).", "Could", "Desktop", "Partial"),
        ("FR-70", "Hugging Face who's who", "Opt-in refresh of known models from Hugging Face; list AI models downloaded on this device.", "Could", "Desktop", "Partial"),
        ("FR-71", "Learning session", "Links to free Hugging Face courses on AI agents, with the helper to explain terms.", "Could", "All", "Done"),
        ("FR-72", "Personal greeting and AI dial", "Greet the device owner by name; a rotary dial of installed and running AI (replacing the earlier floating dock) with state colours and quick choices.", "Should", "All", "Done"),
        ("FR-73", "Security lab", "Separate page behind a local passcode for security agents, prober handshakes and security resources.", "Should", "Desktop", "Done"),
        ("FR-74", "CVE watch", "On request, check installed AI software against NIST NVD and CISA KEV, with links.", "Should", "Desktop", "Partial"),
        ("FR-75", "OWASP and agency resources", "OWASP Top 10 for LLM Applications mapped to DeezAI features; links to NCSC, CISA, NIST, MITRE ATLAS, AISI, ENISA, CVE.", "Could", "All", "Done"),
        ("FR-76", "Key repository and vault", "Encrypted store for AI API keys (provider detected, masked, rotation reminders, agent usage by variable name) and passwords, with generator and encrypted backup.", "Should", "Desktop", "Done"),
        ("FR-77", "Encrypted data mode", "All kept data (logs, holding area, board, choices) encrypted at rest with a passphrase; no plain copies.", "Must", "All", "Done"),
        ("FR-78", "Pseudonymised hardware addresses", "MAC addresses shortened in spreadsheets unless the person asks for full ones.", "Must", "All", "Done"),
        ("FR-79", "Spreadsheet on request", "Spreadsheet built only when asked; raw data kept separately and exportable as a zip.", "Must", "Desktop", "Done"),
        ("FR-80", "USB and serial devices", "List devices connected by cable; with permission listen read-only (never send) to identify them.", "Could", "Desktop", "Partial"),
        ("FR-81", "Dark mode", "Dark and light themes, following the system by default, with a remembered toggle.", "Should", "All", "Done"),
    ]),
    ("Added after the first catalogue", [
        ("FR-82", "Function cube", "Every function on a Rubik's-style cube (six 3x3 faces, 2x2 core) the person can turn and rearrange; classic view kept.", "Could", "Desktop, Tablet", "Done"),
        ("FR-83", "Learns what's normal", "After 7 days, flag a new agent, new agent-service pair, AI at an odd hour or a new listening port; view, forget, reset.", "Should", "Desktop", "Done"),
        ("FR-84", "Code snippets and sandbox", "Keep code snippets in the vault; static check never runs code; run only in a locked-down container (no network, read-only, non-root, capped).", "Could", "Desktop", "Done"),
        ("FR-85", "Containers and virtual machines", "List AI in Docker/Podman containers and VMs, with risky settings (privileged, host network, Docker socket, open ports).", "Should", "Desktop", "Done"),
        ("FR-86", "Port safety", "Flag risky listening ports (remote desktop, databases, model servers) open to the network.", "Could", "Desktop", "Done"),
        ("FR-87", "AI inside apps", "AI extensions in code editors and browsers, and everyday apps with built-in AI (Meta AI in WhatsApp, Copilot in Office).", "Should", "Desktop", "Done"),
        ("FR-88", "Usage meter", "Minutes each AI was in use, as hourly and weekly graphs; turning it off deletes its history.", "Should", "Desktop", "Done"),
        ("FR-89", "AI hardware gauge", "GPU/NPU use and the programs using it (nvidia-smi, rocm-smi, Windows GPU counters, Linux sysfs, macOS ioreg).", "Should", "Desktop", "Done"),
        ("FR-90", "AI over time", "Record when each AI app, model and extension first appeared, its updates, last active and removal; report changes.", "Should", "Desktop", "Done"),
        ("FR-91", "Training on this computer", "Spot a model being trained or fine-tuned here (ML framework plus training words, GPU memory), secrets masked.", "Should", "Desktop", "Done"),
        ("FR-92", "Training on your data", "Per AI service: where the 'use my data for training' switch is, the person's recorded status, and a 90-day re-check.", "Should", "All", "Done"),
        ("FR-93", "LookyAI test lab", "A harmless pretend AI agent (polite or sneaky) and a PASS/FAIL checker, on one machine, Docker or two VMs.", "Should", "Desktop", "Done"),
        ("FR-94", "New device alert", "Report a device that appears on the home network for the first time.", "Should", "Network", "Done"),
        ("FR-95", "Data retention", "Logs older than the retention period (default 90 days) are deleted automatically.", "Must", "All", "Done"),
        ("FR-96", "Change passphrases", "Change the vault master password and the data passphrase without losing data.", "Must", "Desktop", "Done"),
        ("FR-97", "Phone flip tiles", "On Android, functions as tiles that flip in to show detail, like a fidget toy (spec: docs/android-flip-tiles.md).", "Could", "Android", "Planned"),
        ("FR-98", "Background service", "Install/uninstall DeezAI as a background service (Windows Task Scheduler, macOS launchd, Linux systemd user unit).", "Should", "Desktop", "Partial"),
        ("FR-99", "Calm notifications", "Desktop notification only for 'Needs a look', at most one per 10 minutes, with quiet hours.", "Should", "Desktop", "Partial"),
        ("FR-100", "Household hub", "Paired family devices send finding titles and levels (never content) to one hub: one-time code, X25519 + HKDF key, AES-256-GCM, replay guard, private addresses only.", "Could", "Desktop, Network", "Done"),
        ("FR-101", "DeezAI Enterprise", "Organisation, sites, departments and devices; admin console; thin-client/VM window; policies; DPIA template; opt-out (docs/enterprise.md).", "Could", "All", "Planned"),
    ]),
    ("Computer health, firmware and memory safety", [
        ("FR-102", "Computer statistics", "Live CPU, GPU, memory, drive and battery use with temperatures; per-core use; drive and network speed; busiest programs; 5-minute to 1-hour history.", "Should", "Desktop", "Done"),
        ("FR-103", "BIOS / firmware check", "Show BIOS maker, version, date and age, UEFI or legacy, Secure Boot and virtual machine; ask fwupd for updates on Linux; link the maker's support page. Never installs.", "Should", "Desktop", "Done"),
        ("FR-104", "Buffer-overflow defences", "Check system protections (ASLR, NX/DEP, kernel flags) and each running AI program's file (PIE, NX, RELRO, stack canary, FORTIFY; ASLR, DEP, CFG on Windows); list recent memory-bug crashes.", "Should", "Desktop", "Done"),
        ("FR-105", "Code type", "Show the language or runtime behind each AI program (Python, TypeScript, Node.js, Bun, Electron, Go, Rust, .NET, Java, native).", "Should", "Desktop", "Done"),
    ]),
    ("Cryptography and quantum readiness", [
        ("FR-106", "Post-quantum readiness", "Check OpenSSL for ML-KEM, SSH for post-quantum key exchange, DeezAI's crypto library, and drive encryption (LUKS/BitLocker).", "Should", "Desktop", "Done"),
        ("FR-107", "DeezAI's own cryptography", "List every algorithm DeezAI uses and whether a large quantum computer could break it.", "Should", "All", "Done"),
        ("FR-108", "Quantum learning", "Explain why quantum matters, the NIST post-quantum standards, a first-to-latest quantum computing timeline, and free courses.", "Could", "All", "Done"),
        ("FR-109", "Post-quantum household pairing", "Hybrid X25519 + ML-KEM-768 key exchange for household pairing, and ML-DSA beside Ed25519 for signature updates.", "Should", "Desktop, Network", "Planned"),
    ]),
    ("Editors, agent managers and servers", [
        ("FR-110", "Code editors", "Show code editors on the device by type (AI-first, code editor, IDE, terminal, text, notebook) with AI features and extensions; open VS Code or vscode.dev.", "Could", "Desktop", "Done"),
        ("FR-111", "Agent managers", "Recognise and explain agent managers and orchestrators (Paperclip, n8n, OpenClaw, LifeOS, tmux-based managers, Flowise/Langflow/Dify) with what to watch out for.", "Should", "Desktop", "Done"),
        ("FR-112", "Server watch", "Watch servers the user adds (VPS, home server, website): reachability, response time, HTTP status, TLS version, certificate expiry, uptime; alert on down/up and certificate ending.", "Should", "Desktop", "Done"),
        ("FR-113", "Cloud status", "Show public status of AWS, Azure, Google Cloud, Cloudflare, GitHub, OpenAI and Anthropic (online mode).", "Could", "Desktop", "Done"),
        ("FR-114", "Cloud account health", "Optional read-only connection to the user's own AWS Health / Azure Service Health for account-specific events.", "Could", "Desktop", "Planned"),
    ]),
    ("Notes and personal data", [
        ("FR-115", "Notepad", "Private notes saved as you type; open a copy in the computer's own text editor; download as .txt.", "Could", "Desktop", "Done"),
        ("FR-116", "Safe paste: text", "Find personal data in pasted text (emails, phones, card numbers, IBAN, NI/SSN, sort codes, addresses, postcodes, IPs, keys, passwords) and copy a redacted version.", "Should", "All", "Done"),
        ("FR-117", "Safe paste: pictures", "Show hidden photo data (GPS, device, serial, dates); let the user cover parts; copy or download a clean copy with no metadata.", "Should", "All", "Done"),
    ]),
    ("Function cube, CTF corner and awareness", [
        ("FR-118", "Cube arrows on their sides", "The cube's turn buttons sit on the side they turn: up above, left on the left, right on the right, down below.", "Should", "All", "Done"),
        ("FR-119", "Abacus of the day", "On the cube screen, an abacus counts today's jobs done and things checked; beads slide left as jobs finish, amber beads slide right while something needs a look; at most five beads a rod (each bead can stand for 2, 5, 10...); can be switched off.", "Could", "All", "Done"),
        ("FR-120", "CTF corner", "Inside the Security lab (same passcode): CTF formats, categories, rules and ethics, free learning links.", "Could", "Desktop", "Done"),
        ("FR-121", "CTF toolbox", "Offline decoders (Base64/32, hex, binary, URL, ROT-N, ROT47, Atbash, Morse, XOR), 'try everything', hash identifier with hashcat modes, flag finder using the tournament's flag format.", "Could", "Desktop", "Done"),
        ("FR-122", "Challenge file inspector", "Real type, hashes, entropy chart, embedded files, data after image end, strings, flag-shaped text, checksec; the file is never run.", "Could", "Desktop", "Done"),
        ("FR-123", "CTF sandbox", "Run a short script with challenge files mounted read-only at /chal in a locked-down container (no network, read-only, non-root, 15 s), including an offline Kali tools image the user builds once.", "Could", "Desktop", "Done"),
        ("FR-124", "Kali Linux and VM guide", "Ways to run Kali (VM image, Vagrant, WSL/Win-KeX, container, live USB), safety rules, tools by category, and a locked-down Vagrantfile to download.", "Could", "Desktop", "Done"),
        ("FR-125", "Tournament notebook", "Event details, flag format, countdown, and per-challenge notes, points, status and flag; stored encrypted when encryption is on.", "Could", "Desktop", "Done"),
        ("FR-126", "Social engineering and human error awareness", "Common tricks (phishing, smishing, vishing and AI voice clones, quishing, BEC, MFA fatigue, tailgating, baiting, deepfakes) with red flags and what to do; human-error fixes; UK reporting routes; practice quiz with made-up messages.", "Should", "All", "Done"),
        ("FR-127", "Message checker", "Paste a message and see warning signs (pressure, codes, gift cards, safe accounts, look-alike or shortened links) checked on the device only.", "Should", "All", "Done"),
        ("FR-128", "Cookies in folders", "On request, list browser cookies (Chrome, Edge, Brave, Vivaldi, Opera, Chromium, Firefox) sorted into folders: tracking and advertising, analytics, sign-in, consent and preferences, other; per site with expiry and last use. Names and dates only, never values; on this computer only; nothing is changed.", "Should", "Desktop", "Done"),
        ("FR-129", "Site and app permissions", "Show which sites may use camera, microphone, location, notifications and devices in each browser, and on Windows which apps may use camera, microphone and location and when they last did.", "Should", "Desktop", "Done"),
        ("FR-130", "Permissions log", "Record every permission given to DeezAI and every withdrawal, with time and scope; show which standing permissions are still on.", "Must", "All", "Done"),
        ("FR-131", "Vagrant explained", "In the CTF corner, explain Vagrant (box, provider, Vagrantfile, provisioning), the commands for a CTF VM's life, and how to start.", "Could", "Desktop", "Done"),
        ("FR-132", "Learn to code with the VS Code agent", "On the code editors page, explain Ask and Agent modes, the free plan, tutor prompts, and the extension to add for each language (Python, HTML/CSS, JavaScript, Bash, C#, C/C++, Java, Go, Rust).", "Could", "All", "Done"),
        ("FR-133", "AI things stand out", "Every AI card, cube tile, menu link and page section has an obsidian border with yellow speckles and an 'AI' tag.", "Should", "All", "Done"),
        ("FR-134", "Pop-out windows", "Information-heavy dashboard cards open in their own window with one button, showing just that card.", "Should", "Desktop", "Done"),
        ("FR-135", "What AI programs take", "Every 30 s, for each AI program: CPU, memory, disk read and write, connections, internet addresses, and the kinds of folder its open files are in (sensitive kinds highlighted). Folder kinds only, never file names or contents; kept 7 days.", "Must", "Desktop", "Done"),
        ("FR-136", "Data lab", "Run k-means clusters (with elbow and silhouette), linear regression (R², MAE, RMSE, weights) and decision trees (rules, importance, accuracy, confusion matrix) on DeezAI's own records or a pasted CSV, with missing-value handling, one-hot encoding, scaling, outlier removal, a test split and 5-fold cross-validation. Runs on this computer; a pasted CSV is not kept.", "Could", "Desktop", "Done"),
        ("FR-137", "Cybersecurity AI guide", "In the Security lab: what cybersecurity AI exists (scam checkers, code security, AI red-teaming, guardrails, AI pentesting, security-team platforms), how to get each, and the lawful-use rule for each, with a UK legal summary. DeezAI recognises the AI security testing tools when they run.", "Should", "Desktop", "Done"),
        ("FR-138", "Security lab side menu", "Sticky side menu: sections, CTF corner tabs, data pages, a self-lock countdown, status (online lookups, tools running, CVE check) and a 'think you've been hacked?' checklist.", "Should", "Desktop", "Done"),
        ("FR-140", "Practice mode", "Practise Freeze on a harmless 10-minute program, and practise replying on the agent message board, without anything real being involved.", "Could", "Desktop", "Done"),
        ("FR-141", "Security analytics page", "Behind the Security lab passcode: the 20 data-mining uses in cyber security mapped to what DeezAI does (built, partly, idea), with legal and ethical notes and cyber security of AI (poisoning, adversarial attacks, data leakage).", "Should", "Desktop", "Done"),
        ("FR-142", "Botnet DGA detection", "Lexical features of domain names, a decision tree trained on real and generated names, precision/recall/F1 and confusion matrix, balanced vs imbalanced training, and a check of pasted names or the sites in browser cookies.", "Should", "Desktop", "Done"),
        ("FR-143", "Link and email features", "URL classification (look-alike, IP host, punycode, shortener, brand in the wrong place) and the spam/phishing feature row for a pasted email.", "Should", "All", "Done"),
        ("FR-144", "Behaviour analytics and exfiltration hints", "Per-AI-program baselines (median and robust spread), spikes, unusual hours, and sensitive files open while talking to the internet.", "Should", "Desktop", "Done"),
        ("FR-145", "Alert, log and vulnerability prioritisation", "Findings ranked by level, novelty and recency; bursts per area per hour; CVEs ordered by known exploitation, severity and age.", "Should", "Desktop", "Done"),
        ("FR-146", "Data lab: evaluation beyond accuracy and imbalanced data", "Precision, recall and F1 per class; undersampling, random oversampling and synthetic oversampling of learning rows only; kNN; anomaly detection; feature creation from text columns.", "Should", "Desktop", "Done"),
        ("FR-147", "Ideas board", "Applications that could be built from the analytics functions, and more functions worth adding, with a per-browser 'want this' mark.", "Could", "Desktop", "Done"),
        ("FR-148", "VPN and DNS check", "Whether a VPN is on, which adapter carries internet traffic, which DNS servers are used and whether they leak around the VPN, IPv6 outside the tunnel; with online lookups, the public address, provider and connection times.", "Should", "All", "Done"),
        ("FR-149", "Search", "Search box (Ctrl+K or /) in both views: side-menu items, cards, cube actions, other pages and their sections, and words on the page, with highlights and keyboard use.", "Should", "All", "Done"),
        ("FR-150", "Side-menu wedges", "Side-menu items are gentle-slope tiles shaded in the app's own colours; the current one is filled and stands out. Buttons carry faint blue speckles.", "Could", "Desktop", "Done"),
        ("FR-151", "Helper's brain", "Choose what answers in Ask the helper: built in; Ollama or LM Studio on this computer; or Claude, GPT, Grok or Gemini with your own key, only with online lookups on and a tick accepting what is sent. Keys stored encrypted and never sent back to the page; choice recorded in the permissions log; test button.", "Should", "All", "Done"),
        ("FR-152", "Backup helper and offline model", "When the main helper is busy, offline, out of credit or refuses its key, a backup answers instead (a model on this computer, or another cloud AI with your key). One-click download of a small listed model into Ollama, after a confirm, with progress, a drive-space check and an install guide.", "Should", "Desktop", "Done"),
        ("FR-153", "Saved helper chats", "Save, reopen, update, delete and download (.txt) helper conversations; kept with DeezAI's data, encrypted when encryption is on; Clear says whether the chat was saved.", "Could", "All", "Done"),
        ("FR-154", "AI on this device dial", "Rotary dial of AI programs, model servers that answer locally, the helper's cloud AI, cloud AIs with saved keys, cloud AI services programs were seen using, and apps whose built-in AI is in use. Cloud ones are dashed; past 10 a smaller inner ring; past 18 the centre opens the full list.", "Should", "Desktop", "Done"),
        ("FR-155", "Home and away", "Remember the home router on the person's say-so (gateway, its hardware address, Wi-Fi name; read locally). Away from home: tripwires answer only on this computer and stay silent, the dashboard is never shared, and scans, router, Bluetooth, household and serial-listen features are off. Badge on the dashboard; start scripts for Windows and Linux/macOS.", "Should", "Desktop", "Done"),
        ("FR-156", "Consistent home and lab styling", "One matching Dashboard button on every page that keeps the network key; Home sits at the top right of the side menu; the Security lab link and lock screen look serious.", "Could", "Desktop", "Done"),
        ("FR-157", "Customisable airplane mode", "Profiles for cafe/public Wi-Fi, school or university, work, exam, or the person's own switches over eleven feature groups (scans, Bluetooth, router/ISP, servers, household, USB, online lookups and cloud AI, practice tools, other screens, tripwire replies, pop-up notices). Switched on by hand (even at home) or by itself on a network the person linked to a profile. Online lookups come back to the person's own choice afterwards.", "Should", "Desktop", "Done"),
        ("FR-158", "Outputs and the run log", "Every check, scan, analysis or spot check the person starts is kept (label, page, time, duration, summary, result) and shown in an Outputs window with a side menu by kind, search, copy, download and delete. Security lab results stay in that tab only; passcodes, vault, keys, notes and chats are never kept.", "Must", "Desktop", "Done"),
        ("FR-159", "Live progress with time", "Anything that says checking, looking, working or scanning is shown in its own colour with a pulse and a running timer, plus 'about N s left' learnt from earlier runs. An Activity menu lists what is running and what finished.", "Must", "Desktop", "Done"),
        ("FR-160", "Screenshots", "One press (or Alt+Shift+P) saves this page, a section, another window or the screen as a PNG to Downloads and copies it for pasting; a small preview goes into Outputs. Uses the browser's own screen-share picker, so the person chooses what is captured.", "Should", "Desktop", "Done"),
        ("FR-161", "Any section in its own window", "Every section can open in its own window (with copy text and screenshot), and can be shown only there, folding to a slim stub on the main page; remembered per page.", "Should", "Desktop", "Done"),
        ("FR-162", "Long sections fold", "Sections longer than about 15 lines fold to the title and about 3 lines with Show all; opening is remembered; always full in their own window.", "Should", "Desktop", "Done"),
        ("FR-163", "Data lab examples, exploration and comparison", "Five made-up example sets with a suggested recipe and what to look for; histograms, a correlation map and a two-column explorer before modelling; Compare models ranks the predicting models; every result has a plain-English 'what this means'.", "Should", "Desktop", "Done"),
        ("FR-165", "Dashboard sign-in", "Every page and call needs a username and PIN (or password), set the first time on the DeezAI computer itself. Kept only as a salted scrypt hash; sessions in an HttpOnly, SameSite=Strict browser-session cookie; kept alive while the dashboard is open and shared by every window opened from it; ends after 2 hours with nothing open, when the browser closes, on restart, or on sign-out, which locks every open window and the Security lab at once. Five wrong tries pause sign-in for 5 minutes and each is a finding. Change from the sign-in page; forgotten: --reset-signin on the computer. The Security lab passcode stays as a second lock.", "Must", "Desktop", "Done"),
        ("FR-164", "Depth and colour cues", "Page backgrounds darken the further down you go; the Security lab and Outputs margins use three colours that fade down each list; top buttons step from plum to mauve.", "Could", "Desktop", "Done"),
        ("FR-166", "Hardware lab page", "A /hardware page kept apart from the Security lab and CTF corner: XR headsets and their AI (Android XR, visionOS, Horizon OS, SteamOS, others), XR compute load and a threat and defence matrix; GPU, CPU, unified-memory and NPU reference cards for NVIDIA, AMD, Intel and Apple; Raspberry Pi, Pico, Arduino and HATs; RF multi-tools, consumer IoT and phone tracking defences; ICS/PLC hardening. Reference only: nothing is scanned.", "Should", "Desktop", "Done"),
        ("FR-167", "Hardware-to-AI limits calculator", "For a model size, quantisation, context and chip (or this computer's GPU from the read-only gauge), shows memory needed (weights, KV cache, runtime) against VRAM, whether it fits, tight or spills into system RAM, and a bandwidth-bound writing speed. Linked both ways with the AI tracker.", "Should", "Desktop", "Done"),
        ("FR-168", "ISO and VM download menus, saved links", "The CTF corner's Kali tab has an ISO downloads menu (Kali installer and live ISOs, Parrot, Ubuntu, Debian, Fedora, Windows 11) and a Virtual machines menu (Kali ready-made VMs, VirtualBox, VMware, Hyper-V, UTM, QEMU, Vagrant), official pages only, with SHA-256 check commands; My saved links keeps the person's own https download links with a kind and a note.", "Should", "Desktop", "Done"),
        ("FR-169", "Your CTFs: add from a link, find, auto-add, expire", "Add a CTF from a pasted link (TryHackMe rooms and Advent of Cyber recognised, CTFtime events, Hack The Box, any https page); find upcoming CTFs on CTFtime and, if switched on, add matching ones automatically every 6 hours (online lookups only); ended CTFs are removed unless kept; any CTF can fill in My tournament.", "Should", "Desktop", "Done"),
        ("FR-170", "Virtual machines card", "A dashboard card with official links for VMware Workstation Pro and Fusion Pro (Broadcom Support Portal and account sign-up), Cisco Packet Tracer 9.0 and the older 8.2.2 (NetAcad Resource Hub) with where to make the free NetAcad account, and VirtualBox, Hyper-V and UTM.", "Could", "Desktop", "Done"),
        ("FR-171", "Build your own lab (Proxmox)", "The Hardware lab explains a Proxmox VE home lab: which setup fits one, two or three+ computers, a hardware checklist, step-by-step hypervisor install with official links, storage choices (LVM-thin, ZFS, NFS/SMB, Ceph, Proxmox Backup Server), networking (bridges, VLANs, isolated lab networks, cluster network, firewall), building a cluster with pvecm and a QDevice for two nodes, HA, and lab ideas. Linked from the dashboard Virtual machines card.", "Could", "Desktop", "Done"),
        ("FR-172", "Organisation builder (Bash Part D)", "Five Active-Directory-sized organisation models with realistic made-up people, 30+ groups (organisation, role, access, resource, department, team), three username rules, an org chart, groups and people tables, and downloadable users.csv, groups.csv, build_org.sh (CSV loops, --dry-run, random first passwords, setgid folders, ACLs, logging) and teardown_org.sh.", "Should", "Desktop", "Done"),
        ("FR-173", "Firewall lab", "OPNsense and pfSense compared, a lab network drawing with VLANs, build steps as a Proxmox VM, rules, Suricata IDS/IPS, WireGuard, logs to Wazuh, and exercises.", "Could", "Desktop", "Done"),
        ("FR-174", "Red, blue and SOC guide with example dashboards", "CTF corner tab explaining penetration testing, red, blue and purple teams, SOC tiers and DFIR, their tools and frameworks, and three drawn dashboards (SOC overview, AI threats, local AI speed and quantisation) with how to build them.", "Could", "Desktop", "Done"),
        ("FR-175", "Is DeezAI safe? self-check", "A /trust page and --self-check that read DeezAI's own code (no eval, exec, pickle, os.system, shell=True or dynamic imports; programs and network parts listed with their switches), compare every file with a signed release manifest, and show the CI checks (tests, self-audit, bandit, pip-audit, SHA256SUMS) and how to verify by hand.", "Must", "Desktop", "Done"),
        ("FR-176", "Pentest hardware field guide", "Common commercial attack gadgets (mostly Hak5 and O.MG) and home-made look-alikes, as a field guide, not a shop: the Hardware lab shows what each is, looks like and where it sits; the CTF corner tab (passcode) explains who, what, why, where, when and how, the ATT&CK technique, how to spot and defend, and ten common defences. No prices or shop links.", "Could", "Desktop", "Done"),
        ("FR-177", "Active Directory-style admin in Bash", "Part D adds AGDLP resource groups, application groups, nesting and joiners (Grow); manage_org.sh does joiners, movers, leavers, groups, nesting, service accounts, access restrictions (logon hours, no remote login, expiry, password and lockout policy, delegation), backup, test restore, restore, install and cron schedules, each with --dry-run; Part E maps each to its AD job and builds a changes.sh.", "Should", "Desktop", "Done"),
        ("FR-178", "Lab bar on every page", "Every page (not sign-in or mini) has Dashboard, Security lab and a RAM-stick Hardware lab button at the top, each with a menu of its sections (Proxmox and clustering, Firewall, Wazuh and SOC, IoT and ICS, pentest hardware).", "Should", "Both", "Done"),
        ("FR-179", "How IoT and ICS get hacked", "Hardware lab section: who, what, why, where, when and how for IoT and ICS, ways in with real incidents (Mirai, Stuxnet, Ukraine grid, Triton, Colonial Pipeline, CyberAv3ngers, FrostyGoop) and defences, the stages of an industrial attack and a ten-minute home check.", "Could", "Desktop", "Done"),
        ("FR-180", "Encryption standards and key checker", "Cryptography page section: key sizes and real strength (RSA-1024 to RSA-4096 and up, P-256, P-384, P-521, Ed25519, AES, SHA-1/256/384/512, ML-KEM, ML-DSA), the 256 to 384 upgrade, CNSA 1.0 and 2.0 and NIST IR 8547 dates, key-generation commands, and a checker for a pasted public key or certificate that refuses private keys and keeps nothing. Pairing plan moves to ML-KEM-1024 with HKDF-SHA384.", "Should", "Desktop", "Done"),
        ("FR-181", "Bash lab in the Sandbox", "The Active Directory tutorial runs in a throwaway container (image built once from docs/ctf/Dockerfile.bashlab): five scenarios (build; joiners, mover, leaver; lock down; backup, test restore, disaster and restore; your change list), no network, root inside the container only with a few capabilities, 512 MB, 90 s. Only DeezAI's generated scripts and plain manage_org.sh change lines run; anything else is shown and skipped.", "Should", "Desktop", "Done"),
        ("FR-182", "Node-RED on a Raspberry Pi", "Hardware lab section: what Node-RED is (who, what, why, where, when, how), installing Node-RED 5 on a Pi, first flow and Pi/sensor/MQTT nodes, Dashboard 2.0 layers and steps, a downloadable example dashboard flow tested in Node-RED 5.0.10 with Dashboard 1.38.0, securing it (adminAuth, httpNodeAuth, credentialSecret, HTTPS, never root, never port 1880 on the internet, backups) and remote access options from safest (VPN, SSH tunnel) to never (port forwarding).", "Could", "Desktop", "Done"),
        ("FR-183", "Accounts, roles and hosting", "Several dashboard accounts (owner, user, viewer) with per-account Security lab access, managed by owners on the Host & accounts page or with --add-account / --list-accounts / --remove-account; old single sign-in files read as an owner; lockout per username and per address. Hosted mode (--public-url) behind a web server: listens on 127.0.0.1, treats every visitor as remote, accepts only its own names, Secure cookie, visitor address from the proxy. tools/host/host-linux.sh sets up DeezAI, Node-RED 5 with Dashboard 2.0 and Caddy HTTPS with hardened services and an SSH-safe firewall (--lan, --domain, --dry-run, --update, --status, --uninstall); tools/host/host-windows.ps1 shares from a Windows PC at home with a fixed key and one Private-network firewall rule. docs/hosting.md covers requirements, offline install and remote access.", "Should", "Both", "Done"),
        ("FR-184", "Acknowledge a finding", "\"I know about this\" on Needs a look and Worth knowing findings: a reason (required) and a review date (7, 30 or 90 days). The finding stays shown in blue under Acknowledged and stops counting towards the verdict until the review date, until it gets more serious, or until taken back. Every acknowledgement and take-back is kept with who, when and why.", "Should", "All", "Done"),
        ("FR-185", "The helper knows the app", "Every page's text and every lab guide is indexed (DeezAI's own files only, never findings or notes). \"Where is…\" questions are answered from a map of the pages with the menu path and a Go to button; other questions about DeezAI are answered from the matching passages, with or without an AI model; Ctrl+K also searches every page. The helper opens full-window on its own page, and a Helper button on every other page (Security lab, Hardware lab, CTF, Crypto, Code…) opens it there; the conversation follows you between pages. Security lab text is only used while the lab is unlocked.", "Should", "All", "Done"),
        ("FR-186", "Small models: guard rails and specialists", "Hardware lab section on why small models make mistakes, ten guard rails (with what DeezAI does for each), ways to teach a model from context to LoRA fine-tuning, guard models and pitfalls. Helper's brain can build three specialist helpers (Dashboard, Security lab, Hardware lab) in Ollama from a downloaded model, each with its own brief, temperature 0.2 and worked examples from DeezAI; each page uses its specialist. Optionally the Security helper is built from Cisco's Foundation-sec-8B-Instruct (4-bit, about 4.9 GB, 16 GB memory), downloaded on request with memory and disk checks. Modelfile and starter training file downloads.", "Could", "Desktop", "Done"),
        ("FR-187", "How to get each helper's key", "Helper's brain shows step-by-step instructions for the chosen helper: getting and pasting an API key for Claude, ChatGPT/OpenAI, Grok and Gemini (plan or credits, where the key page is, copy once, cost or training warnings), and setting up Ollama and LM Studio. Open until a key or model is in place; the helper can find them.", "Should", "All", "Done"),
        ("FR-188", "One-button free helper", "Helper's brain opens with one status and one button: install Ollama (link for this system) and press I have installed it; then Download and set up downloads a small free model sized to this computer's memory, makes it the helper, builds the three specialists and tests it. Cloud helpers with your own key (Claude, Gemini, ChatGPT, Grok) sit in a closed Cloud AI section under More options; when one is chosen, the main status says whether it works and why not, with Fix it. Other choices sit under More options.", "Must", "Desktop", "Done"),
        ("FR-189", "Light/dark and bar side on every page", "The Activity bar on every page has a light/dark button (one setting for all pages and tabs; the Security lab stays dark and says so) and a ⇄ button that moves the bar between bottom left and bottom right (remembered, clear of the helper orb).", "Should", "All", "Done"),
        ("FR-190", "Agent notes", "AGENTS.md (with CLAUDE.md for Claude Code) tells AI coding agents the rules, layout, style and checks before they change DeezAI. Changes are made by agents on their own branch; every pull request must say which agent made it and which agent notes version it read (an automatic check), and AGENTS.md, CLAUDE.md, LICENSE and .github/ need the owner's review (CODEOWNERS). The README has a note for people.", "Should", "All", "Done"),
        ("FR-191", "Double-click start on Windows", "Start DeezAI.bat opens the dashboard: it uses DeezAI.exe beside it or in Downloads, otherwise finds or installs Python 3.11+ (winget) and sets DeezAI up on first run. The install notes lead with it.", "Should", "Desktop", "Done"),
        ("FR-192", "Fixed lab bar and layout polish", "The lab bar (Dashboard, Security lab, Hardware lab, Online lookups) stays at the top while pages scroll, with thinner tabs and a bright menu arrow; the dashboard side menu drops its Dashboard and Security lab links, is centred and lightly speckled; verdict counts are centred and Acknowledged shows as a light red ACK; the dial legend follows the dial; the Security lab menu groups use three shades of eggshell; the Activity bar has an airplane mode button on every page and a bigger camera.", "Could", "Desktop", "Done"),
        ("FR-193", "VMs, containers and cloud", "One page (/cloud) with three tabs. Virtual machines & ISOs: every VM program, ISO and image download (official pages only), how to check a download's SHA-256, and the Proxmox lab and clustering guide. Containers: VMs or containers, a ten-task Docker tutorial (images, networks, volumes, Compose, Portainer), Podman, an AI agent in a box (OpenClaw in Docker inside a practice VM: control page on loopback through an SSH tunnel, its own security audit, a safe prompt-injection demo), staying safe and a cheat sheet. Cloud computing: the NIST traits, IaaS/PaaS/SaaS and deployment models, an eight-task private-cloud tutorial on Proxmox (cloud-init templates, clones, hotplug, live migration, HA, API tokens), Proxmox and public cloud words side by side, trying PaaS and using a public cloud safely. Learning only: nothing runs on the user's computer; tasks use made-up 192.168.56.x addresses and ticks stay in the browser. Kali Linux stays in the CTF corner with a link here.", "Should", "All", "Done"),
        ("FR-194", "Check for a new version", "On Is DeezAI safe?, a Check for a new version button asks GitHub for the newest release number, only when the person presses it and Online lookups is on. Nothing about the computer is sent and nothing is downloaded or installed. The answer is remembered, so the dashboard shows a New version available link until the person updates. The page explains how to update by hand and links only to DeezAI's own release page. View-only accounts cannot check.", "Should", "All", "Done"),
        ("FR-195", "Five releases at most", "When a release is published, the build keeps the newest 5 releases and deletes older ones with their tags, so people only see versions that are still looked after. Drafts are left alone; every version's code stays in the git history.", "Should", "All", "Done"),
        ("FR-196", "Reading list with venetian-blind slats", "A Reading list page (/reading) per signed-in account: save a web link with its headline into one of 6 to 8 category slats (News, Law and policy, Security, Tech and AI, Recipes, Manuals, Health, Unsorted to start; rename, recolour, add, delete, reorder). Empty slats stay a thin bar and slats with items drop open, newest 5 first with Show all and a sort per slat. Drag an article onto another slat to move it (a closed slat drops open on hover); drag a slat's grip, or use the arrow keys on it, to reorder; Move to on every item for people who cannot drag; select several to move, mark read, keep or remove. Items are unread, read, kept or removed; removed items wait 30 days in the bin. Only http and https links are saved; sharing a link again moves it to the top instead of copying it. Stored in SQLite in the person's own data folder (APPDATA, Application Support or XDG data), not the app folder, with numbered upgrades and a backup before each one, so DeezAI updates never touch it. Nothing is fetched from the web in this phase.", "Should", "All", "Done"),
        ("FR-197", "News web on the dashboard", "The Reading list's door on the dashboard: a spider web built like the AI dial (256 px open, a 64 px orb shrunk with the unread count and a yellow +), starting shrunk at the bottom left. One spoke per slat in the blinds' order, unread items as dew drops in the slat's colour (up to 4 a spoke, newest nearest the hub), the hub showing the total unread. The hub opens the Reading list; a spoke opens it with that slat dropped. Drag anywhere, arrow keys to move, Home to put it back; position and size remembered. No pop-ups, sounds or flashing; gentle sway off with reduced motion.", "Should", "Desktop", "Done"),
        ("FR-198", "Offline copies without adverts", "On the Reading list, Save offline copy (or the Also save a clean offline copy box when adding) fetches that one page once, only with Online lookups on: public addresses only (also after redirects), no browser cookies or sign-ins, 3 MB at most. The article is found (article, main or the block with most text) and rebuilt from an allow-list of plain tags with all text escaped: scripts, frames, forms, styles, event handlers, adverts, trackers, cookie banners, share buttons and related stories are dropped. Pictures (JPEG, PNG, GIF, WebP, AVIF; never SVG; 30 at most, 3 MB each) are stored in the person's data folder and served only to that account. A Reader page shows the copy with text size, reading time, a link to the original and an OSCOLA-style reference (author, title, publisher, date, original address, date saved); reaching the end marks it read, with Keep, Remove and Mark unread. Paywalled pages, files and pages without an article keep just the link and say why. Pictures are deleted with the item when the bin empties.", "Should", "All", "Done"),
        ("FR-199", "Share from a phone or tablet", "Android: DeezAI can be installed as an app (web app manifest, icons, a service worker; HTTPS hosting needed) and appears in the Share menu; the share screen (/share) finds the link in the shared address or text, offers the headline, a slat (the last one is remembered) and a clean offline copy, and saves into the signed-in account. When DeezAI cannot be reached, the service worker keeps the link on the phone and the Reading list sends it the next time it opens at home; it caches no pages. iPhone and iPad: a Shortcut posts to /api/clip with a personal phone token (shown once, stored only as a SHA-256 hash, up to 10 per account, revocable, last use shown, 30 links a minute) instead of a sign-in; a token can only add links to its own account, by slat name or to Unsorted. The route still checks the host name, origin, network key and airplane mode. docs/reading-list.md covers trusting Caddy's certificate, Android, the Shortcut step by step and staying safe.", "Should", "All", "Done"),
        ("FR-200", "Manuals and instructions (PDF)", "Upload a PDF on the Reading list (up to 50 MB; only real PDFs) or share one from an Android app (the share target posts it; the service worker hands it to the share screen, or keeps it on the phone when DeezAI cannot be reached). Saving a link that turns out to be a PDF keeps the PDF. Kept unchanged in the person's data folder, in Manuals unless another slat is chosen, opened in the browser's own viewer for that account only. With pypdf installed the title and the text of up to 300 pages are read for search and the page count is shown; nothing in the PDF is run. The same file twice is not copied.", "Should", "All", "Done"),
        ("FR-201", "Tidy button", "A Tidy button among the quick-action buttons (bottom right) shrinks the Reading list web and the AI dial to their small orbs and docks them in one column above the quick-action buttons, centred over the ⚡ button, and folds every section that can fold. Only the web and the dial can then be opened or moved, as usual. Pressing it again puts the web and the dial back where they were (open or shrunk) and unfolds what it folded. The state is remembered across reloads and re-docks on window resize; it shows pressed (yellow) while docked; no slide animation with reduced motion.", "Could", "Desktop", "Done"),
        ("FR-202", "Phone app sync", "Phone tokens have a scope: add (a Shortcut: add links only) or sync (the DeezAI app: also read the list). Made on the Reading list's Phone and tablet panel with a warning for app tokens; the scope is shown beside each token. With a sync token, /api/sync/list?since= returns all slats, the items changed since then (including removed ones) and the ids deleted since then, plus the time to ask from next; /api/sync/article, /file and /pdf return saved copies, pictures and PDFs; POST /api/sync/status and /move send back what was read, kept, removed or moved. Same host, origin, network key and airplane checks as /api/clip; 600 requests a minute; one account only; a token opens nothing else. Schema 3 (with a backup first) adds the scope, a last-changed time on every item (kept by database triggers) and a list of deleted items.", "Should", "All", "Done"),
        ("FR-203", "DeezAI Android app", "android/: a Kotlin and Jetpack Compose app (Android 8 and later) that keeps the owner's Reading list on the phone. Set-up takes the DeezAI address (https, or http with the network key when ticked for a Windows host) and an app token, kept encrypted with the Android keystore. Venetian-blind slats (filled ones open, unread counts), search across titles, notes and saved words. Saved articles are read offline in a WebView with JavaScript off, network loads blocked, a content security policy and local pictures only, with text size, an OSCOLA-style reference and Keep, Remove and Mark unread; PDFs are shown with Android's own PdfRenderer with zoom. Sync on open and every 4 hours (Wi-Fi only by default): sends what was read, kept, removed, moved or shared on the phone, fetches changes since the last sync, downloads saved copies and PDFs, drops removed ones. Share › DeezAI in other apps queues links until DeezAI can be reached. Settings: last sync, storage, free up space (files of items read or kept over 6 months ago), forget this DeezAI. No adverts, trackers or analytics. GitHub Actions builds and unit-tests it on pull requests and attaches a release APK (signed when the keystore secrets are set) with its SHA-256 to each version tag.", "Should", "Phone", "Done"),
        ("FR-204", "Helper summaries with a reference", "In the reader (and for PDF manuals with text, on the Reading list), Summarise asks the helper (brains.ask, page /reading: the free local model by default; a cloud AI only with the user's own key, Online lookups on and consent) for 3 to 5 bullet points from the saved copy, never the live page, with dates, numbers and names as written and the numbered paragraph each came from; long texts keep their start and end. Stored with the item (summary, who wrote it, when) and shown in a box labelled AI summary by <model>: check it against the article, with Summarise again and Copy summary with reference (summary + OSCOLA-style reference). Without a saved copy, or when the helper can't answer, nothing is stored and the page says why, linking to Helper's brain.", "Should", "All", "Done"),
        ("FR-205", "Import and export the Reading list", "Import Chrome (or Edge, Firefox) bookmarks: the exported HTML file is read with the standard library; every http/https link goes into Unsorted with its bookmark date, and its folder becomes a tag; duplicates are not copied; nothing is fetched; 5,000 links at most. Export my reading list: a ZIP with reading.json (slats, items, notes, statuses, summaries, reference fields, saved copies) and the pictures and PDFs; phone tokens are never included. Import a DeezAI export: adds only what isn't there yet (same address or PDF), keeps slats by name, accepts only the file names DeezAI writes. Download as a book: one slat as a single HTML page with the articles and pictures inside and no scripts. The data export (Download data / --export) has an off-by-default Reading list group with every account's list.", "Should", "All", "Done"),
        ("FR-206", "Weekly news sift (optional)", "Off by default, per account. Add RSS or Atom feeds (or a site address whose page names its feed), or import an OPML file (e.g. from Inoreader; folders kept). Once a week at a chosen day and hour (default Sunday 07:00; a slot missed while the computer was off is collected at the next check; turning it on waits for the next slot), and only with Online lookups on, each feed is fetched once (public addresses only, 2 MB, 20 items each, 200 a week, newest first), parsed with the standard library after refusing any DOCTYPE or ENTITY, and deduplicated across feeds and against items already saved. The headlines (title, link, feed, date, 2-line snippet; nothing else) wait in a This week's news to sift tray above the blinds: Keep into a slat (optionally with a clean copy) or Skip, Skip the rest. Unsifted headlines are cleared when the next week's arrive. No notifications of any kind: only the tray and a small yellow spider on the dashboard web's hub. Collect now for a dump straight away.", "Could", "All", "Done"),
        ("FR-207", "Tennis screensaver", "On every page except sign-in, the mini window, the share screen and pop-outs: after a chosen time without use (2, 5, 10 or 15 minutes, or never; 5 by default, never by default when the browser asks for reduced motion; kept in this browser), or straight away with Alt+Shift+T, an old-style tennis game fills the screen: CRT green and black with scan lines, a dashed net and the score, two yellow bats about an inch (96 px) from each side and about an inch and a half (144 px) long (smaller on a phone) that only move up and down, and a yellow ball served from one side to the other. The machine plays both sides at random and sometimes misses; a person joins either side with W and S (left), the arrow keys (right), or by dragging on that half of the screen, and that side shows YOU until they stop for 20 seconds. First to 11 (by two) starts a new game. Esc or Back to DeezAI closes it; it pauses with the tab hidden.", "Could", "All", "Done"),
        ("FR-208", "Favourites", "A ☆ star in every window's corner buttons (beside ⧉ Open in its own window) and in a window opened on its own marks it as a favourite; pressing ★ again removes it. A favourite window gets a gold outline and a row of small stars; its tab on the page (link #id or tab data-p) and its button in the lab bar's menus get a gold edge with small stars along the top and bottom edges, in the Dashboard button's colours, so the name stays readable; the ▾ of a menu holding a favourite shows a small star, and screen readers hear Favourite. A ★ button in the bottom bar (with Screenshot, Airplane mode and Sign out) shows the count and opens a Favourites menu: each favourite with its page, opened with one press, ✕ to remove, and Add or Remove this page. Kept in this browser only (localStorage: the names and addresses of DeezAI's own pages, up to 60), updated in every open window. On a phone the bottom bar wraps onto two rows clear of the helper button.", "Could", "All", "Done"),
        ("FR-209", "Screensaver from the power button, and ways to play", "The ⏻ button in the bottom bar opens a small menu (keyboard: arrows, Esc) with Screensaver: tennis, which starts the screensaver straight away so it can be shown off; a Start by itself on/off switch with the wait (2, 5, 10 or 15 minutes; the same setting as the list in the game, and switching it on again goes back to the last wait) and a note that the screensaver is not a lock; and Sign out. In the screensaver, scrolling (a mouse wheel or two fingers on a touchpad), M or the Players button shows a panel of the ways to play, each with its key: A Automatic (the machine plays both sides; anyone can join in, as in FR-207), L one player on the left against the machine (W/S or the arrow keys, or drag anywhere), R one player on the right against the machine, and 2 two players (left W/S, right arrow keys, or drag on a side). Choosing one starts a new game and names the sides YOU, MACHINE or PLAYER 1 and 2; in one- and two-player games a side stays with its player. The panel hides itself after 6 seconds without use, and Esc hides it before closing the game.", "Must"),
        ("FR-210", "Full screen", "A Full screen item in the ⏻ menu (and Alt+Shift+F) hides the browser's bars using the browser's own full-screen mode; the same item (or Esc) leaves it. Browsers drop full screen when another page opens, so DeezAI remembers the choice in this browser (localStorage) and on the next page shows a small 'Tap to return to full screen' pill; the next tap or key press goes back in. Pressing Esc turns the memory off. Where the browser cannot (iPhone Safari) the item says so and points to Add to Home Screen or installing the app. Nothing is sent anywhere.", "Could", "All", "Done"),
        ("FR-211", "Bokeh background", "Every page except sign-in has a still background of soft, glowing, blurred ovals in many colours (bright on the dark theme, a gentle pastel on the light one), in place of the old small speckles. The lab tabs, the lab bar and the helper button use matching glows in their own colours. Nothing moves, it is printed without, and text stays on solid panels.", "Could", "All", "Done"),
        ("FR-212", "Bouncing logo behind sign-in", "The DeezAI logo drifts and bounces off the edges of the window behind the sign-in box, which is slightly frosted so the logo glows through. It is decoration only (hidden from screen readers), uses the logo the app already serves to the sign-in page, and stays still when the device asks for reduced motion.", "Could", "All", "Done"),
        ("FR-213", "AI dial and news web on every page", "On every page except the dashboard, sign-in, the mini window, the share screen, the article reader and pop-outs, a faded DeezAI logo sits on the right edge just above the helper, in the colour of the lab you are in (red in the Security lab, green in the Hardware lab, teal elsewhere). Pressing it brings the same two floating widgets as the dashboard's onto that page: the rotary dial of AI on this device and the Reading list news web. They are dragged, shrunk to their icons and opened again exactly as on the dashboard, and keep their place and size in the same browser settings, so a widget moved on one page is in the same place on the next. They are on one page at a time: moving to another page leaves them behind until that page's logo is pressed; pressing the logo again hides them. Nothing is polled while they are hidden.", "Should", "All", "Done"),
        ("FR-214", "Opens full screen as a program", "When DeezAI.exe is started by double-click (or with --ui --window), the dashboard opens in its own full-screen window with no address bar or tabs, using Chrome or Edge in app mode; F11 leaves full screen. The sign-in page also suggests pressing F11 for full screen (and again to come out) while the browser bars show, on a computer with a keyboard. If neither is installed, or it will not start, the normal browser opens instead. Nothing opens for a hosted copy, and python deezai.py --ui on its own still only prints the address. Local only: no network is touched.", "Should", "All", "Done"),
        ("FR-215", "Index: sphere", "An Index lab (its own tab on the lab bar, in indigo) with a page that organises everything DeezAI says by subject and by type of information. The sphere is dark obsidian glass with stars inside it; in each slice stands a small solar system (a sun with the section's subjects as planets on rings), drawn upright so it sits inside the slice. Few slices have their names beside the sphere on leader lines; many slices are numbered along an equator ring. Going inside a slice opens it as a flat solar system (its sun, and what it holds as numbered, named planets on rings); a planet opens that part as its own sphere, and Back to the slices (or Esc) returns. A whole sphere is cut into slices, one for each section (labs, then subjects, then types of information, so the more categories there are the more slices). The slice being inspected lights up; going inside it opens a smaller sphere within, with that section's own slices, down to the information itself. Drag the sphere, or use the arrow keys, Enter (go inside) and Esc (back out); the buttons, the list of slices and a trail of crumbs do the same. The top of the sphere, labelled web links, jumps straight to the web links. Everything in the Index is in alphabetical order, and an A to Z list files every subject, place and web link under its first letter. Inside the glass is a wheel of letters with a search box (FR-218). Web links from every page are gathered in one filterable list. Built only from DeezAI's own page list and lab guides, never from findings, notes or anything on the computer; the Security lab's subjects and links appear only while its passcode is unlocked. Web links open in a new tab and nothing is sent to them. The page is always a night sky, whichever theme the rest of the app uses. The scene is a wide 16:9 stage: the owner's text-free picture of grid lines and arcs is the backdrop, and the glass sphere's inside, the sun and the planets (each cut out as an exact circle) are cut from the owner's other pictures. All are shrunk and kept inside the page, so nothing is fetched from the internet. A glowing two-line title above the picture says where you are (Main menu, Sub-menu: a name, or Selected sub-menu: a name) and how many slices or planets there are. On a phone the ball fills the card and the slice names become numbers.", "Should", "All", "Done"),
        ("FR-216", "Colour book", "A reference list of traditional Japanese colours (name in Japanese and English, what it looks like, and a colour value that is the closest match, not an official standard) and the colours of the solar system picked by hand. The Index draws its subject circles, type arcs and points in soft colours from the book, on a still night sky made from the space colours. Reference data only: it reads nothing from the computer.", "Should", "All", "Done"),
        ("FR-217", "Act on many findings at once", "In the list that opens from a count (Needs a look, Worth knowing, For info), each finding has a tick-box and a bar offers Select all and four actions on the ticked ones: I know about these (one reason and one look-again date of 7, 30 or 90 days, kept in the history for each), Keep watching (a note that shows a Watching tag; it changes no counts), Check repeats and why (how many times and on how many days each came back in the last 30 days, with a plain reading that is a hint, not a verdict) and Make a log (a spreadsheet-safe CSV of times, levels, sections, titles and details). One request acts on at most 300 findings, the holding area is skipped, and nothing on the computer is changed. Checking repeats only reads DeezAI's own log, so a view-only account may do it; the other actions need a full account. The list has a clear ✕ Close button, closes with Esc or a click on the dimmed page outside it, and is dark all the way through in dark mode (#76).", "tests/test_bulk_findings.py"),
        ("FR-218", "Index: letter wheel and search", "Inside the Index sphere, in place of the galaxy picture, a flat wheel like a bicycle wheel: a rim, a small galaxy sphere as the hub, and a spoke for each letter A to Z with the letter at its end (thin spokes between). Scrolling the mouse over the sphere, or the up and down arrow keys, turns the wheel one letter at a time, skipping letters with nothing under them; typing a letter jumps to it, and clicking a letter turns it to the mark at the top. The letter at the top opens a list beside the sphere of everything filed under it, grouped as Subjects, In DeezAI and Web links; letters with nothing are dimmed and cannot be picked. A search box above the sphere finds entries whose name, place, description or search words start with every word typed, on the page itself (nothing typed is sent anywhere), lists them the same way and turns the wheel to the first match. Esc clears the search, then closes the letter. The rolodex panel below the sphere is gone. Glossary, diagrams and code types join the lists as groups when DeezAI has that content.", "Should", "All", "Done"),
        ("FR-219", "Dashboard: DashAI and DashMYi", "The dashboard's windows are in two halves: DashAI (the AI on this computer: AI agents, AI models, learning session, AI inside your apps, AI tracker, Is it AI-made?, AI hardware, usage meter, free and paid AI, agent message board, the helper) and DashMYi (everything else that is not AI, including any window added later). A two-way switch under the verdict shows one half at a time and is remembered on this computer; Alt+Shift+M flips it. The verdict, side menu and bottom bar are in both. A link to a window in the other half switches to it first; popped-out windows and single views (?only=, ?win=) are never split; the floating helper stays whichever half is showing.", "Should", "All", "Done"),
        ("FR-220", "Every long window folds", "Every window taller than about 15 lines can be made shorter: ordinary windows get Show all / Fold it away (they need an id), and interactive windows that would break if clipped (the Bash tutorial, the organisation builder parts D and E, Analyse data) get Fold away / Open on their title line, which folds the whole window to its title. It starts open, is remembered per page, opens again when a link points into it, and waits for contents that load late. An audit of every page, every tab and both dashboard halves found no long window left without a fold (#84).", "Should", "All", "Done"),
    ]),
]

NFR = [
    ("Performance", [
        ("NFR-01", "Check speed", "One-off device check, excluding network survey", "<= 15 s", "Should"),
        ("NFR-02", "Network survey", "Survey of a /24 home network", "<= 90 s", "Should"),
        ("NFR-03", "Live notice", "Time from event to notice in watch mode", "<= 5 s", "Should"),
        ("NFR-04", "Spreadsheet build", "Build from 50,000 log lines", "<= 10 s", "Should"),
    ]),
    ("Resource use", [
        ("NFR-05", "Processor", "Average processor use in watch mode, 4-core laptop", "<= 3%", "Should"),
        ("NFR-06", "Memory", "Memory used while watching", "<= 150 MB", "Should"),
        ("NFR-07", "Battery", "Android background battery use", "<= 3% per day", "Should"),
        ("NFR-08", "Disk", "Log space in typical home use", "<= 50 MB per month", "Should"),
    ]),
    ("Accuracy", [
        ("NFR-09", "Finds known AI", "Known AI tools found in a 40-tool test set", ">= 95%", "Must"),
        ("NFR-10", "Wrong matches", "Non-AI programs reported as AI on a clean test machine", "<= 5% of findings", "Must"),
        ("NFR-11", "No false scans", "\"Possible scan\" notices from normal browsing over 24 h", "0", "Must"),
        ("NFR-12", "Tripwire recording", "Tripwire connections logged", "100%", "Must"),
        ("NFR-13", "Service naming", "Connections to listed AI services correctly named", ">= 90%", "Must"),
    ]),
    ("Trust and privacy", [
        ("NFR-14", "No automatic action", "Changes made without the person pressing Freeze", "None", "Must"),
        ("NFR-32", "Safe freeze", "Freeze applies only to processes identified as AI; never system processes (PID <= 4), DeezAI or its parent; always reversible", "100% of freezes", "Must"),
        ("NFR-33", "Dashboard access", "Dashboard bound to this computer by default; network access needs a one-off key", "100% of requests", "Must"),
        ("NFR-15", "Stays at home", "Data sent off the home network (helper cloud option off)", "None", "Must"),
        ("NFR-16", "Metadata only", "Message, page or file content stored", "None", "Must"),
        ("NFR-17", "Log protection", "Log files readable only by the device owner", "Owner-only permissions", "Must"),
        ("NFR-18", "Harmless replies", "Tripwire replies: fixed agent notice only, no device data; read <= 2 KB; close <= 3 s", "100% of replies", "Must"),
        ("NFR-19", "Retention", "Default log retention", "90 days", "Should"),
    ]),
    ("Security of stored secrets", [
        ("NFR-34", "Vault encryption", "Vault sealed with AES-256-GCM; key from master password with scrypt (n=2^15, r=8)", "Nothing readable on disk", "Must"),
        ("NFR-35", "Data encryption", "Encrypted data mode: AES-256-GCM per record; data key wrapped with scrypt (n=2^17, r=8, ~128 MB)", "No plain-text copies", "Must"),
        ("NFR-36", "Vault stays local", "Vault requests from any address other than this computer", "Refused 100%", "Must"),
        ("NFR-37", "Outside text is inert", "Text from probers, agents, web pages shown only as plain text, never HTML", "100%", "Must"),
        ("NFR-38", "Passcode lockout", "Security lab unlock attempts before a 5-minute pause", "5", "Must"),
        ("NFR-39", "Local API protection", "Dashboard requests without the run token, with a foreign Host or Origin, or as a preflight", "Refused 100%", "Must"),
        ("NFR-40", "Bounded memory", "Every cache, log list and handler pool has a fixed cap", "No unbounded structure", "Must"),
        ("NFR-41", "Sandbox isolation", "Snippet runs: network, writable root, privileges, memory, CPU, processes, time", "none, none, dropped, 256 MB, 0.5 CPU, 64, 15 s", "Must"),
        ("NFR-42", "Secrets never shown", "Keys, tokens and passwords in command lines shown by the tracker", "Masked 100%", "Must"),
        ("NFR-43", "Opt-out deletes", "Usage meter switched off", "History file deleted at once", "Must"),
        ("NFR-44", "Notes protected", "Notes file permissions; encryption when data encryption is on", "0600; AES-256-GCM", "Must"),
        ("NFR-45", "Safe paste stays in the page", "Pasted text and pictures sent to DeezAI or anywhere else", "Never (checked in the browser only)", "Must"),
        ("NFR-46", "Clean pictures", "Metadata left in a 'clean' picture (GPS, device, dates, C2PA)", "None: pixels re-drawn", "Must"),
        ("NFR-47", "Server checks are polite", "What a server check sends", "One connection and one HEAD request; no logins, no port scans", "Must"),
        ("NFR-48", "Feed safety", "Status feeds with their own XML entity declarations; feed size", "Refused; <= 600 KB", "Must"),
        ("NFR-49", "Read-only checks", "Firmware, memory-defence and editor checks change, install or run nothing (except opening a note in an editor when asked, from this computer only)", "100%", "Must"),
        ("NFR-50", "Low overhead", "Statistics sampler and server watch", "Every 5 s and every 3 min; history capped (720 / 480 points)", "Should"),
    ]),
    ("Usability and accessibility", [
        ("NFR-20", "Plain English", "Finding titles and explanations readable by a 12-year-old", "Flesch reading ease >= 60", "Must"),
        ("NFR-21", "Not colour alone", "Attention shown by word and colour; contrast", "WCAG 2.2 AA", "Must"),
        ("NFR-22", "Easy install", "Steps to install", "One installer or app store", "Should"),
        ("NFR-23", "Screen readers", "All controls labelled for TalkBack, Narrator and VoiceOver", "100%", "Must"),
        ("NFR-24", "Tablet fit", "Layout adapts on tablets", "Two panes from 600 dp", "Should"),
    ]),
    ("Compatibility", [
        ("NFR-25", "Desktop systems", "Supported desktop systems", "Windows 10/11, macOS 13+, Ubuntu 22.04+", "Must"),
        ("NFR-26", "Android versions", "Supported phones and tablets", "Android 10+ (API 29)", "Must"),
        ("NFR-27", "Spreadsheet opens", "Spreadsheet opens correctly", "Excel, LibreOffice, Google Sheets", "Must"),
    ]),
    ("Reliability", [
        ("NFR-28", "Crash-safe log", "Findings written before the next one is made", "0 lost on crash", "Must"),
        ("NFR-29", "Works without admin", "Runs with reduced view instead of failing", "100% of checks", "Must"),
    ]),
    ("Maintainability", [
        ("NFR-30", "Add a tool easily", "New AI tool added by editing one list", "No code change", "Should"),
        ("NFR-31", "Tested", "Automated test coverage of detection code", ">= 70%", "Should"),
    ]),
]

WONT = [
    ("W-01", "Automatically blocking, stopping or removing programs", "DeezAI is for awareness; only a person-initiated, reversible Freeze is offered."),
    ("W-02", "Reading message or traffic content", "Privacy and the Investigatory Powers Act 2016; metadata is enough for awareness."),
    ("W-03", "Scanning networks the person does not own, or the internet", "Computer Misuse Act 1990 and dual-use risk."),
    ("W-04", "Hacking back or misleading probers", "Unlawful and unethical; the agent notice stays factual."),
    ("W-05", "Seeing other apps on iPhone and iPad", "Not possible within Apple's app sandbox."),
    ("W-06", "Uploading logs to a cloud service", "Data stays at home (NFR-15)."),
]

ACCEPT = [
    ("FR-01", "A test machine running 10 known AI tools shows all 10 by name and kind", "Done: test with fake local model process"),
    ("FR-14", "A program talking to a listed AI service shows that service's name", "Done: connections to Anthropic API named"),
    ("FR-26", "The survey refuses public address ranges and asks for confirmation first", "Done: CLI question and dashboard dialog; API refuses without permission"),
    ("NFR-11", "24 h of normal browsing produces no \"possible scan\" notice", "Fixed after test (EC-04); 24 h soak planned"),
    ("NFR-18", "A captured tripwire reply contains only the fixed notice and one-off link", "Done: reply inspected"),
]

EDGE = [
    ("EC-01", "Not run as administrator", "Warns that some programs and connections may be hidden, then continues.", "FR-45, NFR-29"),
    ("EC-02", "Tripwire port already in use", "Skips that port and lists which tripwires opened.", "FR-18"),
    ("EC-03", "AI service shares its address with other websites", "Names the service but treats it as likely, and also uses the program's own identity.", "FR-14, NFR-13"),
    ("EC-04", "Own outgoing connections look like a scan", "Counts only connections to ports the device is listening on. Found in testing.", "FR-20, NFR-11"),
    ("EC-05", "Spreadsheet library missing", "Writes a CSV file instead and says so.", "FR-37"),
    ("EC-06", "Damaged line in a log file", "Skips that line and builds the spreadsheet from the rest.", "FR-31"),
    ("EC-07", "Very large network (e.g. /16)", "Surveys only the device's own /24.", "FR-26"),
    ("EC-08", "Router address unknown (e.g. on a VPN)", "Skips the router view and says why.", "FR-24"),
    ("EC-09", "DeezAI matches its own signatures", "Ignores its own process.", "FR-01"),
    ("EC-10", "Short tool names match unrelated programs", "Short names match whole words only.", "FR-01, NFR-10"),
    ("EC-11", "Android VPN slot already used by another VPN", "Falls back to permission checks and explains why traffic labels are off.", "FR-15"),
    ("EC-12", "Prober ignores the agent notice", "Still logs the tripwire touch; no conclusion drawn from silence.", "FR-49, FR-50"),
    ("EC-13", "Router does not answer probes", "Reports \"not reachable from here\" instead of \"closed\".", "FR-24"),
    ("EC-14", "Held program closes before Freeze", "Says it could not be frozen; the item stays held.", "FR-58"),
    ("EC-15", "Bluetooth library or adapter missing", "Explains what is needed; nothing else changes.", "FR-59"),
    ("EC-16", "Computer is on a public network", "Refuses the network scan and says why.", "FR-26"),
    ("EC-17", "Wrong vault or data passphrase", "Nothing is decrypted; Security lab logs the attempt; data passphrase allows 3 tries.", "FR-76, FR-77"),
    ("EC-18", "Encrypted data but no passphrase given", "Encrypted records are skipped, never shown garbled; DeezAI asks for the passphrase.", "FR-77"),
    ("EC-19", "Serial port busy or device resets on open", "Reports it could not open; DTR is held low so boards are not reset.", "FR-80"),
    ("EC-20", "No GPU, or nvidia-smi not installed", "Falls back to system counters; otherwise says plainly no counters are available.", "FR-89"),
    ("EC-21", "No working container engine", "The sandbox refuses to run code rather than running it unprotected.", "FR-84, NFR-41"),
    ("EC-22", "First look of the AI tracker", "Everything found is the starting point; nothing is reported as new.", "FR-90"),
    ("EC-24", "Someone on the network tries to pair or send fake reports", "Wrong code refused (5 tries, 10 minutes); reports need the device key; replays and old reports refused.", "FR-100"),
    ("EC-23", "A provider moves its training setting", "The record shows when it was last checked and asks for a re-check after 90 days.", "FR-92"),
    ("EC-25", "Virtual machine or container", "Temperatures and BIOS details are not shared; DeezAI says so and points to the hypervisor for updates.", "FR-102, FR-103"),
    ("EC-26", "Screenshot with words in it", "DeezAI cannot read text inside pictures; it says so and offers cover-up boxes.", "FR-117"),
    ("EC-27", "A watched server's certificate is not trusted", "Shown as 'Certificate problem' with the reason; no data is sent.", "FR-112"),
    ("EC-28", "Online lookups switched off", "Cloud status asks to switch them on; the BIOS check uses fwupd's existing list.", "FR-103, FR-113"),
    ("EC-30", "No Docker or Podman for the CTF sandbox", "Nothing runs; the page says what to install. The file inspector and toolbox still work.", "FR-123"),
    ("EC-31", "Message checker finds nothing", "It says that no signs found is not a guarantee and to check another way before giving money, codes or logins.", "FR-127"),
    ("EC-32", "Too few rows for a model", "The Data lab says how many usable rows there are and that it needs at least 10; nothing crashes.", "FR-136"),
    ("EC-33", "Cloud helper busy (503)", "Waits briefly and tries once more, then a lighter model, then the backup helper; otherwise the built-in answer with the provider's own reason.", "FR-152"),
    ("EC-34", "Not enough drive space for a model", "The download is refused with the free space and what is needed; the guide explains how to make room.", "FR-152"),
    ("EC-35", "No home network remembered", "Away rules apply until the person says the current network is home.", "FR-155"),
    ("EC-36", "Browser closes a connection early", "Ignored quietly; no traceback.", "NFR"),
    ("EC-37", "DeezAI closed while airplane mode had online lookups off", "The saved online choice is untouched; on the next start the rules apply again from it.", "FR-157"),
    ("EC-38", "Screenshot from a tablet over the network", "Browsers only allow screen capture on the computer itself (localhost); DeezAI says to use the tablet's own screenshot buttons.", "FR-160"),
    ("EC-40", "Sign-in not set up yet and opened from a tablet", "Refused: the first sign-in can only be made on the DeezAI computer; the tablet is told so.", "FR-165"),
    ("EC-41", "Signed out while a page is open (idle, or DeezAI restarted)", "The next call returns to the sign-in page and then back to the same page.", "FR-165"),
    ("EC-42", "This computer's GPU is not in the reference list", "Its memory is filled in from the gauge and the person is asked for its bandwidth; the calculator shows memory only until then.", "FR-167"),
    ("EC-45", "DeezAI is a packaged program and cannot read its own source", "The self-check shows the audit and manifest made at build time and the program's own SHA-256 to compare with SHA256SUMS.txt.", "FR-175"),
    ("EC-46", "A file differs from the release manifest", "The trust page names each changed, missing or extra file and the verdict turns red; nothing is changed or deleted.", "FR-175"),
    ("EC-47", "The same link is saved twice, or saved again after removing it", "No copy is made: the item moves back to the top as unread, out of the bin, into the slat chosen this time.", "FR-196"),
    ("EC-48", "The reading list was made by a newer DeezAI", "It is not opened or changed; the page says to update DeezAI. An older list is backed up (reading.db.bak-vN) before it is upgraded.", "FR-196"),
    ("EC-49", "A slat with items is deleted", "Its items, and any slats inside it, move to Unsorted; Unsorted itself cannot be deleted and at least 6 slats remain.", "FR-196"),
    ("EC-50", "A saved link is behind a paywall, needs a sign-in, or is a file", "No copy is made; the link is kept and the page says why. DeezAI never uses the browser's sign-ins to get round it.", "FR-198"),
    ("EC-51", "A saved page redirects to this computer, the home network or a cloud metadata address", "The redirect is not followed and nothing is fetched from it.", "FR-198"),
    ("EC-52", "A link is shared while DeezAI cannot be reached", "The phone keeps it and says so; it is added the next time the Reading list opens on the home network.", "FR-199"),
    ("EC-53", "A phone token is wrong, revoked or used too often", "The Shortcut gets a plain message (401 or 429) and nothing is saved; a token never opens anything else in DeezAI.", "FR-199"),
    ("EC-54", "A PDF is scanned pictures, damaged, or pypdf is not installed", "It is still kept and opens as normal; the page says it cannot be searched and why.", "FR-200"),
    ("EC-55", "A Shortcut (add-only) token is used to read the list", "Refused with 401 and a plain message; nothing is returned.", "FR-202"),
    ("EC-56", "A feed is unreachable, isn't a feed, or contains a DOCTYPE or ENTITY declaration", "That feed is skipped with its reason shown beside it; the other feeds are still collected.", "FR-206"),
    ("EC-43", "A tracked CTF has no end date (TryHackMe room)", "It is never removed automatically; the person can Keep it or set an end date.", "FR-169"),
    ("EC-44", "Online lookups are off when finding or auto-adding CTFs", "Nothing goes online; the page says to switch online lookups on. Adding from a link still works offline.", "FR-169"),
    ("EC-39", "Browser storage full", "The oldest big results are dropped first, then the oldest runs; the run itself is still listed.", "FR-158"),
    ("EC-29", "An AI program runs in an interpreter", "The memory check names the runtime (e.g. Python) and explains that the language itself prevents most buffer overflows.", "FR-104, FR-105"),
]

TRACE = [
    ("Seeing AI on the device", "FR-01 to FR-08", "scan_processes(), PROCESS_SIGNATURES, RISK", "Covered (desktop)"),
    ("Android and tablet", "FR-09 to FR-12, FR-15, FR-21, FR-46", "Design only (section 5.3)", "Planned"),
    ("What AI talks to", "FR-14, FR-17", "scan_network(), watch()", "Covered"),
    ("Probing check", "FR-18 to FR-20, FR-49, FR-50", "Tripwire, agent_notice(), watch()", "Covered"),
    ("Network and router", "FR-22 to FR-26", "survey_lan(), default_gateway(), arp_table()", "Mostly covered"),
    ("Logs flow", "FR-27 to FR-30", "add(), log_event()", "Mostly covered"),
    ("Conclusive spreadsheet", "FR-31 to FR-38", "write_spreadsheet(), verdict(), write_report()", "Covered"),
    ("Using the app", "FR-39 to FR-48, FR-51, FR-52, FR-60, FR-61", "main(), helper(), once_mode(), ui.py, dashboard.html", "Mostly covered"),
    ("Agents and holding area", "FR-53 to FR-58", "agent_states(), hold(), holding_action(), dashboard", "Covered"),
    ("Nearby Bluetooth", "FR-59", "scan_nearby() (needs bleak)", "Partial: untested on hardware"),
    ("Security, privacy and power-user", "FR-62 to FR-81", "fingerprint(), route(), usage_sample(), security.html, vault.py, secure_store.py, extension/, mini.html, serial_listen()", "Mostly covered; live online checks and extension untested here"),
    ("Computer health and memory safety", "FR-102 to FR-105", "stats.py, firmware.py, hardening.py, codetype.py, web/stats.html", "Covered; temperatures/BIOS need real hardware"),
    ("Cryptography and quantum", "FR-106 to FR-109", "cryptocheck.py, web/crypto.html", "Covered; FR-109 planned"),
    ("Hardware lab", "FR-166, FR-167, FR-171, FR-176, FR-178, FR-179", "hwlab.py, hak5kit.py, web/hardware.html, gpu.py", "Covered"),
    ("CTF downloads, tracked CTFs, VM card", "FR-168 to FR-170", "ctf.py, web/ctf.html, web/dashboard.html", "Covered; live CTFtime fetch untested from the build sandbox"),
    ("Editors, agent managers, servers", "FR-110 to FR-114", "editors.py, servers.py, signatures.py, web/code.html, web/stats.html", "Covered; cloud feeds untested from the build sandbox; FR-114 planned"),
    ("Notes and personal data", "FR-115 to FR-117", "notes.py, web/notes.html", "Covered"),
    ("Cube, CTF corner and awareness", "FR-118 to FR-165", "signin.py, web/signin.html, web/common.js, web/common.css, web/outputs.html, tally.py, ctf.py, cookies.py, perms.py, datawatch.py, analysis.py, cyberai.py, secmine.py, vpn.py, brains.py, chats.py, place.py, web/secmine.html, web/code.html, web/lab.html, sandbox.py, web/dashboard.html, web/ctf.html, docs/ctf/", "Covered"),
]


def md_table(head, rows):
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    out += ["| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows]
    return "\n".join(out)


def appendix():
    p = ["## Appendix A. Requirements catalogue",
         "Status shows what the desktop prototype meets today. Desktop = Windows, macOS and Linux; Android = phones and tablets; Network = router, switch and other devices, surveyed from a desktop or tablet.",
         "### A.1 Functional requirements"]
    rows = []
    for area, items in FR:
        rows.append([f"**{area}**", "", "", "", "", ""])
        rows += [list(i) for i in items]
    p.append(md_table(["ID", "Feature", "What it does", "MoSCoW", "Platform", "Status"], rows))
    p.append("### A.2 Non-functional requirements")
    rows = []
    for area, items in NFR:
        rows.append([f"**{area}**", "", "", "", ""])
        rows += [list(i) for i in items]
    p.append(md_table(["ID", "Quality", "Requirement", "Target", "MoSCoW"], rows))
    p.append("### A.3 Won't have (this release)")
    p.append(md_table(["ID", "Item", "Reason"], WONT))
    p.append("### A.4 Acceptance checks (Must requirements and key targets)")
    p.append(md_table(["ID", "Passes when", "Prototype evidence"], ACCEPT))
    p.append("### A.5 Edge cases")
    p.append(md_table(["ID", "Edge case", "What DeezAI does", "Links"], EDGE))
    p.append("### A.6 Prototype traceability")
    p.append(md_table(["Area", "Requirements", "Prototype evidence (deezai.py)", "Status"], TRACE))
    return "\n\n".join(p)


def counts():
    from collections import Counter
    f = Counter(i[3] for _, it in FR for i in it)
    n = Counter(i[4] for _, it in NFR for i in it)
    s = Counter(i[5] for _, it in FR for i in it)
    return f, n, s


if __name__ == "__main__":
    import sys
    if "--counts" in sys.argv:
        print(counts())
    else:
        print("# DeezAI requirements\n\n" + appendix().replace("## Appendix A. Requirements catalogue\n\n", ""))
