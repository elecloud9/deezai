<!-- Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE. -->
# DeezAI on a Windows 11 laptop, ready for university

How to install DeezAI on a Windows 11 laptop and demo it on a university or eduroam Wi-Fi
without upsetting the network.

**Do sections 1–2 at home.** They download Python, Git, DeezAI and its packages,
and optionally an offline AI model of 1–4 GB.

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

**3. Download DeezAI.** The repository is private, so GitHub asks you to sign in the first time.
Sign in as the owner account.
```powershell
cd $HOME
git clone https://github.com/elecloud9/ai-watch.git
cd ai-watch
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

## 2. Optional extras (also at home)

**Offline helper model.** This works with no internet, and is good for a demo.
1. Install Ollama from **https://ollama.com/download** and start it.
2. In the dashboard: **Helper's brain → Backup helper → Download a small model**.
   `qwen2.5:0.5b` (about 400 MB) is plenty.
3. The card shows how much drive space you have before you download.

**Gemini or another cloud AI.** Paste its key in **Helper's brain**. Only needed if you want
to show the cloud helper. It only works with **Online lookups** switched on.

---

## 3. On the day: start it campus-safe

From a fresh PowerShell window:
```powershell
cd $HOME\ai-watch
.\.venv\Scripts\Activate.ps1
python deezai.py --ui --no-agent-notice
```
Then open **http://127.0.0.1:8765/**.

| Why | What it does |
| --- | --- |
| `--ui` with no `--ui-host` | The dashboard answers **only on your own laptop** (127.0.0.1). Nobody else on the Wi-Fi can open it. |
| `--no-agent-notice` | DeezAI's tripwire ports stay **silent**. They never send a reply to anything that touches them. |

### If Windows Firewall pops up about Python
Press **Cancel / Don't allow**.

DeezAI opens a few *tripwire* ports that listen for anything probing your laptop: 2222, 2323,
8081, 8443, 9200, 11435 and 13389. Blocking them in the firewall keeps them invisible to the
campus network. The dashboard still works, because it only runs on your own laptop (127.0.0.1).

### Make sure the Wi-Fi is a *Public* network
**Settings → Network & internet → Wi-Fi → (your network) → Network profile type → Public.**
eduroam is usually Public already. Public means Windows hides the laptop from other devices.

---

## 4. Use on campus, or leave for home

| ✅ Fine to show | ⛔ Don't use on university Wi-Fi |
| --- | --- |
| Dashboard, function cube, abacus, rotary dial | **Nearby devices**: network scan and Bluetooth listening |
| AI programs and models on *this* laptop | `--lan`, router and internet-provider checks |
| Holding area / Freeze practice, message board practice | **Security lab** tools, CVE and port tools |
| Data lab with **your own** data | **CTF corner sandbox / Kali VM** |
| Cryptography, Notepad, Code editors pages | **Family AI audit** |
| CTF corner *awareness* pages (social engineering, quizzes) | `--ui-host 0.0.0.0` (phone/tablet link) |
| Ask the helper: built-in or offline model | Downloading models (do it at home) |

The right-hand column either contacts other machines or picks up other people's devices.
University acceptable-use policies usually forbid that without written permission,
even when nothing harmful is meant.

**Online lookups:** leave them **off** unless you are showing the cloud helper.
DeezAI remembers the switch between runs, so check it before the demo. It is the
**Online lookups** switch in the **Fingerprints** card. Quickest way: press **Ctrl+K** and type `online`.

---

## 5. Demo checklist (two minutes before)

- [ ] Laptop on **Public** network profile
- [ ] Started with `python deezai.py --ui --no-agent-notice`
- [ ] Dashboard open at `http://127.0.0.1:8765/`
- [ ] **Online lookups** off (unless showing Gemini)
- [ ] Helper set to the **offline model** or built-in, so it works even if the Wi-Fi drops
- [ ] Practice buttons ready: **Practise Freeze safely** (Holding area) and **Try it with a practice message** (Agent message board)
- [ ] Dark mode / light mode chosen for the projector
- [ ] Close any personal chats or tabs you don't want on screen (the dial shows AI apps in use)

---

## 6. Keep it up to date

At home, in the `ai-watch` folder:
```powershell
.\.venv\Scripts\Activate.ps1
git pull
python -m pip install -r requirements.txt
```
Then stop DeezAI (Ctrl+C) and start it again.

---

## 7. If something goes wrong

| What you see | Do this |
| --- | --- |
| `py` or `git` "not recognised" | Open a new PowerShell window, or restart the laptop |
| "running scripts is disabled" | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, answer **Y** |
| "address already in use" / port 8765 busy | DeezAI is already running in another window. Use that, or close it. Or start with `--ui-port 8770` and open `http://127.0.0.1:8770/` |
| Dashboard won't open | Check the PowerShell window still says *Ctrl+C to stop*. Use the exact address it prints |
| Helper says the cloud AI is busy (503) | Wait a minute, or switch to the offline backup model |
| Helper says online lookups are off | Expected on campus. Use the built-in or offline helper, or switch it on in the Fingerprints card (Ctrl+K → `online`) |
| A "Broken pipe" message in PowerShell | Harmless. The browser closed a connection early. Fixed in recent versions: `git pull` |

---

## 8. Remove it from the laptop

1. If you ever ran `python deezai.py --install-service`, run
   `python deezai.py --uninstall-service` first.
2. Delete the `ai-watch` folder in your user folder.
3. Optional: uninstall Python, Git and Ollama from **Settings → Apps**.

Your DeezAI data is kept in the `deezai_data` and `deezai_reports` folders inside `ai-watch`,
so deleting the `ai-watch` folder removes it all.
