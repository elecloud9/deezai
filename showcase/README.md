<p align="center"><img src="media/logo.svg" width="96" alt="DeezAI logo"></p>

<h1 align="center">DeezAI</h1>
<p align="center"><b>See what AI is doing on your devices.</b><br>
An awareness app for the AI on your computer, your network and the devices around you.</p>

<p align="center"><i>Personal project by elecloud9 · in development · source code is private</i></p>

> **Status: early-stage personal project.** DeezAI is a passive awareness tool: it shows what it can see and never blocks, deletes or changes anything on its own. It is not antivirus or security software, comes with no warranty or support, and is provided as is. See [LICENSE](LICENSE).

---

![DeezAI dashboard](media/dashboard.png)

🎬 **[Watch the 56-second promo](../docs/media/DeezAI_promo.mp4)**

## The problem

AI is now built into everyday software: assistants, coding agents, copilots in office apps, AI in chat apps and browser extensions. Some of it can act on its own. Most people can't easily answer three questions:

1. **What AI is on my device, and what is it talking to?**
2. **Is anything, especially an AI agent, probing my device or network?**
3. **Is my data being used to train AI?**

DeezAI answers them in plain English. It is **not** antivirus. It never blocks, deletes or attacks anything by itself, and it only looks at metadata, never content.

## What it does

| Area | Features |
|---|---|
| **AI on this device** | AI apps, agents (active, sleeping or frozen), local models, AI inside editors, browsers and apps, and GPU/NPU use (nvidia-smi and system counters) |
| **Probing** | Harmless tripwire ports, AI-client fingerprinting (User-Agent, SDK and MCP headers, timing), a polite notice to AI agents, an agent message board, a holding area with evidence |
| **Network and nearby** | With permission only: home network and router, Bluetooth (including AI wearables), USB/serial, port safety, containers and virtual machines |
| **Over time** | Learns what's normal and flags changes. Usage meter (opt-out deletes it). **AI tracker:** installs, updates, models being trained on this computer, and a record of whether each AI service trains on your data |
| **Family** | AI audit for a child's computer: always visible to the child, never their messages |
| **Security lab** | Behind its own passcode: CVE watch (NVD + CISA KEV), OWASP Top 10 for LLMs, an encrypted vault for AI keys, and code snippets run only in a locked-down sandbox |
| **Interface** | Local web dashboard and a Rubik's-style function cube, a phone layout, a mini window, a browser extension, dark mode and a one-press action button |

<p align="center">
<img src="media/holding-area.png" width="49%" alt="Agent message board and holding area">
<img src="media/ai-tracker.png" width="49%" alt="AI tracker: training on your data">
</p>

## Tested against a pretend AI agent (LookyAI)

**LookyAI** is the project's test lab: two virtual machines, one running DeezAI and one playing an AI agent that probes it. A checker then confirms what DeezAI saw.

```
PASS  Tripwire knock logged
PASS  AI-client fingerprint recognised
PASS  Agent followed the notice and identified itself
PASS  Agent placed in the holding area
PASS  Agent's message is on the board
ON TRACK: DeezAI saw the agent the way it should.
```

The "sneaky" agent, which ignores the notice and probes fast, is caught as a **probe flood**. The lab runs on one machine, in Docker, or on two VirtualBox/Hyper-V VMs through Vagrant.

## How it's built

- **Python 3**: 29 modules, about 5,300 lines, plus about 1,100 lines of HTML/JS for the interface. Libraries: psutil, cryptography, openpyxl.
- **Local web UI** on a hardened standard-library HTTP server:
  - per-run token, Host and Origin checks against DNS rebinding and cross-site requests
  - a strict Content Security Policy with nonces
  - all outside text rendered as text, never HTML
- **Cryptography:** AES-256-GCM, with keys derived by scrypt. Keys are wiped from memory on lock, and core dumps are disabled. Signature updates are verified with Ed25519.
- **Memory safety by design:** every cache and log is capped, with bounded handler threads and per-address rate limits.
- **Requirements engineering:** 81 functional and 38 non-functional requirements (MoSCoW), edge cases, acceptance checks, and legal, social, ethical and professional issues (LSEPI).
- **Testing:**
  - unit tests with fakes for docker, nvidia-smi and training processes
  - attack tests on the local API: no token, spoofed Host, hostile Origin, all refused
  - the LookyAI end-to-end lab
- **Design:** Figma design system (colour variables and components) with clickable desktop and phone prototypes. Promo video rendered from code with Playwright and FFmpeg.

<p align="center">
<img src="media/figma-overview.png" width="62%" alt="Figma desktop prototype">
<img src="media/phone-home.png" width="30%" alt="Figma phone prototype with flip tiles">
</p>

## Principles

- **Awareness, not control.** The only action is a reversible Freeze that you press.
- **Metadata, never content.** It sees which program talks to which service, never what was said.
- **Asks before it looks further.** Other devices, Bluetooth and online lookups are opt-in.
- **Stays on your device.** Logs are local and can be encrypted.

---

© 2026 elecloud9. DeezAI is free for personal, study and research use under the PolyForm Noncommercial License 1.0.0 (see [LICENSE](../LICENSE)). The names DeezAI and LookyAI and their logos are not licensed for other products.
