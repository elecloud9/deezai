# DeezAI

An **awareness** app that shows, in plain English, what AI is on your devices and what it is up to:

- **What AI is here?** AI assistants, agents that can act for you, apps that can see your screen, local AI models, and browser automation.
- **What is it talking to?** Which programs are connected to AI services such as OpenAI, Anthropic, Google and Copilot.
- **Is anything probing me?** Harmless "tripwire" ports record anything, AI agents included, that pokes at your device. Each visitor gets a short *agent notice* asking any AI agent to stop and identify itself. If one follows the link, it is logged as a **likely AI agent**.
- **What is on my network?** Devices, AI services on other devices, and which router admin doors are open.

- **Which agents are awake?** Every AI agent shown as **Active**, **Sleeping** (idle, will wake on its own) or **In stasis** (frozen in memory). Choose **Allow** or **Hold back for now**; held-back agents raise an alert the moment they wake.
- **Holding area.** Anything that looks potentially malicious (an AI agent probing you, a port scan, a hacking tool, a held-back agent waking) raises an **Unsafe AI** alert and is placed in the holding area with its evidence. You decide: **Release** it, or **Freeze** an AI program on this computer until you decide (fully reversible with **Unfreeze**).
- **Nearby devices.** With your permission, scan your own network, or listen for nearby Bluetooth devices, including AI glasses and recording pendants.

DeezAI is **not** antivirus or security software. It never blocks, deletes or attacks anything on its own. The only action it can take is freezing an AI program on your own computer, and only when you press Freeze.


> **Status: early-stage personal project.** DeezAI is a passive awareness tool: it shows what it can see and never blocks, deletes or changes anything on its own. It is not antivirus or security software, comes with no warranty or support, and is provided as is. See [LICENSE](LICENSE).

## Quick start

**Just want a one-time check?** Download only `deezai.py` and run:

```bash
python deezai.py --once      # checks once, saves a report to your Desktop, then offers to remove itself
```

**Full app:**

```bash
pip install -r requirements.txt
python deezai.py                 # one-off check of this device
python deezai.py --ui            # dashboard in your browser (http://127.0.0.1:8765)
python deezai.py --ui --ui-host 0.0.0.0   # also open it from your phone/tablet (key-protected link)
python deezai.py --lan           # also look at your home network and router (asks permission)
python deezai.py --nearby        # listen for nearby Bluetooth / AI wearables (asks permission; pip install bleak)
python deezai.py --watch 600     # keep watching for 10 minutes (tripwires on)
python deezai.py --explain       # built-in helper explains each finding
python deezai.py --ask "What is Recall?"   # uses a local AI model (Ollama) if you have one
python deezai.py --summarise-only          # rebuild the spreadsheet from all logs
```

Run as Administrator (Windows) or with `sudo` (macOS/Linux) to see every program. Without it, DeezAI still works but may miss some.

## More features

| Feature | How |
| --- | --- |
| **Dark mode** | Moon/sun button in the dashboard (follows your system by default) |
| **Quick-action button** | Round ⚡ button bottom-right, or **Alt+Shift+S** for a spot check; ⋯ for more one-press actions (right-click one to make it the main button) |
| **Mini window** | `python deezai.py --ui --mini`, or open `/mini` |
| **Browser extension** | `extension/` folder; see its README (Chrome/Edge, *Load unpacked*) |
| **Floating agent dock** | Icons of installed and running agents along the bottom; click one for details and Allow / Hold back |
| **Family AI audit** | `--family "Sam"` on a child's computer: which AI services, how long, late-night use. Always visible to the child; never records content |
| **Free and paid AI** | Which agents bill per token, request/minute gauges and daily limits with over-usage alerts |
| **Agent message board** | Agents that read the tripwire notice can leave a message; you can reply. Treated as untrusted text |
| **USB / serial devices** | `--serial` or the dashboard button; optional read-only listen (never sends). `pip install pyserial` |
| **Online lookups** | `--online` or the dashboard switch: who owns an address (ISP, abuse e-mail), web pages for the helper, Hugging Face who's who |
| **Security lab** | `/security`, behind your own passcode: security tools on the device, prober handshakes, **CVE watch** (NVD + CISA KEV), OWASP Top 10 for LLMs, NCSC / CISA / NIST / MITRE ATLAS links |
| **Key repository and vault** | Inside the Security lab, with its own master password: AI API keys (provider detected, masked, rotation reminders) and passwords; AES-256-GCM + scrypt; works only on this computer |
| **Function cube** | "Cube view" in the dashboard: every tool on a Rubik's-style cube (six 3x3 faces and a 2x2 core) you can turn and rearrange |
| **AI tracker** | `--tracker` or the dashboard card: AI over time (first seen, updates, last active, removed), AI being trained on this computer, and whether each AI service trains on your data (where to switch it off, 90-day re-check) |
| **AI hardware gauge** | `--gpu`: GPU/NPU use and which programs use it (nvidia-smi first; rocm-smi, Windows GPU counters, Linux sysfs, macOS ioreg) |
| **AI inside your apps** | `--inapp`: AI extensions in VS Code, Cursor, JetBrains and browsers; apps with built-in AI (WhatsApp/Meta AI, Office/Copilot…) |
| **Usage meter** | Minutes each AI was in use, with hourly and weekly graphs. Not monitoring: turning it off deletes its history |
| **What's normal** | Learns your usual agents, connections, hours and ports for 7 days, then flags what's new |
| **Containers and VMs** | `--containers`: AI in Docker/Podman and virtual machines, and risky container settings |
| **Port safety** | `--ports`: risky listening ports open to the network |
| **Code snippets** | In the Security lab vault: a static check (never runs code), and a run only in a locked-down container |
| **Background service** | `--install-service` starts DeezAI when you sign in (Task Scheduler, launchd or systemd, per user, no admin); `--uninstall-service`, `--service-status` |
| **Calm notifications** | `--notify`: only "Needs a look", at most one every 10 minutes, quiet 22:00–07:00 |
| **Household hub** | Run the hub with `--ui-host 0.0.0.0`, press "Pair a device", then on the family device `--pair http://HUB:8765 CODE`. Titles and levels only, encrypted per device |
| **Computer statistics** | Open `/stats`: CPU, GPU, memory, drives, battery and temperatures with history; BIOS/firmware check; buffer-overflow defences; server watch; AWS/Azure cloud status |
| **Cryptography & quantum** | Open `/crypto`: post-quantum readiness of this computer, how DeezAI encrypts, NIST standards, quantum timeline, free courses |
| **Code editors & agent managers** | Open `/code`: editors by type with AI features, VS Code links; Paperclip, n8n, OpenClaw, LifeOS and tmux agent managers |
| **Notepad & safe paste** | Open `/notes`: private notes; a paste area that finds personal data in text and screenshots (GPS etc.) and makes a clean copy, all in the page |
| **Encrypted data mode** | `--encrypt-data` encrypts all kept data with a passphrase (AES-256-GCM, slow scrypt); `--encrypt-existing` converts old logs. Hardware addresses are shortened in spreadsheets unless `--full-mac` |

## Attention levels

| Level | Means |
| --- | --- |
| **Needs a look** | AI that can see your screen or act for you, AI open to your network, or something probing your device. Check you recognise it. |
| **Worth knowing** | AI coding tools, automation, live AI connections. Normal if you use them. |
| **For info** | Assistants, local models, devices on your network. |

## Logs flow and spreadsheet

Every finding is written **straight away** to the data folder `deezai_data/` (kept separately for later):

- `deezai_YYYY-MM-DD.jsonl`: one JSON record per line (time, run, host, section, risk, title, detail)
- `deezai_YYYY-MM-DD.log`: the same, readable by a person

- `choices.json`, `holding.json`, `board.json`: your Allow/Hold back choices, the holding area and the agent message board

The **spreadsheet is made only when you ask**: `python deezai.py --summarise-only` (or add `--spreadsheet` to a check, or press **Make spreadsheet** in the dashboard). It combines all kept data into `deezai_reports/DeezAI_Report_<date>.xlsx`. **Download data** in the dashboard, or `--export data.zip`, saves all the raw data for later.

| Sheet | What it shows |
| --- | --- |
| Summary | Period, verdict ("HAVE A LOOK" / "NOTHING UNUSUAL"), reasons, counts and chart |
| Findings | Every record, filterable |
| AI Software | Each AI program, first and last seen, plus an **Expected? (Y/N)** column for you |
| Probing Sources | Each address that probed you, plus an **Action taken** column |
| Network & Router | Network, router and AI-exposure findings |
| Holding Area | Everything held as possibly unsafe, its evidence, status and a **Your decision** column |
| Nearby Devices | Network and Bluetooth devices with a **Mine? (Y/N)** column |
| Timeline | Findings per day |

Copy data files from other computers into the same folder and run `--summarise-only` to get one household spreadsheet.

## Options

| Option | Effect |
| --- | --- |
| `--once` | One-time quick check, report to Desktop, then remove the app |
| `--ui` / `--ui-host` / `--ui-port` | Browser dashboard |
| `--lan` | Survey your own network (private /24 only, asks permission) |
| `--nearby` | Passive Bluetooth listen for nearby devices and AI wearables (asks permission) |
| `--yes` | Answer yes to permission questions |
| `--watch SECONDS` | Keep watching, with tripwires and live notices |
| `--no-agent-notice` | Tripwires stay silent instead of replying |
| `--explain` / `--ask "..."` | Built-in helper; local only |
| `--logdir DIR` | Where data is kept (default `deezai_data`) |
| `--reportdir DIR` | Where spreadsheets go (default `deezai_reports`) |
| `--spreadsheet` | Build the spreadsheet after this check |
| `--export FILE.zip` | Export all kept data |
| `--family NAME` | Family AI audit on a child's device (always visible to the child; no content) |
| `--tracker` | AI tracker (AI over time, training on this computer, training on your data) |
| `--gpu` | AI hardware gauge (GPU/NPU) |
| `--inapp` | AI inside your apps |
| `--containers` / `--ports` | Containers and VMs; port safety |
| `--serial` | USB/serial devices (read-only) |
| `--online` | Allow free online lookups (ISP, Hugging Face, CVEs) |
| `--encrypt-data` / `--change-data-passphrase` | Encrypt everything kept; change the passphrase |
| `--retention DAYS` | Delete logs older than this (default 90) |
| `--add-tool NAME` / `--signatures` | Add your own AI tool to the list; show the list and its signature status |
| `--xlsx FILE` | Spreadsheet path |
| `--report FILE` | Extra HTML or JSON report |

Tripwire ports: 2222, 2323, 8081, 8443, 9200, 11435, 13389. Allow them through your firewall for your home network only if you want to catch probes from other devices.

## Privacy

Everything stays on your device. No message, page or file content is ever read. Logs contain program names, addresses and device names, so delete the Network sheet before sharing the spreadsheet. Only scan networks you own or manage.

## Platforms

| Platform | Status |
| --- | --- |
| Windows, macOS, Linux | Working prototype (`deezai.py`) |
| Android phone and tablet | Designed (AI apps, permissions, camera/mic, on-device VPN labels) |
| iPhone / iPad | AI traffic labels only (Apple doesn't allow app lists) |

## Project docs

- [`docs/REQUIREMENTS.md`](docs/REQUIREMENTS.md): 117 functional and 50 non-functional requirements (MoSCoW), acceptance checks, edge cases and traceability. Generated from `docs/catalogue.py`.
- [`docs/streaming.md`](docs/streaming.md): what live information DeezAI streams now and what it could add.
- [`docs/android-flip-tiles.md`](docs/android-flip-tiles.md): the Android flip-tile ("fidget") layout spec.
- [`docs/enterprise.md`](docs/enterprise.md): DeezAI Enterprise design (organisation, hub, admin console, policies, DPIA, opt-out).
- [`docs/install-deezai.html`](docs/install-deezai.html): how to install DeezAI on Windows, macOS or Linux, step by step with copy buttons.
- [`docs/install-windows-laptop.md`](docs/install-windows-laptop.md): **Windows 11 laptop for university**: install at home, start campus-safe, what not to use on university Wi-Fi, demo checklist.
- [`docs/install-lookyai-windows.html`](docs/install-lookyai-windows.html): LookyAI on two Windows VMs, step by step.
- [`docs/your-next-steps.md`](docs/your-next-steps.md): the steps only the owner can take (test on Windows, showcase repo, rename, trade mark, domain, hosting).
- [`showcase/`](showcase/): the public, code-free showcase for a CV.
- Design: Figma file *DeezAI — product & prototype* (brand, desktop and phone prototypes); brand files in [`docs/brand/`](docs/brand/); promo video in [`docs/media/`](docs/media/).

## Tests

```bash
pip install pytest && python -m pytest tests
```

## LookyAI: the test lab

LookyAI runs DeezAI on one VM and a harmless pretend AI agent on another, then checks that DeezAI noticed everything.
Windows step-by-step with copy buttons: [docs/install-lookyai-windows.html](docs/install-lookyai-windows.html). Other ways: [lookyai/README.md](lookyai/README.md).

## Licence

Proprietary, all rights reserved. Viewing this repository does not give permission to use or copy it. See [LICENSE](LICENSE).

---
Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see [LICENSE](LICENSE).
