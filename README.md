# DeezAI

An **awareness** app that shows, in plain English, what AI is on your computer and what it is up to.

- **What AI is here?** Assistants, agents that can act for you, apps that can see your screen, local models,
  browser automation, and the cloud AIs your programs talk to.
- **What is it talking to?** Which programs connect to AI services such as OpenAI, Anthropic, Google and Copilot.
- **Is anything probing me?** Harmless *tripwire* ports record anything that pokes at your computer, and ask any
  AI agent to stop and identify itself.
- **What is it taking?** Which folders AI programs read, and how much, measured on your own computer only.

DeezAI is **not** antivirus. It never blocks, deletes or attacks anything on its own. The only action it can take
is **Freeze**: it pauses an AI program on your own computer when you press the button, and **Unfreeze** undoes it.

> **Status: early-stage personal project, provided as is, with no warranty or support.** See [LICENSE](LICENSE).

---

## Install

| You have | Follow |
| --- | --- |
| Windows, macOS or Linux | [`docs/install-deezai.html`](docs/install-deezai.html): step by step, with copy buttons |
| A Windows 11 laptop you take to university or work | [`docs/install-windows-laptop.md`](docs/install-windows-laptop.md): install at home, demo safely on shared Wi-Fi |

Quick version, in the `ai-watch` folder:

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (PowerShell: .\.venv\Scripts\Activate.ps1)
source .venv/bin/activate         # macOS / Linux
python -m pip install -r requirements.txt
python deezai.py --ui             # dashboard at http://127.0.0.1:8765/
```

Just want a one-time check? `python deezai.py --once` checks once, saves a report to your Desktop, then offers to remove itself.

Run as Administrator (Windows) or with `sudo` (macOS/Linux) to see every program. DeezAI works without it but may miss some.

## Signing in

The first time you open the dashboard on the DeezAI computer it asks you to create a username and a PIN (6 or more digits) or a password. Only a salted scrypt hash is kept, in `signin.json` in the DeezAI folder. After that every page asks you to sign in; while the dashboard is open you stay signed in, and windows opened from it never ask again; you sign in again after 2 hours with no DeezAI page open, when the browser closes, or when DeezAI restarts. Signing out in any window locks every DeezAI window at once (and the Security lab). Five wrong tries pause sign-in for 5 minutes. Change it with **Change my PIN** on the sign-in page; if you forget it, run `python deezai.py --reset-signin` on the computer and set a new one. Sign out with ⏻ in the Activity bar. The Security lab keeps its own passcode on top.

## Home and away

DeezAI can tell your home network from anywhere else. Run this once at home:

```bash
tools/start-deezai.sh remember-home         # Linux / macOS
.\tools\start-deezai.ps1 -RememberHome      # Windows
```

Then start it with the same script, without the extra word, wherever you are:

| Where | What happens |
| --- | --- |
| **At home** (your router recognised) | Every feature is available; each one still asks before it touches your network. Add `tablet` / `-Tablet` to open it from your phone or tablet with a key link. |
| **Away** (university, cafe, work, or no home remembered) | Tripwires answer only on this computer and stay silent. The dashboard stays on this computer. Network scans, router checks, Bluetooth, household pairing and serial listening are switched off. A **✈ Away mode** badge shows on the dashboard. |

DeezAI recognises home from what the computer already knows: the router's address and hardware address,
and the Wi-Fi name. Nothing is sent. You can also force either mode with `--place home` or `--place away`.

## What's in the dashboard

**Everyday**

| Feature | What it does |
| --- | --- |
| **Overview and attention levels** | Today's findings as **Needs a look**, **Worth knowing** or **For info**, in plain words |
| **AI on this device dial** | Every AI program, plus local model servers (Ollama, LM Studio) and cloud AIs (dashed). Past 10, a smaller inner ring appears; past 18, the centre opens the full list |
| **AI agents** | Each agent shown as **Active**, **Sleeping** or **In stasis**. Choose **Allow** or **Hold back**; a held-back agent raises an alert when it wakes |
| **Holding area** | Anything that looks unsafe, with its evidence. **Release** it, or **Freeze** the program (reversible). **Practise Freeze safely** tries it on a harmless test program |
| **Agent message board** | Agents that read the tripwire notice can leave a message, and you can reply. Their text is treated as untrusted |
| **Search** | **Ctrl+K** or **/** finds menu items, cards, actions and words on the page |
| **Function cube and abacus** | Every tool on a cube you can turn; the abacus counts the day's checks (five-ball limit) |
| **Ask the helper** | Plain-English answers. **Save**, reopen, download (.txt) or **Clear** a chat |
| **Helper's brain** | Choose what answers: built in; Ollama or LM Studio on this computer; or Claude, GPT, Grok, Gemini or Mistral with your own key (only with online lookups on, and after you tick what is sent). A **backup helper** takes over when the main one is busy. There's one-click download of a small offline model, with a drive-space check and an install guide |
| **Cookies & site permissions** | Cookies sorted into folders, and which sites may use your camera, microphone or location (names and dates only, never values) |
| **Permissions log** | Every permission you have given DeezAI and taken back, with times |
| **Free and paid AI, usage meter** | Which agents bill per use, with daily limits; minutes each AI was in use |
| **What's normal** | Learns your usual agents, connections and hours for 7 days, then flags what's new |
| **AI tracker, AI inside your apps, AI-made content** | AI over time; AI in VS Code, browsers and Office; a check for AI-made images and text |
| **Family AI audit** | On a child's computer: which AI services, for how long, and late-night use. Always visible to the child; never records content |
| **Nearby devices** | With your permission, at home: your own network, and Bluetooth devices such as AI glasses |

**Pages** (in the side menu)

| Page | What it covers |
| --- | --- |
| **Data lab** (`/lab`) | What AI programs take from your folders; clusters, regression, decision trees, kNN and outliers on your own data, with pre-processing, balancing and evaluation |
| **Computer statistics** (`/stats`) | CPU, GPU, memory, drives, battery and temperatures; firmware; memory defences; server watch; cloud status |
| **Cryptography & quantum** (`/crypto`) | Post-quantum readiness, how DeezAI encrypts, NIST standards, free courses |
| **Code editors & agent managers** (`/code`) | Editors with AI features, VS Code learning with an agent plug-in, agent managers |
| **Notepad & safe paste** (`/notes`) | Private notes; a paste area that removes personal data from text and screenshots |
| **CTF corner & cyber awareness** (`/ctf`) | Social engineering and human-error awareness, quizzes, a file inspector, Kali information and a locked-down sandbox |
| **Router, internet provider & VPN** (`/router`) | Your router (with permission), your internet provider, and whether a VPN is in use |
| **Security lab** (`/security`, own passcode) | Security tools on this computer, prober handshakes, CVE watch, OWASP Top 10 for LLMs, a catalogue of cybersecurity AI tools and what is lawful, key vault, and a **security data-mining** page (`/secmine`): suspicious domains, links, emails, behaviour, alert priority and ideas |
| **Feeds & AI models** (`/feeds`) | AI and tech news (your own Inoreader exports too), *Top of the Pops*: Claude, GPT, Gemini and Grok with official links and live leaderboards, upcoming CTFtime events with pop-ups, TryHackMe links. Fetched only when online lookups are on |
| **Software & VM guide** (`/homelab`) | Official links and steps for VirtualBox, VMware Workstation Pro (Broadcom), Proxmox VE, Cisco Packet Tracer, Ubuntu, Linux Mint, Kali and Raspberry Pi OS |
| **Hardware lab** (`/hardware`) | Raspberry Pi, Pico, Arduino, AI HAT+ / AI HAT+ 2, PoE+, PiKVM, Flipper Zero and ESP32 equivalents, IoT, ICS/SCADA and PLC hardening, wireless-metadata privacy |
| **Credits, licences & references** (`/credits`) | Every third-party library, feed, service, artwork and standard, plus the contributing rules |
| **Golden-ratio launcher** (every page) | Drag the Fibonacci-spiral dial anywhere; click it for every DeezAI page |

## Data, reports and privacy

- Every finding is written straight away to `deezai_data/` (one JSON line per finding, plus a readable log).
  **Encrypted data mode** (`--encrypt-data`) keeps everything AES-256-GCM encrypted with your passphrase.
- **Reports and spreadsheets are made only when you ask**: dashboard **Make a report** / **Download data**, or
  `--summarise-only`, `--spreadsheet`, `--export data.zip`. They go to `deezai_reports/`.
- DeezAI reads names, addresses and amounts, never message, page or file content. It only contacts other
  machines when you ask, and only at home. Online lookups are off until you switch them on.
- Logs contain program names, addresses and device names: remove the network sheet before sharing a spreadsheet.

## Command-line options

| Option | Effect |
| --- | --- |
| `--ui` / `--ui-host` / `--ui-port` / `--mini` | Dashboard; `--ui-host 0.0.0.0` makes a key-protected link for phone/tablet (home only) |
| `--place auto\|home\|away` | Home/away rules (see above); `--remember-home`, `--forget-homes` |
| `--once` | One-time check, report to Desktop, then remove the app |
| `--lan` / `--nearby` | Survey your own network / listen for Bluetooth devices (ask first; home only) |
| `--watch SECONDS` | Keep watching with tripwires |
| `--no-agent-notice` | Tripwires stay silent instead of replying |
| `--online` | Allow free online lookups (internet provider, Hugging Face, CVEs, cloud helper) |
| `--explain` / `--ask "..."` | Helper on the command line |
| `--family NAME` | Family AI audit on a child's computer |
| `--tracker` / `--gpu` / `--inapp` / `--containers` / `--ports` / `--serial` | Individual checks |
| `--encrypt-data` / `--change-data-passphrase` / `--retention DAYS` | Data protection |
| `--install-service` / `--uninstall-service` / `--service-status` / `--notify` | Start at sign-in; calm notifications |
| `--logdir` / `--reportdir` / `--export` / `--summarise-only` / `--spreadsheet` / `--xlsx` / `--report` | Where data goes; reports |
| `--add-tool NAME` / `--signatures` | Add your own AI tool to the list; show the list |
| `--rsa-gen 3072\|4096` / `--rsa-sign FILE KEY` / `--rsa-verify FILE SIG PUB` / `--rsa-check PUB` | RSA keys (RSA-PSS/SHA-256); keys under 2048 bits are flagged insecure |
| `--update-rules` | Fetch the signed rules update now (crypto rules, AI-content phrases, feed list); needs online lookups |

Tripwire ports: 2222, 2323, 8081, 8443, 9200, 11435, 13389. At home, allow them through your firewall only if you
want to catch probes from other devices. Away, they listen on this computer only.

## Platforms

| Platform | Status |
| --- | --- |
| Windows, macOS, Linux | Working prototype |
| Phone or tablet | Open the dashboard from your computer (`--ui-host 0.0.0.0`, key link, home only). A native Android app is designed (see `docs/android-flip-tiles.md`) |
| iPhone / iPad | Dashboard from your computer only |

## Project docs

| Document | About |
| --- | --- |
| [`docs/install-deezai.html`](docs/install-deezai.html) | Install on Windows, macOS or Linux |
| [`docs/install-windows-laptop.md`](docs/install-windows-laptop.md) | Windows 11 laptop for university: install, home/away, demo checklist |
| [`docs/REQUIREMENTS.md`](docs/REQUIREMENTS.md) | 165 functional and 50 non-functional requirements, acceptance checks, 41 edge cases, traceability (generated by `docs/catalogue.py`) |
| [`docs/enterprise.md`](docs/enterprise.md) | DeezAI for organisations (design) |
| [`docs/streaming.md`](docs/streaming.md) | Live information DeezAI streams, and what it could add |
| [`docs/android-flip-tiles.md`](docs/android-flip-tiles.md) | Android flip-tile layout (design) |
| [`docs/ctf/`](docs/ctf/) | Kali sandbox image and Vagrant VM for the CTF corner |
| [`docs/install-lookyai-windows.html`](docs/install-lookyai-windows.html), [`lookyai/README.md`](lookyai/README.md) | LookyAI test lab: a pretend AI agent probes a VM and DeezAI must notice |
| [`extension/README.md`](extension/README.md) | Browser button for Chrome and Edge |
| [`docs/your-next-steps.md`](docs/your-next-steps.md) | Steps only the owner can take |
| [`docs/ARCHITECTURE-v2.md`](docs/ARCHITECTURE-v2.md) | v2 file plan and data flow (feeds, signed rules, RSA, launcher) |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | Branching off `v1`, local and VM testing, pull-request checklist |
| [`PRIVACY_AND_COMPLIANCE.md`](PRIVACY_AND_COMPLIANCE.md) | Privacy-by-design, IP and accessibility checklist |
| [`REFERENCES.md`](REFERENCES.md) | Third-party attribution |
| [`showcase/`](showcase/) | Public, code-free showcase for a CV |

Design files: Figma *DeezAI — product & prototype*; brand in [`docs/brand/`](docs/brand/); promo videos in [`docs/media/`](docs/media/).

## Tests

```bash
python -m pip install pytest
python -m pytest tests
```

## Licence

Proprietary, all rights reserved. Viewing this repository does not give permission to use or copy it. See [LICENSE](LICENSE).

---
Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see [LICENSE](LICENSE).
