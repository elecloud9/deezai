# DeezAI

**AI awareness for your own devices, plus an open notebook of investigations into AI hardware, security and networks.**

AI is now on every computer: assistants, agents that act on their own, apps that can see your screen, local models,
and programs that quietly talk to cloud AI services. DeezAI shows you, in plain English, **what AI is on your device,
what it is talking to, whether anything is probing you, and what it is taking**. It runs on your own computer, keeps its
findings there, and never blocks or attacks anything.

Around that core, DeezAI holds **labs**: the author's personal investigations into the wider field AI now lives in
(XR headsets, AI chips, Raspberry Pi and Node-RED, IoT and industrial control, firewalls and home labs, pentest
hardware, encryption, Active Directory with Bash, capture-the-flag practice), shared so that others can learn from them
and comment. They are reference and learning material, checked in December 2026, not professional advice, and nothing
in them scans or changes anything.

> **Status:** version 1.0, the first public release ([what's new](CHANGELOG.md)). A personal project, provided as is, with no warranty or support. Feedback is very welcome
> (see [Feedback and suggestions](#feedback-and-suggestions)). Licence: free for personal, study and research use
> ([PolyForm Noncommercial 1.0.0](LICENSE)); see [Licence](#licence).

**New here?** Read **[What DeezAI is and how to use it](docs/using-deezai.md)** (15 minutes, no technical background needed).

> **A note for people:** [AGENTS.md](AGENTS.md) and [CLAUDE.md](CLAUDE.md) are instructions for AI coding agents, not
> for you. Changes to DeezAI are made by an agent that has read them, on its own branch, and reviewed by the owner.
> To suggest a change, open an issue: see [Feedback and suggestions](#feedback-and-suggestions).

---

## Contents

- [The idea in one picture](#the-idea-in-one-picture)
- [What you need](#what-you-need)
- [Install and start](#install-and-start)
- [Signing in, accounts and roles](#signing-in-accounts-and-roles)
- [Home and away](#home-and-away)
- [What's inside](#whats-inside)
- [Sharing DeezAI with other people](#sharing-deezai-with-other-people)
- [Data and privacy](#data-and-privacy)
- [Command-line options](#command-line-options)
- [Documents](#documents)
- [Feedback and suggestions](#feedback-and-suggestions)
- [Tests and checks](#tests-and-checks)

---

## The idea in one picture

| Part | Question it answers | Where |
| --- | --- | --- |
| **Awareness (the core)** | What AI is here? What is it talking to? Is anything probing me? What is it taking? | Dashboard |
| **Security lab** | What do attackers and defenders actually use, and how do I practise safely? | Security lab, CTF corner, Security analytics |
| **Hardware lab** | What can AI hardware and connected devices do, and how are they attacked and protected? | Hardware lab |
| **Learning pages** | How do I script, encrypt, analyse data and run my own lab? | Code editors, Cryptography, Data lab, Notepad |

Principles that hold everywhere:

- **Awareness, not control.** The only action is **Freeze**: it pauses an AI program on your own computer when you press
  it, and **Unfreeze** undoes it.
- **Metadata, never content.** Program names, addresses and amounts; never messages, pages, files or keystrokes.
- **Your data stays on your computer.** Online lookups are off until you switch them on.
- **Ask first, home only.** Anything that touches your network asks first and only works on your remembered home network.
- **Safe by design.** DeezAI checks its own code (`/trust`, `--self-check`); CI runs the self-audit, `bandit` and `pip-audit` on every change.

---

## What you need

| | For your own computer | To host it for others (see [hosting](docs/hosting.md)) |
| --- | --- | --- |
| **Operating system** | Windows 10/11, macOS 12+, or Linux | Debian 12/13, Ubuntu 22.04/24.04 or Raspberry Pi OS 64-bit (or the Windows home-sharing script) |
| **Python** | 3.11 or newer | 3.11 or newer (installed by the script) |
| **Memory (RAM)** | about 100–150 MB while running; any computer with 4 GB is fine | 1 GB minimum, 2 GB comfortable (DeezAI + Node-RED + Caddy use about 300 MB) |
| **CPU** | any 64-bit processor; under 1% of a core when idle | 1–2 cores; Raspberry Pi 3 or newer |
| **Disk** | about 100 MB, plus a few MB of findings a day | about 450 MB with Node-RED; 2 GB free recommended |
| **Browser** | current Chrome, Edge, Firefox or Safari (Chrome/Edge 111+, Firefox 121+, Safari 17+) | same, for everyone who uses it |
| **Internet** | **once**, to download Python packages | once, to install; a public name needs Let's Encrypt to reach it |
| **Optional** | Docker or Podman (Sandbox, Bash lab); Ollama or LM Studio and 4–16 GB RAM for an offline AI helper | Node.js 22.9+ for Node-RED (installed by the script) |

**Offline:** after installing, DeezAI works with no internet at all; every check runs on the computer. Online lookups
(CVE news, internet-provider details, cloud AI helper) stay off until you switch them on. For a computer that never has
internet, download the packages elsewhere and copy them across: see [Offline install](docs/hosting.md#internet-and-working-offline).

---

## Install and start

### Easiest on Windows: double-click

1. Download DeezAI: either **`DeezAI.exe`** from the [Releases page](https://github.com/elecloud9/deezai/releases)
   (no Python needed), or the code with the green **Code → Download ZIP** button (then unzip it).
2. Double-click **`Start DeezAI.bat`** in the DeezAI folder. It opens the dashboard at `http://127.0.0.1:8765/`.
   - It uses `DeezAI.exe` if it finds one in the same folder or in your Downloads folder.
   - Otherwise, the first time, it installs Python 3.13 if needed (with winget) and sets DeezAI up, which takes a
     minute or two. Later starts are instant.
3. Keep the black DeezAI window open while you use the dashboard; close it to stop DeezAI.

Double-clicking `DeezAI.exe` opens the dashboard in its own full-screen window with no browser header (it uses Chrome or Edge;
F11 leaves full screen, and without them it opens your normal browser). From a terminal, add `--window` to `--ui` for the same.

If double-clicking `DeezAI.exe` only shows a text report in a black window (some downloads do), use
`Start DeezAI.bat` or run `DeezAI.exe --ui`. No GitHub account is needed for any of this.

### Step by step (Windows, macOS, Linux)

| You have | Follow |
| --- | --- |
| Windows, macOS or Linux | [`docs/install-deezai.html`](docs/install-deezai.html): step by step, with copy buttons |
| A Windows 11 laptop you take to university or work | [`docs/install-windows-laptop.md`](docs/install-windows-laptop.md): install at home, demo safely on shared Wi-Fi |

Quick version, in the DeezAI folder:

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (PowerShell: .\.venv\Scripts\Activate.ps1)
source .venv/bin/activate         # macOS / Linux
python -m pip install -r requirements.txt
python deezai.py --ui             # dashboard at http://127.0.0.1:8765/
```

Then, every day, start it with the home-aware script:

```bash
.\tools\start-deezai.ps1          # Windows
tools/start-deezai.sh             # Linux / macOS
```

Just want a one-time check? `python deezai.py --once` checks once, saves a report to your Desktop, then offers to remove itself.

Run as Administrator (Windows) or with `sudo` (macOS/Linux) to see every program. DeezAI works without it but may miss some.

**Updating:** DeezAI never updates itself. To see if there is a new version, open **Is DeezAI safe?** and press **Check for a new version** (this needs Online lookups; only the release number comes back). If there is one, the dashboard shows "New version … available".
- `DeezAI.exe` / `DeezAI`: close DeezAI, download the new file from the [latest release](https://github.com/elecloud9/deezai/releases/latest), put it where the old one was, and start it again. Your `deezai_data` folder stays as it is.
- From git: `git checkout main`, `git pull`, then restart DeezAI (it reads its pages when it starts).

---

## Signing in, accounts and roles

The first time you open the dashboard on the DeezAI computer it asks you to create an **owner** account: a username
and a PIN (6 or more digits) or a password. Only a salted scrypt hash is kept (`deezai_data/signin.json`).

| Role | Can do | Security lab |
| --- | --- | --- |
| **owner** | Everything, and manage accounts | yes |
| **user** | Everything except accounts | if an owner allows it |
| **viewer** | Look at every page, change nothing | never |

- Add people on **Dashboard ▾ > Host & accounts** (owners), or `python deezai.py --add-account NAME --role user`.
- While the dashboard is open you stay signed in. You sign in again after 2 hours with no DeezAI page open, when the browser closes, or when DeezAI restarts. Signing out locks every DeezAI window, and the Security lab.
- Five wrong tries pause that username and that address for 5 minutes.
- Forgot it? On the DeezAI computer: `python deezai.py --reset-signin` (removes all accounts; the next visit creates a new owner). **Change my PIN** is on the sign-in page.
- The Security lab keeps its own passcode on top.

---

## Home and away

DeezAI can tell your home network from anywhere else. Run this **once, at home**:

```bash
.\tools\start-deezai.ps1 -RememberHome      # Windows
tools/start-deezai.sh remember-home         # Linux / macOS
```

Then start it with the same script, without the extra word, wherever you are:

| Where | What happens |
| --- | --- |
| **At home** (your router recognised) | Every feature is available; each still asks before it touches your network. Add `-Tablet` / `tablet` to open it from your phone or tablet with a key link. |
| **Away** (university, eduroam, café, work, or no home remembered) | Tripwires answer only on this computer and stay silent. The dashboard stays on this computer. Network scans, router checks, Bluetooth, household pairing and serial listening are off. A **✈ Away mode** badge shows. |

DeezAI recognises home from what the computer already knows (the router's address and hardware address, and the Wi-Fi
name). Nothing is sent. Force either with `--place home` or `--place away`.

---

## What's inside

The bar at the top of every page has three buttons: **Dashboard**, **Security lab** and **Hardware lab**. Each ▾ opens
a menu of its sections; the page you are on lights up.

### Awareness (Dashboard)

| Feature | What it does |
| --- | --- |
| **Overview and attention levels** | Today's findings as **Needs a look**, **Worth knowing** or **For info**, in plain words |
| **AI on this device** | Every AI program, local model servers (Ollama, LM Studio) and the cloud AIs they talk to |
| **AI agents** | Each agent shown as **Active**, **Sleeping** or **In stasis**; **Allow** or **Hold back** |
| **Tripwires and message board** | Harmless ports that record anything probing you and ask AI agents to identify themselves; agents can leave a message |
| **Holding area and Freeze** | Anything that looks unsafe, with its evidence; **Freeze** pauses the program (reversible); **Practise Freeze safely** |
| **What it takes** | Which kinds of folder AI programs read, and how much (never file names) |
| **Usage meter, free and paid AI** | Minutes each AI was in use; which bill per use, with daily limits |
| **What's normal** | Learns your usual agents, connections and hours for 7 days, then flags what's new |
| **Helper** | Plain-English answers from a free AI model on this computer: Helper's brain sets it up with one button (install Ollama, then Download and set up). Built-in answers otherwise. Claude, Gemini, ChatGPT and Grok with your own key are under More options › Cloud AI |
| **Search, Function cube** | **Ctrl+K** finds anything; every tool on a cube you can turn |
| **Cookies and site permissions, permissions log** | Which sites may use camera, microphone or location; every permission you gave DeezAI |
| **Is DeezAI safe?** (`/trust`) | DeezAI reads its own code for risky calls, lists every program it runs and network part it has, and checks its files against the signed release list |
| **Host & accounts** (`/hosting`) | Accounts and roles; how DeezAI is being served |

### Hardware lab (personal investigations, reference only)

| Section | Covers |
| --- | --- |
| **XR headsets** | What headsets' AI can see and hear, and an XR threat matrix |
| **Compute silicon and AI limits** | GPU, CPU and NPU reference cards, a calculator for which AI models fit and how fast they write |
| **Small models: guard rails and teaching** | Why small AI models make mistakes, ten guard rails, from better context to LoRA fine-tuning, guard models; three DeezAI specialist helpers (Dashboard, Security, Hardware) built in Ollama |
| **Raspberry Pi, Pico, Arduino and HATs** | Boards and add-ons, and their security |
| **Power supplies and PoE** | What phones, laptops, PCs and lab boards need, Power over Ethernet classes, and finding a fault safely from the outside |
| **Connectors and cables** | 50 plugs and sockets with DeezAI's own drawings, what each carries, and links to free photos |
| **Cabinets and racks** | Rack units and 19-inch sizes, what goes in a cabinet (switches, servers, KVM, console servers, serial to network, radio and satellite, PDUs, UPS), dual A and B power, planning, security, and a drawn 42U example |
| **Node-RED on a Raspberry Pi** | Install Node-RED 5, flows, Dashboard 2.0, securing it, remote access; a tested example dashboard to download |
| **RF and everyday IoT; How IoT and ICS get hacked** | Who, what, why, where, when and how; real incidents (Mirai, Stuxnet, Triton, FrostyGoop…) and the defences; a ten-minute home check |
| **ICS, SCADA and PLCs** | Industrial controllers and how to harden them |
| **VMs, containers & cloud** (`/cloud`) | Three tabs. **Virtual machines & ISOs**: every VM program and ISO download in one place, checking a download, and the Proxmox lab (one to three nodes, storage, networking, `pvecm`, QDevice, HA). **Containers**: a ten-task Docker tutorial, Podman, putting an AI agent (OpenClaw) in a box, and staying safe. **Cloud computing**: IaaS/PaaS/SaaS and an eight-task private cloud on Proxmox |
| **Firewall lab** | OPNsense and pfSense, VLANs, Suricata IDS/IPS, WireGuard, logs to Wazuh |
| **Pentest hardware field guide** | Know the common USB, Wi-Fi and network attack gadgets when you see them (no shopping links) |

### Security lab (own passcode)

| Page | Covers |
| --- | --- |
| **Security lab** (`/security`) | Security tools on this computer, prober handshakes, CVE watch, OWASP Top 10 for LLMs, cybersecurity AI tools and what is lawful, key vault |
| **Security analytics** (`/secmine`) | Suspicious domains, links and emails; behaviour; alert priority |
| **CTF corner** (`/ctf`) | People and scams awareness, toolbox, file inspector, a locked-down Sandbox, Red/blue/SOC with Wazuh dashboards, pentest hardware and defences, Kali/ISOs/VMs, your CTFs |

### Learning pages

| Page | Covers |
| --- | --- |
| **Code editors** (`/code`) | Editors with AI features found on this computer, learning with the agent in VS Code, editors in the browser, and AI agent managers. |
| **Code tutorials** (`/tutorials`, its own top button) | a **Python security tutorial** (LabWatch: logs, file integrity, secrets, safe reports, Windows + VS Code); an **HTML and CSS security tutorial** (the LabWatch report page: layout, dark mode, contrast, print, Content Security Policy); a **SCADA and ladder logic tutorial** (traffic lights and a water tank with live demos, OpenPLC, Node-RED, defending control systems); a **C# security tutorial** (LogonCheck: classes, inheritance, safe files and password hashing, Windows sign-in events, .NET 10); an **AI security tutorial** (LabMate, nine levels: local models with Ollama, RAG, agents and MCP, prompt injection, guard rails and sandboxes, training a tiny model, LoRA fine-tuning); a **JavaScript security tutorial** (a password and link checker on Node.js: passphrases, reused passwords, least privilege, look-alike links); a Bash course from first script to an **Active Directory-style organisation**: users, AGDLP groups, joiners/movers/leavers, logon hours, password policy, delegation, backup, test restore, cron. **Try it in the Sandbox** without a VM |
| **Cryptography** (`/crypto`) | How DeezAI encrypts; post-quantum readiness; key sizes and strength (RSA-2048/3072/4096, P-256/P-384, SHA-256/384, ML-KEM, ML-DSA), CNSA and NIST deadlines; check a public key or certificate |
| **Index** (`/index`) | Everything DeezAI says on one A to Z wheel: a glossary of terms, code snippets with Copy (Bash and lab commands), diagram guides for UML visual modelling and design analysis (class, object, use case, activity, sequence, state, component, deployment, flowchart, ER, network, data-flow, attack tree) with examples you can paste into draw.io as Mermaid, worked examples and web links. The Index links to free online help and never copies it |
| **Data lab** (`/lab`) | What AI programs take from your folders; clustering, regression, decision trees on your own data |
| **Computer statistics, Router and VPN, Notepad** | Hardware health; your router, provider and VPN; private notes and a safe-paste area |
| **Reading list** (`/reading`) | Articles, recipes and manuals you save, per account, in 6 to 8 venetian-blind slats with drag and drop; clean offline copies without adverts in a Reader view; PDF manuals, searchable with a ready-made reference; read, keep or remove (30-day bin); send links from a phone or tablet ([guide](docs/reading-list.md)). The Android app is parked on the `android-app` branch. Opened from the spider web on the dashboard. Kept in your own data folder, safe across updates |

---

## Sharing DeezAI with other people

| Way | For | How |
| --- | --- | --- |
| From your Windows PC at home | Family or housemates | `.\tools\host\host-windows.ps1 -Owner yourname` |
| A Raspberry Pi or VM on your network | A home lab, classroom or office; adds Node-RED | `sudo ./tools/host/host-linux.sh --lan` |
| A server reached from anywhere | Colleagues and testers off-site | `sudo ./tools/host/host-linux.sh --domain deezai.example.org --email you@example.org` |

Everything (requirements, certificates, a private VPN option, what the scripts change, backups) is in
**[docs/hosting.md](docs/hosting.md)**. Remember that DeezAI watches the computer it runs on: on a server, everyone
sees the server's AI, not their own laptop's.

---

## Data and privacy

- Findings go straight to `deezai_data/` (one JSON line per finding, plus a readable log). **Encrypted data mode**
  (`--encrypt-data`) keeps everything AES-256-GCM encrypted with your passphrase.
- Reports and spreadsheets are made only when you ask (**Make a report**, `--summarise-only`, `--spreadsheet`,
  `--export data.zip`) and go to `deezai_reports/`.
- `deezai_data/` and `deezai_reports/` are never committed to git (see `.gitignore`).
- Logs contain program names, addresses and device names: remove the network sheet before sharing a spreadsheet.
- DeezAI does not monitor other people's AI use.

---

## Command-line options

| Option | Effect |
| --- | --- |
| `--ui` / `--ui-host` / `--ui-port` / `--mini` | Dashboard; `--ui-host 0.0.0.0` shares it on your home network with a key link |
| `--ui-key KEY` | A fixed network key instead of a new one each start (or `DEEZAI_UI_KEY`) |
| `--public-url URL[,URL]` | Hosted behind a web server: listen on 127.0.0.1, treat every visitor as remote |
| `--add-account NAME --role owner\|user\|viewer [--lab]`, `--list-accounts`, `--remove-account NAME`, `--reset-signin` | Accounts |
| `--place auto\|home\|away`, `--remember-home`, `--forget-homes` | Home and away rules |
| `--once` | One-time check, report to Desktop, then remove the app |
| `--lan` / `--nearby` | Survey your own network / listen for Bluetooth devices (ask first; home only) |
| `--watch SECONDS`, `--no-agent-notice` | Keep watching with tripwires; silent tripwires |
| `--online` | Allow free online lookups (internet provider, Hugging Face, CVEs, cloud helper) |
| `--explain` / `--ask "..."` | Helper on the command line |
| `--tracker` / `--gpu` / `--inapp` / `--containers` / `--ports` / `--serial` | Individual checks |
| `--encrypt-data` / `--change-data-passphrase` / `--retention DAYS` | Data protection |
| `--install-service` / `--uninstall-service` / `--service-status` / `--notify` | Start at sign-in; calm notifications |
| `--logdir` / `--reportdir` / `--export` / `--summarise-only` / `--spreadsheet` / `--xlsx` / `--report` | Where data goes; reports |
| `--self-check` | DeezAI checks its own code and files |

Tripwire ports: 2222, 2323, 8081, 8443, 9200, 11435, 13389. Away from home they listen on this computer only.

---

## Documents

| Document | About |
| --- | --- |
| [`docs/using-deezai.md`](docs/using-deezai.md) | **What DeezAI is and how to use it**: a guided tour for first-time users and reviewers |
| [`docs/install-deezai.html`](docs/install-deezai.html) | Install on Windows, macOS or Linux, step by step |
| [`docs/install-windows-laptop.md`](docs/install-windows-laptop.md) | A Windows 11 laptop for university: install, home/away, demo checklist |
| [`docs/hosting.md`](docs/hosting.md) | Share DeezAI and Node-RED: accounts, a Pi or VM, a server, requirements, offline install |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How to suggest changes, report problems and propose code (branch rules) |
| [`AGENTS.md`](AGENTS.md) | Agent notes: what an AI coding agent must read before changing DeezAI |
| [`CHANGELOG.md`](CHANGELOG.md), [`docs/launch.md`](docs/launch.md) | What changed in each version; the owner's launch checklist |
| [`docs/REQUIREMENTS.md`](docs/REQUIREMENTS.md) | 188 functional and 50 non-functional requirements, 46 edge cases (generated by `docs/catalogue.py`) |
| [`docs/enterprise.md`](docs/enterprise.md) | DeezAI for organisations (design, not built) |
| [`docs/streaming.md`](docs/streaming.md) | Live information |
| [`docs/ctf/`](docs/ctf/) | Sandbox images (Kali, Bash lab) and a Vagrant VM |
| [`docs/install-lookyai-windows.html`](docs/install-lookyai-windows.html), [`lookyai/README.md`](lookyai/README.md) | LookyAI test lab: a pretend AI agent probes a VM and DeezAI must notice |
| [`extension/README.md`](extension/README.md) | Browser button for Chrome and Edge |
| [`showcase/`](showcase/) | Public, code-free showcase |

Brand files are in [`docs/brand/`](docs/brand/).

---

## Feedback and suggestions

Comments, ideas and problem reports are very welcome:

- **Suggest an idea or report a problem:** open an issue on GitHub with the *Suggestion* or *Problem* form.
- **Email the maker:** [elecloud09@gmail.com](mailto:elecloud09@gmail.com?subject=DeezAI), also in DeezAI under *Is DeezAI safe? › Contact the maker*.
- **Want to change it?** Please don't edit the code by hand. DeezAI is changed by **AI coding agents**: open an
  issue describing what you want, give it to your agent (Claude Code, Codex, Copilot agent…), and the agent works on its
  own branch after reading [AGENTS.md](AGENTS.md), the agent notes. You review what it did; the owner reviews and
  merges. See [CONTRIBUTING.md](CONTRIBUTING.md).
- Please never post personal data, passwords, keys or screenshots that show them.

---

## Tests and checks

```bash
python -m pip install pytest
python -m pytest tests            # 82 tests
python deezai.py --self-check     # DeezAI checks its own code and files
```

---

## Licence

DeezAI is **free for personal, study and research use** under the
[PolyForm Noncommercial License 1.0.0](LICENSE). You may run it, read the code, change it and share it for any
non-commercial purpose: at home, in teaching and learning, in research, or in a charity, school, university,
public body or government. Using it to make money, or inside a company's work, needs the author's permission: open an
issue or contact elecloud9 on GitHub.

The names **DeezAI** and **LookyAI** and their logos are not licensed for use as the name or logo of anything else.

DeezAI comes with no warranty. It is an awareness and learning tool, not antivirus or security software.

Required Notice: Copyright (c) 2026 elecloud9 (https://github.com/elecloud9/deezai)
