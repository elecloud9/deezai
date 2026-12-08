<!-- Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE. -->
# Hosting DeezAI (and Node-RED) for other people

How to let several people use DeezAI, each with their own account: from your own computer at home, from a
Raspberry Pi or virtual machine on your network, or from a server people reach from anywhere.

> **First, what DeezAI watches.** DeezAI checks the computer it runs on. On a shared server, everyone sees the
> **server's** AI programs and network, not their own laptops. That is right for a lab machine, a demo or a
> classroom. For each person's *own* devices, install DeezAI on each device instead (and, at home, pair them with the
> household hub).

---

## 1. Accounts and roles

| Role | Can do | Security lab |
| --- | --- | --- |
| **owner** | Everything, and add, change and remove accounts | Yes |
| **user** | Everything except accounts | Only if an owner allows it |
| **viewer** | Look at every page; cannot change anything | Never |

- The first account is always an owner. There is always at least one owner.
- Only salted scrypt hashes are kept (`deezai_data/signin.json`). Changing someone's role, lab access or PIN signs them out.
- Five wrong tries pause **that username and that address** for five minutes, so one person guessing cannot lock everyone else out.
- The Security lab keeps its own passcode on top; only owners set it.

Manage accounts in the dashboard (**Dashboard ▾ > Host & accounts**, owners only) or on the DeezAI computer:

```bash
python deezai.py --add-account alice --role owner     # asks for the PIN twice
python deezai.py --add-account bob --role user --lab   # --lab: may open the Security lab
python deezai.py --add-account carol --role viewer
python deezai.py --list-accounts
python deezai.py --remove-account carol
```

---

## 2. Choose how to share it

| Way | For | Address people use | Script |
| --- | --- | --- | --- |
| **A. This Windows PC, at home** | Family or housemates on your Wi-Fi | `http://<pc-address>:8765/?k=<key>` | `tools\host\host-windows.ps1` |
| **B. A Raspberry Pi or VM on your network** | A home lab, a classroom, an office | `https://<name>.local/` | `tools/host/host-linux.sh --lan` |
| **C. A server reached from anywhere** | Colleagues, lecturers, testers off-site | `https://deezai.example.org/` | `tools/host/host-linux.sh --domain …` |
| **C+. The same server, but private** | The safest way to give remote people access | the server's VPN address | B or C, plus Tailscale or WireGuard |

---

## 3. What it needs

### People using it (any of A, B or C)

| | Needed |
| --- | --- |
| **Browser** | A current Chrome, Edge, Firefox or Safari (2024 or newer: Chrome/Edge 111+, Firefox 121+, Safari 17+). Phones and tablets work. |
| **Account** | A username and PIN from an owner. |
| **Network** | A: the same home network. B: the same network (or VPN). C: the internet. |

### The computer that hosts it (measured December 2026 on a Linux VM, DeezAI and Node-RED idle)

| | DeezAI only | DeezAI + Node-RED + Caddy | Recommended |
| --- | --- | --- | --- |
| **Memory (RAM)** | about 100 MB | about 300 MB (DeezAI 100, Node-RED 125, Caddy 30–65) | 1 GB minimum, **2 GB** comfortable; Raspberry Pi 4 or 5 with 2 GB+ |
| **CPU** | under 1% of one core when idle | under 2% when idle | any 64-bit CPU from the last ten years; 1–2 cores; Raspberry Pi 3 or newer |
| **Disk** | about 90 MB program + data that grows with use (a few MB a day) | about 450 MB | 2 GB free |
| **Operating system** | Windows 10/11, macOS, Linux with Python 3.11+ | Debian 12/13, Ubuntu 22.04/24.04, Raspberry Pi OS 64-bit | |
| **Node.js** | not needed | 22.9 or newer (the script installs 24 LTS if missing) | |

Optional extras: the **Bash lab** in the Sandbox needs Docker or Podman (about 150 MB image); a **local AI helper
model** (Ollama or LM Studio) needs 4–16 GB RAM depending on the model.

### Internet, and working offline

| Step | Internet? |
| --- | --- |
| Installing (Python packages, Caddy, Node.js, Node-RED) | **Yes, once.** |
| A public certificate (way C) | Yes: Let's Encrypt must reach the server on port 80/443. |
| Using DeezAI | **No.** Every check runs on the computer itself. Online lookups (CVE news, internet provider, cloud helper) stay **off** until someone switches them on. |
| Using Node-RED and its dashboard | No (unless your flows call internet services). |
| Way B on a network with no internet | Works: Caddy uses its own certificate (`tls internal`). |

**Fully offline install** (a lab with no internet): on a computer with internet, in the DeezAI folder run
`python -m pip download -r requirements.txt bcrypt -d wheels`, copy the DeezAI folder (with `wheels/`) across, then
on the offline machine `python -m pip install --no-index --find-links wheels -r requirements.txt`. The same Python
version and operating system must be used on both. Node-RED offline: copy `/opt/node-red` and the Node.js folder
from a machine where the script has already run.

---

## 4. Way A: share from your Windows PC at home

1. Once, at home: `.\tools\start-deezai.ps1 -RememberHome`
2. In an **Administrator** PowerShell, in the DeezAI folder:
   ```powershell
   .\tools\host\host-windows.ps1 -Owner yourname        # asks for your PIN; adds one firewall rule; starts sharing
   .\tools\host\host-windows.ps1 -AddAccount sam -Role user
   ```
3. Give people the link it prints (it keeps working: the key is fixed and stored in `deezai_data\ui_key.txt`).
4. Optional: `-StartAtLogon` shares automatically when you sign in. `-Stop` removes the firewall rule and the automatic start.

What it changes: one Windows Firewall rule for port 8765, **Private** networks only, from your own subnet only.
DeezAI still refuses to share when it is not on your remembered home network (cafés, campus). Traffic on your home
network is plain HTTP with the key and the account sign-in; for HTTPS use way B or C.

> Not yet tested on Windows by an automated run (the Linux script has been run end to end; see section 8). Please try
> it once and report anything odd as an issue.

---

## 5. Way B: a Raspberry Pi or VM on your network

Use Debian 12/13, Ubuntu 22.04/24.04 or Raspberry Pi OS (64-bit). A Proxmox VM works well (see the Hardware lab,
*Proxmox lab*): 2 vCPU, 2 GB RAM, 16 GB disk, bridged to your network.

```bash
sudo apt install -y git
git clone https://github.com/elecloud9/deezai.git && cd deezai
sudo ./tools/host/host-linux.sh --lan --dry-run      # see every step first; nothing changes
sudo ./tools/host/host-linux.sh --lan                # asks for the DeezAI owner name and PIN
```

Add `--pi` on a Raspberry Pi for the GPIO nodes, `--no-nodered` for DeezAI alone, `--no-firewall` if your network
firewall already allows only SSH, 80 and 443.

You then have:

| What | Where | Login |
| --- | --- | --- |
| DeezAI | `https://<name>.local/` (and `https://<ip-address>/`) | DeezAI accounts |
| Node-RED editor | `https://<name>.local/nodered/` | `admin` (password in `/root/deezai-host-secrets.txt`) |
| Node-RED dashboard | `https://<name>.local/nodered/dashboard` | `viewer` (same file) |

**The certificate warning.** On a home network there is no public certificate, so Caddy makes its own. Browsers warn
the first time. To trust it on each device, copy Caddy's root certificate from the server
(`/var/lib/caddy/.local/share/caddy/pki/authorities/local/root.crt`) and import it as a trusted root (Windows:
double-click > Install > Local Machine > Trusted Root Certification Authorities; macOS: Keychain > System > Always
Trust; Android/iOS: Settings > Security > Install certificate). Or just accept the warning once per device.
Phones that share links into the Reading list need the certificate trusted: see [reading-list.md](reading-list.md).

---

## 6. Way C: a server people reach from anywhere

1. A Linux VM or cloud server (Debian or Ubuntu), with a public IP address.
2. A DNS name that points at it, e.g. `deezai.example.org` (an A record at your domain provider).
3. Ports 80 and 443 open to the internet (and SSH from your own address only, if your provider has a firewall).

```bash
git clone https://github.com/elecloud9/deezai.git && cd deezai
sudo ./tools/host/host-linux.sh --domain deezai.example.org --email you@example.org
```

Caddy fetches a real certificate from Let's Encrypt and renews it automatically. Everything else is as in way B.

**Before you invite people:**

- Make the owner PIN a long password, and give everyone else `user` or `viewer` accounts.
- Leave the Security lab to owners unless someone needs it.
- Do not put personal, assessment or student data on a public server.
- **Safer option (C+): keep it private.** Install Tailscale on the server (`curl -fsSL https://tailscale.com/install.sh | sh && sudo tailscale up`)
  and invite people to your tailnet, then run the script with `--lan`. Nothing is open to the internet at all.
  WireGuard on your router or OPNsense (Hardware lab, *Firewall lab*) does the same.

---

## 7. What the Linux script sets up (and why it is safe)

| Part | How |
| --- | --- |
| DeezAI | Code in `/opt/deezai` (owned by root, so the service cannot change it); data in `/var/lib/deezai`; runs as the unprivileged user `deezai`; listens on `127.0.0.1:8765` only |
| Hosted mode | `--public-url`: DeezAI treats every visitor as remote (no "this computer" shortcuts, so nobody can create the first account through the web), accepts only its own names, marks its cookie Secure, and reads the visitor's address from Caddy for the lockout |
| Node-RED 5 + Dashboard 2.0 | In `/opt/node-red`, runs as the user `nodered`; flows in `/home/nodered/.node-red`; settings in `/etc/deezai-host/nodered/settings.js`, owned by root so flows cannot change their own security; editor login, dashboard login, encrypted credentials, no npm modules in Function nodes; listens on `127.0.0.1:1880` only |
| Node.js | Uses Node.js 22.9+ if present; otherwise downloads Node.js 24 from nodejs.org and **checks its SHA-256** before installing |
| Caddy | HTTPS for both (Let's Encrypt or its own certificate), HTTP redirected to HTTPS, HSTS; DeezAI at `/`, Node-RED at `/nodered/` |
| systemd | Both services restart themselves and are sandboxed (no new privileges, read-only system, private /tmp) |
| Firewall (ufw) | Allows SSH **first** (on the port sshd really uses), then 80 and 443 (way B: from private networks and Tailscale only), then switches on |
| Secrets | Node-RED passwords and its credential key in `/root/deezai-host-secrets.txt` (root only). Copy them somewhere safe |

Everyday commands:

```bash
sudo ./tools/host/host-linux.sh --status             # services, address, accounts
git pull && sudo ./tools/host/host-linux.sh --update # new DeezAI version
sudo systemctl restart deezai nodered caddy
sudo journalctl -u deezai -f                         # DeezAI's log
sudo ./tools/host/host-linux.sh --uninstall          # remove services and the site (keeps data; --purge removes it)
```

**Backups.** Copy `/var/lib/deezai` (accounts and findings), `/home/nodered/.node-red` (flows) and
`/root/deezai-host-secrets.txt` (needed to read Node-RED's saved credentials). A Proxmox VM backup covers all three.

---

## 8. How this was tested (7 December 2026)

On Ubuntu 24.04 with `--lan --no-firewall` (a container without systemd, so each service was started with its exact
service command, as its own user):

- the install ran end to end: packages, DeezAI, owner account, Node-RED 5.0.10 with Dashboard 1.38.0, settings, Caddy 2.6 (config validated);
- through Caddy over HTTPS: DeezAI sends visitors to sign-in; the owner signs in; the cookie is Secure; the Hardware lab loads; DeezAI reports *hosted* and *remote*;
- the wrong host name is refused; nobody can create the first account through the web; owner, user and viewer rights hold; five wrong tries pause that user and that address only;
- the Node-RED editor needs its admin login; the example flow deploys; the dashboard needs the viewer login and shows live values;
- `--dry-run` prints every step and changes nothing.

Not yet run: the firewall step on a real VM (it was tested in a dry run and once in a container), Let's Encrypt (needs
a public name), and the Windows script.
