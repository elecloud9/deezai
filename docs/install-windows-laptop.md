<!-- Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE. -->
# DeezAI on a Windows 11 laptop, ready for university

How to install DeezAI on a Windows 11 laptop and demo it on a university or eduroam Wi-Fi
without upsetting the network.

> **Quickest way (no terminal):** download `DeezAI.exe` from the
> [Releases page](https://github.com/elecloud9/deezai/releases), or the code with **Code → Download ZIP** and unzip it.
> Then double-click **`Start DeezAI.bat`** in the DeezAI folder: it opens the dashboard, and the first time sets up
> anything missing (Python, packages). The sections below are the manual way, and add the university and away-mode advice.

**Do sections 1–3 at home.** They download Python, Git, DeezAI and its packages,
and optionally an offline AI model of 1–4 GB.

### What you need

| | |
| --- | --- |
| **Laptop** | Windows 10 or 11, 64-bit. Any processor from the last ten years. |
| **Memory (RAM)** | DeezAI uses about 100–150 MB. 4 GB in the laptop is enough; 8–16 GB if you also want an offline AI helper. |
| **Disk** | About 100 MB for DeezAI and its packages, plus a few MB of findings a day. An offline AI model adds 1–4 GB. |
| **Browser** | Edge or Chrome 111+, or Firefox 121+ (the dashboard opens in your normal browser). |
| **Internet** | Only while installing (sections 1–3). After that DeezAI works with no internet; online lookups stay off until you switch them on. |
| **Rights** | A normal account works. Running PowerShell **as Administrator** lets DeezAI see every program. |
| **Optional** | Docker Desktop for the Sandbox and Bash lab; Ollama or LM Studio for an offline AI helper. |

**No internet at all on this laptop?** On another computer with internet, run
`py -m pip download -r requirements.txt -d wheels`, copy the DeezAI folder and the `wheels` folder across on a USB
stick, then in section 4 use `python -m pip install --no-index --find-links wheels -r requirements.txt`.
Both computers need the same Python version (for example 3.13) and Windows 64-bit.

---

## 1. Install (once, at home)

Open **PowerShell**: press Start, type `PowerShell` and press Enter. Run each block in turn.

**1. Install Python and Git**
```powershell
winget install -e --id Python.Python.3.13
winget install -e --id Git.Git
```
Then **close PowerShell and open a new window**, so it can find them.

**2. Check they work**
```powershell
py --version
git --version
```
You should see Python 3.11 or newer. "Not recognised" means: open a new window, or restart the laptop.

**3. Download DeezAI.** No GitHub account is needed. Or download the ZIP from the green
**Code** button and unzip it to `deezai` in your home folder.
```powershell
cd $HOME
git clone https://github.com/elecloud9/deezai.git
cd deezai
```

**4. Install what DeezAI uses.** This makes a private Python space just for DeezAI.
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```
If PowerShell says *running scripts is disabled*, run this once, answer **Y**, then repeat step 4:
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

**5. First check**
```powershell
python deezai.py
```

**6. Open the dashboard**
```powershell
python deezai.py --ui
```
Open **http://127.0.0.1:8765/** in Edge or Chrome. Leave the PowerShell window open while
you use it. **Ctrl+C** stops it.

> Optional: open PowerShell with **Run as administrator** to let DeezAI see every program.
> It works without that, but may miss a few.

---

## 2. Tell DeezAI which network is home (once, at home)

On your home Wi-Fi, in the `deezai` folder:
```powershell
.\tools\start-deezai.ps1 -RememberHome
```
It shows your Wi-Fi name and router, and asks before saving. From then on DeezAI recognises home by your
router. **Anywhere else it switches to Away mode by itself.** Nothing is sent anywhere to work this out.

## 3. Optional extras (also at home)

**Offline helper model.** This works with no internet, and is good for a demo.
The dashboard walks you through it with a tick on each step: **Helper's brain → Offline helper in 5 steps**.
1. **Install Ollama:** **https://ollama.com/download** → *Download for Windows* → run `OllamaSetup.exe`
   (or `winget install -e --id Ollama.Ollama`). No account is needed.
2. **Ignore the busy parts of Ollama.** It opens a chat window with a model list and a sign-in: you need none
   of it. Close the window; Ollama keeps running (llama icon by the clock). For full privacy, in Ollama's
   **Settings** turn **Cloud** off and leave **Expose Ollama to the network** off.
3. **Download one small model** from the DeezAI card: `gemma3:1b` (about 800 MB) is recommended;
   `qwen2.5:0.5b` (about 400 MB) for 4 GB laptops. The card checks drive space first.
4. **Make it your helper:** press **Use gemma3:1b**.
5. **Try it:** press **Ask a test question**. The first answer can take up to a minute.

If the card says Ollama is not running: open **http://127.0.0.1:11434** in the browser. It should say
"Ollama is running". If it does, DeezAI is running somewhere else (a virtual machine, WSL or a shared link),
and Ollama must be installed there.

**Gemini or another cloud AI.** Paste its key in **Helper's brain**. Only needed if you want
to show the cloud helper. It only works with **Online lookups** switched on.

---

## 4. Start it, at home or on campus

The same command works everywhere:
```powershell
cd $HOME\deezai
.\tools\start-deezai.ps1
```
Then open **http://127.0.0.1:8765/**. The dashboard shows a badge under the greeting:

| Badge | Means |
| --- | --- |
| **⌂ At home** | Your router was recognised. Every feature is available; each one still asks before it touches your network. Add `-Tablet` to open it from your phone or tablet. |
| **✈ Away mode** | Any other network. Tripwires answer **only on your laptop** and stay **silent**. The dashboard stays on your laptop. Network scans, router checks, Bluetooth, household pairing and serial listening are **switched off**. If you press one, it explains why. |

You can force a mode with `-Place away` or `-Place home`. If the laptop already says
**✈ Away mode** on campus, you don't need to do anything else.

### If Windows Firewall pops up about Python
DeezAI's *tripwire* ports listen for anything probing your laptop: 2222, 2323, 8081, 8443,
9200, 11435 and 13389.

- **In Away mode** they listen only on your laptop, so Windows usually doesn't ask at all.
- **At home**, if Windows asks, tick **Private networks** only and **untick Public networks**, then
  press Allow. They then catch probes on your home Wi-Fi, but stay hidden on any public Wi-Fi.
  If you'd rather not, press **Cancel**. The dashboard works either way, because it only runs on your
  own laptop (127.0.0.1).

### Make sure the Wi-Fi is a *Public* network
**Settings → Network & internet → Wi-Fi → (your network) → Network profile type → Public.**
eduroam is usually Public already. Public means Windows hides the laptop from other devices.

---

## 5. Use on campus, or leave for home

| ✅ Fine to show | ⛔ Don't use on university Wi-Fi |
| --- | --- |
| Dashboard, function cube, abacus, rotary dial | **Nearby devices**: network scan and Bluetooth listening |
| AI programs and models on *this* laptop | `--lan`, router and internet-provider checks |
| Holding area / Freeze practice, message board practice | **Security lab** tools, CVE and port tools |
| Data lab with **your own** data | **CTF corner sandbox / Kali VM** |
| Cryptography, Notepad, Code editors pages | |
| CTF corner *awareness* pages (social engineering, quizzes) | `--ui-host 0.0.0.0` (phone/tablet link) |
| Ask the helper: built-in or offline model | Downloading models (do it at home) |

The right-hand column either contacts other machines or picks up other people's devices.
University acceptable-use policies usually forbid that without written permission,
even when nothing harmful is meant. **Away mode switches most of them off for you.** Avoid the
Security lab tools, the CTF sandbox and the phone/tablet link yourself.

**Online lookups:** leave them **off** unless you are showing the cloud helper.
DeezAI remembers the switch between runs, so check it before the demo. It is the
**Online lookups** switch in the **Fingerprints** card. Quickest way: press **Ctrl+K** and type `online`.

---

## 6. Demo checklist (two minutes before)

- [ ] Laptop on **Public** network profile
- [ ] Started with `.\tools\start-deezai.ps1` and the badge says **✈ Away mode**
- [ ] Dashboard open at `http://127.0.0.1:8765/`
- [ ] **Online lookups** off (unless showing Gemini)
- [ ] Helper set to the **offline model** or built-in, so it works even if the Wi-Fi drops
- [ ] Practice buttons ready: **Practise Freeze safely** (Holding area) and **Try it with a practice message** (Agent message board)
- [ ] Dark mode / light mode chosen for the projector
- [ ] Close any personal chats or tabs you don't want on screen (the dial shows AI apps in use)

---

## 7. Keep it up to date

At home, in the `deezai` folder:
```powershell
.\.venv\Scripts\Activate.ps1
git pull
python -m pip install -r requirements.txt
```
Then stop DeezAI (Ctrl+C) and start it again.

---

## 8. If something goes wrong

| What you see | Do this |
| --- | --- |
| `py` or `git` "not recognised" | Open a new PowerShell window, or restart the laptop |
| "running scripts is disabled" | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, answer **Y** |
| "address already in use" / port 8765 busy | DeezAI is already running in another window. Use that, or close it. Or start with `--ui-port 8770` and open `http://127.0.0.1:8770/` |
| Dashboard won't open | Check the PowerShell window still says *Ctrl+C to stop*. Use the exact address it prints |
| Helper says the cloud AI is busy (503) | Wait a minute, or switch to the offline backup model |
| Helper says online lookups are off | Expected on campus. Use the built-in or offline helper, or switch it on in the Fingerprints card (Ctrl+K → `online`) |
| A "Broken pipe" message in PowerShell | Harmless. The browser closed a connection early. Fixed in recent versions: `git pull` |
| Says **Away mode** at home | Your router changed (new router, or a different band). Run `.\tools\start-deezai.ps1 -RememberHome` again |
| Says **At home** somewhere else | Start with `.\tools\start-deezai.ps1 -Place away`, and check you only remembered your own router |
| "running scripts is disabled" for `start-deezai.ps1` | Same fix: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, answer **Y** |

---

## 9. Remove it from the laptop

1. If you ever ran `python deezai.py --install-service`, run
   `python deezai.py --uninstall-service` first.
2. Delete the `deezai` folder in your user folder.
3. Optional: uninstall Python, Git and Ollama from **Settings → Apps**.

Your DeezAI data is kept in the `deezai_data` and `deezai_reports` folders inside `deezai`,
so deleting the `deezai` folder removes it all.
