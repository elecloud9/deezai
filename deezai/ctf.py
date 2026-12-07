# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""CTF corner (Security lab): challenge notebook, offline file inspector, Kali Linux guide.

Read-only by design: a challenge file is read as bytes and described; it is never run here.
Running anything happens only through sandbox.run_in_sandbox (no network, read-only, no root).
"""
import hashlib
import math
import os
import re
import secrets
import time

from . import core

CATS = ["Web", "Crypto", "Pwn", "Reverse", "Forensics", "Stego", "OSINT", "Misc", "Network"]
STATUSES = ["To do", "Working", "Solved", "Stuck"]
MAX_CHAL = 300

SIGS = [  # (magic bytes, what it is)
    (b"\x7fELF", "Linux program (ELF)"), (b"MZ", "Windows program (PE/EXE)"), (b"PK\x03\x04", "ZIP archive (also .docx/.jar/.apk)"),
    (b"\x89PNG\r\n\x1a\n", "PNG image"), (b"\xff\xd8\xff", "JPEG image"), (b"GIF8", "GIF image"), (b"%PDF", "PDF document"),
    (b"\x1f\x8b", "gzip archive"), (b"BZh", "bzip2 archive"), (b"\xfd7zXZ\x00", "xz archive"), (b"7z\xbc\xaf\x27\x1c", "7-Zip archive"),
    (b"Rar!\x1a\x07", "RAR archive"), (b"\xd4\xc3\xb2\xa1", "packet capture (pcap)"), (b"\xa1\xb2\xc3\xd4", "packet capture (pcap)"),
    (b"\x0a\x0d\x0d\x0a", "packet capture (pcapng)"), (b"RIFF", "RIFF (WAV/AVI/WebP)"), (b"ID3", "MP3 audio"), (b"OggS", "Ogg audio"),
    (b"fLaC", "FLAC audio"), (b"SQLite format 3\x00", "SQLite database"), (b"\xca\xfe\xba\xbe", "Java class / Mach-O fat"),
    (b"\xcf\xfa\xed\xfe", "macOS program (Mach-O)"), (b"-----BEGIN", "PEM key or certificate"), (b"\x00asm", "WebAssembly"),
    (b"BM", "BMP image"), (b"\x00\x00\x01\x00", "Windows icon"), (b"#!", "script with a #! line"),
]
EMBED = [s for s in SIGS if len(s[0]) >= 4]          # short magics are too noisy to hunt for inside files
FLAG_RX = re.compile(rb"[A-Za-z0-9_]{2,20}\{[ -z|~]{3,120}\}")


# Official download pages only (they always carry the latest file and its SHA-256), never mirrors or direct file links.
ISOS = [
    {"name": "Kali Linux installer ISO", "what": "Install Kali on a VM or a spare computer. Pick 'Installer' for amd64 (or arm64 on Apple Silicon / Arm).",
     "url": "https://www.kali.org/get-kali/#kali-installer-images", "kind": "Security"},
    {"name": "Kali Linux live ISO", "what": "Boot Kali from USB without installing; add persistence if you want your changes kept.",
     "url": "https://www.kali.org/get-kali/#kali-live", "kind": "Security"},
    {"name": "Parrot Security OS", "what": "Debian-based security distro, like Kali. Security edition has the tools; Home edition is for everyday use.",
     "url": "https://parrotsec.org/download/", "kind": "Security"},
    {"name": "Ubuntu Desktop", "what": "The most common Linux desktop. A good clean VM for coding, testing or a second opinion.",
     "url": "https://ubuntu.com/download/desktop", "kind": "Everyday"},
    {"name": "Debian", "what": "Stable Linux that Kali and Parrot are built on. Small 'netinst' ISO downloads the rest while installing.",
     "url": "https://www.debian.org/download", "kind": "Everyday"},
    {"name": "Fedora Workstation", "what": "Up-to-date Linux desktop from the Red Hat family.",
     "url": "https://fedoraproject.org/workstation/download", "kind": "Everyday"},
    {"name": "Windows 11 ISO", "what": "Microsoft's own download page. A Windows VM needs a licence to activate.",
     "url": "https://www.microsoft.com/software-download/windows11", "kind": "Everyday"},
]
VMS = [
    {"name": "Kali ready-made VM images", "what": "Pre-built Kali for VirtualBox, VMware, Hyper-V and QEMU: import and start. Login kali / kali, change it straight away.",
     "url": "https://www.kali.org/get-kali/#kali-virtual-machines", "kind": "Ready-made VM"},
    {"name": "VirtualBox", "what": "Free VM program for Windows, Linux and Intel Macs. Works with the DeezAI Vagrantfile.",
     "url": "https://www.virtualbox.org/wiki/Downloads", "kind": "VM program"},
    {"name": "VMware Workstation Pro / Fusion Pro", "what": "Free since 2024. Download from the Broadcom portal (free account and sign-in needed).",
     "url": "https://support.broadcom.com/group/ecx/productdownloads?subfamily=VMware+Workstation+Pro", "kind": "VM program"},
    {"name": "Hyper-V (Windows 11 Pro)", "what": "Built into Windows Pro and Education; switch it on in Windows features.",
     "url": "https://learn.microsoft.com/en-us/virtualization/hyper-v-on-windows/quick-start/enable-hyper-v", "kind": "VM program"},
    {"name": "UTM (Mac)", "what": "Free VM app for Apple Silicon Macs; use the arm64 Kali or Parrot images.",
     "url": "https://mac.getutm.app", "kind": "VM program"},
    {"name": "QEMU / KVM", "what": "Fast open-source virtualisation on Linux (virt-manager gives it a window).",
     "url": "https://www.qemu.org/download/", "kind": "VM program"},
    {"name": "Vagrant", "what": "Builds throwaway VMs from a short recipe: the DeezAI Vagrantfile below.",
     "url": "https://developer.hashicorp.com/vagrant/install", "kind": "VM program"},
]
VERIFY = {"windows": "Get-FileHash .\\kali-linux-installer-amd64.iso -Algorithm SHA256",
          "linux": "sha256sum kali-linux-installer-amd64.iso",
          "mac": "shasum -a 256 kali-linux-installer-amd64.iso",
          "note": "Compare the result with the SHA-256 on the same official page. If it differs, delete the file."}
MAX_LINKS = 100
LINK_KINDS = ("ISO", "VM", "Other")

def _path():
    return os.path.join(core.LOG_DIR, "ctf.json")


def load():
    d = core._jload(_path(), {}) if core.LOG_DIR else {}
    if not isinstance(d, dict):
        d = {}
    d.setdefault("event", {"name": "", "format": "Jeopardy", "flag": "flag{...}", "start": "", "end": "", "rules": ""})
    d.setdefault("challenges", [])
    d.setdefault("links", [])
    d.setdefault("tracked", [])
    d.setdefault("auto", {"on": False, "words": "beginner, student, uk, tryhackme", "last": 0})
    return d


def _clip(v, n):
    return str(v or "")[:n]


def save_event(e):
    d = load()
    d["event"] = {"name": _clip(e.get("name"), 120), "format": _clip(e.get("format"), 40), "flag": _clip(e.get("flag"), 60),
                  "start": _clip(e.get("start"), 20), "end": _clip(e.get("end"), 20), "rules": _clip(e.get("rules"), 300)}
    core._jdump(_path(), d)
    return {"ok": True}


def save_challenge(c):
    d = load()
    cid = _clip(c.get("id"), 16)
    row = next((x for x in d["challenges"] if x["id"] == cid), None)
    if row is None:
        if len(d["challenges"]) >= MAX_CHAL:
            return {"ok": False, "error": f"{MAX_CHAL} challenges at most."}
        row = {"id": secrets.token_hex(6)}
        d["challenges"].append(row)
    try:
        pts = max(0, min(int(c.get("points") or 0), 100000))
    except (TypeError, ValueError):
        pts = 0
    row.update({"name": _clip(c.get("name"), 120) or "Untitled", "cat": c.get("cat") if c.get("cat") in CATS else "Misc",
                "points": pts, "status": c.get("status") if c.get("status") in STATUSES else "To do",
                "notes": _clip(c.get("notes"), 20000), "flag": _clip(c.get("flag"), 300), "updated": time.strftime("%Y-%m-%d %H:%M")})
    core._jdump(_path(), d)
    return {"ok": True, "id": row["id"]}


def save_link(x):
    """Your own saved download links (ISO, VM or other). https only; kept with the CTF notebook on this computer."""
    d = load()
    url = _clip(x.get("url"), 500).strip()
    if not re.match(r"^https://[^\s/$.?#][^\s]*$", url):
        return {"ok": False, "error": "Only https:// links can be saved."}
    lid = _clip(x.get("id"), 16)
    row = next((r for r in d["links"] if r["id"] == lid), None)
    if row is None:
        if len(d["links"]) >= MAX_LINKS:
            return {"ok": False, "error": f"{MAX_LINKS} saved links at most."}
        row = {"id": secrets.token_hex(6)}
        d["links"].append(row)
    row.update({"name": _clip(x.get("name"), 80).strip() or url.split("/")[2], "url": url,
                "kind": x.get("kind") if x.get("kind") in LINK_KINDS else "Other",
                "note": _clip(x.get("note"), 200), "saved": time.strftime("%Y-%m-%d %H:%M")})
    core._jdump(_path(), d)
    return {"ok": True, "id": row["id"]}


def delete_link(lid):
    d = load()
    d["links"] = [r for r in d["links"] if r["id"] != _clip(lid, 16)]
    core._jdump(_path(), d)
    return {"ok": True}


# ---------------------------------------------------------------- tracked CTFs (yours, found, or added from a link)
# Times are kept as UTC ISO strings. A tracked CTF that has ended is removed when the page next loads,
# unless you pressed Keep. Your challenge notebook ("My tournament") is never removed automatically.
KNOWN = [
    {"match": r"tryhackme\.com/(adventofcyber|christmas)", "name": "TryHackMe Advent of Cyber 2026", "source": "TryHackMe",
     "url": "https://tryhackme.com/adventofcyber", "start": "2026-12-01T16:00:00Z", "end": "2026-12-31T23:59:00Z", "format": "Learning path",
     "note": "24 beginner rooms, one a day at 4 pm GMT from 1 to 24 December. End date is a guess: change it if the prize deadline differs."},
]
MAX_TRACKED = 200


def _ts(iso):
    import calendar
    try:
        return calendar.timegm(time.strptime(str(iso)[:19], "%Y-%m-%dT%H:%M:%S"))
    except ValueError:
        try:
            return calendar.timegm(time.strptime(str(iso)[:16], "%Y-%m-%dT%H:%M"))
        except ValueError:
            return None


def _iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def from_link(url):
    """What we can tell from a pasted CTF link without going online."""
    url = str(url or "").strip()[:500]
    if not re.match(r"^https://[^\s/$.?#][^\s]*$", url):
        return None
    for k in KNOWN:
        if re.search(k["match"], url, re.I):
            return {x: k[x] for x in ("name", "source", "url", "start", "end", "format", "note")}
    m = re.search(r"tryhackme\.com/(?:r/)?room/([A-Za-z0-9_-]{1,60})", url, re.I)
    if m:
        slug = m.group(1)
        return {"name": "TryHackMe room: " + re.sub(r"[-_]+", " ", slug).strip().title(), "source": "TryHackMe", "url": url,
                "start": "", "end": "", "format": "Room", "note": "TryHackMe rooms have no end date: press Keep, or set an end date."}
    m = re.search(r"hackthebox\.com/", url, re.I)
    if m:
        return {"name": "Hack The Box", "source": "Hack The Box", "url": url, "start": "", "end": "", "format": "", "note": ""}
    m = re.search(r"ctftime\.org/event/(\d{1,7})", url, re.I)
    if m:
        return {"name": f"CTFtime event {m.group(1)}", "source": "CTFtime", "url": url, "start": "", "end": "", "format": "",
                "note": "", "ctftime_id": int(m.group(1))}
    host = url.split("/")[2]
    return {"name": host, "source": "Link", "url": url, "start": "", "end": "", "format": "", "note": ""}


def _ctftime_event(e):
    return {"name": _clip(e.get("title"), 120), "source": "CTFtime", "url": _clip(e.get("ctftime_url") or e.get("url"), 500),
            "start": _clip(e.get("start"), 25)[:19] + "Z" if e.get("start") else "", "end": _clip(e.get("finish"), 25)[:19] + "Z" if e.get("finish") else "",
            "format": _clip(e.get("format"), 40), "note": ("On-site. " if e.get("onsite") else "Online. ") + (f"Weight {e.get('weight')}." if e.get("weight") else ""),
            "ctftime_id": e.get("id"), "official": _clip(e.get("url"), 500)}


def upcoming(days=30, limit=40):
    """Upcoming CTFs from CTFtime's public API. Only when online lookups are switched on."""
    if not core.ONLINE:
        return {"ok": False, "error": "Online lookups are off. Switch them on in the dashboard to find upcoming CTFs."}
    import json as _json
    from . import online
    t = int(time.time())
    try:
        raw = _json.loads(online._get(f"https://ctftime.org/api/v1/events/?limit={int(limit)}&start={t}&finish={t + int(days) * 86400}"))
    except Exception as ex:  # network, JSON or refusal
        return {"ok": False, "error": f"CTFtime could not be reached ({type(ex).__name__})."}
    return {"ok": True, "events": [_ctftime_event(e) for e in raw if isinstance(e, dict)][:limit]}


def track(x, d=None):
    """Add or update a tracked CTF. x may be a link-derived dict or a CTFtime event."""
    own = d is None
    d = d or load()
    url = _clip(x.get("url"), 500)
    if not url.startswith("https://"):
        return {"ok": False, "error": "Only https:// links can be added."}
    tid = _clip(x.get("id"), 16)
    row = next((r for r in d["tracked"] if (tid and r["id"] == tid) or (not tid and r["url"] == url)), None)
    if row is None:
        if len(d["tracked"]) >= MAX_TRACKED:
            return {"ok": False, "error": f"{MAX_TRACKED} tracked CTFs at most."}
        row = {"id": secrets.token_hex(6), "saved": False, "added": _iso(time.time())}
        d["tracked"].append(row)
    for k, n in (("name", 120), ("source", 30), ("format", 40), ("note", 300)):
        if k in x:
            row[k] = _clip(x.get(k), n)
    row["url"] = url
    for k in ("start", "end"):
        if k in x:
            t = _ts(x.get(k)) if x.get(k) else None
            row[k] = _iso(t) if t else ""
    if "saved" in x:
        row["saved"] = bool(x.get("saved"))
    if x.get("ctftime_id"):
        row["ctftime_id"] = int(x["ctftime_id"])
    row.setdefault("name", url.split("/")[2])
    if own:
        core._jdump(_path(), d)
    return {"ok": True, "id": row["id"]}


def track_link(url):
    info = from_link(url)
    if not info:
        return {"ok": False, "error": "Paste a link that starts with https://"}
    if info.get("ctftime_id") and core.ONLINE:
        import json as _json
        from . import online
        try:
            info.update(_ctftime_event(_json.loads(online._get(f"https://ctftime.org/api/v1/events/{info['ctftime_id']}/"))))
            info["url"] = url
        except Exception:
            pass
    return track(info)


def untrack(tid):
    d = load()
    d["tracked"] = [r for r in d["tracked"] if r["id"] != _clip(tid, 16)]
    core._jdump(_path(), d)
    return {"ok": True}


def prune(d=None, now_t=None):
    """Remove tracked CTFs that have ended (an hour's grace), unless kept. Returns the names removed."""
    own = d is None
    d = d or load()
    now_t = now_t or time.time()
    gone = [r for r in d["tracked"] if not r.get("saved") and r.get("end") and (_ts(r["end"]) or now_t) < now_t - 3600]
    if gone:
        d["tracked"] = [r for r in d["tracked"] if r not in gone]
        if own:
            core._jdump(_path(), d)
    return [r["name"] for r in gone]


def set_auto(on, words):
    d = load()
    d["auto"].update({"on": bool(on), "words": _clip(words, 200)})
    core._jdump(_path(), d)
    return {"ok": True}


def auto_add(force=False):
    """If automatic adding is on (and online lookups are on), add upcoming CTFtime events whose name or
    format contains one of your words. Runs at most every 6 hours."""
    d = load()
    a = d["auto"]
    if not a.get("on") or not core.ONLINE or (not force and time.time() - a.get("last", 0) < 6 * 3600):
        return {"ok": True, "added": []}
    words = [w.strip().lower() for w in a.get("words", "").split(",") if w.strip()]
    up = upcoming(days=21, limit=60)
    if not up.get("ok"):
        return up
    added = []
    have = {r["url"] for r in d["tracked"]} | {r.get("ctftime_id") for r in d["tracked"]}
    for e in up["events"]:
        text = f"{e['name']} {e['format']} {e['note']}".lower()
        if e["url"] in have or e.get("ctftime_id") in have or (words and not any(w in text for w in words)):
            continue
        if track(e, d).get("ok"):
            added.append(e["name"])
    a["last"] = int(time.time())
    core._jdump(_path(), d)
    return {"ok": True, "added": added}


def tracked_view():
    """Tracked CTFs after pruning, soonest first, plus what was just removed."""
    d = load()
    gone = prune(d)
    if gone:
        core._jdump(_path(), d)
    def key(r):
        return (_ts(r.get("end")) or 4e9, r.get("name", ""))
    return {"tracked": sorted(d["tracked"], key=key), "removed": gone, "auto": d["auto"], "online": bool(core.ONLINE)}


def delete_challenge(cid):
    d = load()
    d["challenges"] = [x for x in d["challenges"] if x["id"] != _clip(cid, 16)]
    core._jdump(_path(), d)
    return {"ok": True}


def _entropy(b):
    if not b:
        return 0.0
    counts = [0] * 256
    for x in b:
        counts[x] += 1
    n = len(b)
    return round(-sum(c / n * math.log2(c / n) for c in counts if c), 3)


def inspect(data, name="file"):
    """Describe a challenge file from its bytes. Nothing is run or written to disk."""
    kind = next((what for magic, what in SIGS if data.startswith(magic)), None)
    if kind is None:
        try:
            data[:4096].decode("utf-8")
            kind = "text"
        except UnicodeDecodeError:
            kind = "unknown binary data"
    embedded = []
    for magic, what in EMBED:
        start = 1
        while len(embedded) < 60:
            i = data.find(magic, start)
            if i < 0:
                break
            embedded.append({"offset": i, "hex": hex(i), "what": what})
            start = i + 1
    embedded.sort(key=lambda e: e["offset"])
    strs = [m.group().decode("ascii") for m in re.finditer(rb"[\x20-\x7e]{5,}", data[:8 * 1024 * 1024])]
    flags = sorted({m.group().decode("latin-1") for m in FLAG_RX.finditer(data)})[:40]
    after_end = None
    if data.startswith(b"\x89PNG"):
        i = data.find(b"IEND")
        if 0 <= i and len(data) > i + 8:
            after_end = len(data) - (i + 8)
    elif data.startswith(b"\xff\xd8"):
        i = data.rfind(b"\xff\xd9")
        if 0 <= i < len(data) - 2:
            after_end = len(data) - (i + 2)
    sec = None
    if data.startswith((b"\x7fELF", b"MZ")):
        from . import hardening
        rows = hardening._elf(data) if data.startswith(b"\x7fELF") else hardening._pe(data)
        sec = rows
    blocks = [_entropy(data[i:i + 4096]) for i in range(0, min(len(data), 4096 * 256), 4096)]
    return {"name": name, "size": len(data), "kind": kind, "sha256": hashlib.sha256(data).hexdigest(),
            "md5": hashlib.md5(data, usedforsecurity=False).hexdigest(), "entropy": _entropy(data[:4 * 1024 * 1024]), "blocks": blocks,
            "embedded": embedded, "strings_count": len(strs), "strings": strs[:400], "flags": flags,
            "after_end": after_end, "checksec": sec}


KALI = {
    "what": "Kali Linux is a free Debian-based Linux made for security testing. It comes with hundreds of tools ready to use, "
            "which saves a lot of setting up for CTFs. You do not have to use Kali: any Linux with the right tools works.",
    "ways": [
        {"how": "Ready-made virtual machine (recommended)",
         "detail": "Download the VirtualBox, VMware, Hyper-V or QEMU image from kali.org/get-kali, check its SHA-256, import it, "
                   "and take a snapshot before you start. Default login kali / kali: change it straight away.",
         "cmd": "", "link": "https://www.kali.org/get-kali/#kali-virtual-machines"},
        {"how": "Vagrant (one command, easy to throw away)",
         "detail": "Install Vagrant and VirtualBox, then use the DeezAI Vagrantfile below: host-only extra network, no shared "
                   "folders, clipboard and drag-and-drop off.",
         "cmd": "vagrant up", "link": "https://www.kali.org/docs/virtualization/install-vagrant-guest-vm/"},
        {"how": "Windows: WSL 2 (+ Win-KeX for a desktop)",
         "detail": "Runs Kali inside Windows 10/11. Handy, but it shares more with Windows than a VM does, so keep untrusted "
                   "challenge binaries in a VM or the DeezAI sandbox.",
         "cmd": "wsl --install -d kali-linux\nsudo apt update && sudo apt install -y kali-win-kex\nkex --win -s",
         "link": "https://www.kali.org/docs/wsl/win-kex/"},
        {"how": "Docker / Podman container",
         "detail": "The official image is tiny and has no tools in it; install a metapackage. DeezAI's sandbox builds its own "
                   "small offline image from it (see below).",
         "cmd": "docker run --rm -it kalilinux/kali-rolling\napt update && apt -y install kali-linux-headless",
         "link": "https://www.kali.org/docs/containers/official-kalilinux-docker-images/"},
        {"how": "Live USB",
         "detail": "Boots a whole computer into Kali without installing. Best on a spare machine, not your everyday one.",
         "cmd": "", "link": "https://www.kali.org/docs/usb/live-usb-install-with-windows/"},
    ],
    "safety": [
        "Only download Kali from kali.org (or its official Docker / Vagrant accounts) and check the SHA-256.",
        "Change the default kali / kali password on first login.",
        "Take a snapshot before each challenge and roll back after; treat challenge files as hostile.",
        "Use NAT or host-only networking. Do not bridge a CTF VM onto your home network.",
        "Connect to the organisers' VPN from inside the VM, never from your main computer.",
        "Turn off shared folders, shared clipboard and drag-and-drop unless you need them for a moment.",
        "Only attack the targets the organisers list. Other players, the scoreboard and the CTF's own servers are out of scope "
        "unless the rules say otherwise. Testing anything else without written permission is illegal in the UK "
        "(Computer Misuse Act 1990) and most other countries.",
    ],
    "tools": {
        "Web": ["Burp Suite (proxy, repeater)", "ffuf / gobuster (find hidden pages)", "sqlmap (SQL injection)", "curl, browser dev tools"],
        "Crypto": ["CyberChef (decode anything)", "Python + pycryptodome", "hashcat / John the Ripper (hash cracking)", "SageMath (maths-heavy RSA)"],
        "Pwn": ["gdb + pwndbg or GEF", "pwntools (Python)", "checksec", "ROPgadget / ropper"],
        "Reverse": ["Ghidra", "radare2 / Cutter", "strings, file, ltrace, strace", "objdump"],
        "Forensics": ["binwalk / foremost (carve hidden files)", "exiftool (metadata)", "Wireshark / tshark (packet captures)", "Volatility 3 (memory dumps)", "Autopsy (disk images)"],
        "Stego": ["steghide / stegseek", "zsteg (PNG/BMP)", "Audacity / Sonic Visualiser (spectrograms)", "exiftool"],
        "OSINT": ["exiftool", "reverse image search", "Wayback Machine", "theHarvester"],
        "Network": ["nmap", "netcat (nc)", "Wireshark"],
    },
}

LEARN = [
    {"name": "picoCTF", "url": "https://picoctf.org/", "why": "Best place to start: free, beginner-friendly, all year round."},
    {"name": "OverTheWire: Bandit", "url": "https://overthewire.org/wargames/bandit/", "why": "Learn the Linux command line one level at a time."},
    {"name": "CTFtime", "url": "https://ctftime.org/", "why": "Calendar of tournaments, team rankings and write-ups."},
    {"name": "CryptoHack", "url": "https://cryptohack.org/", "why": "Free, fun crypto challenges from basics to RSA and ECC."},
    {"name": "pwn.college", "url": "https://pwn.college/", "why": "Free course for binary exploitation and Linux internals."},
    {"name": "TryHackMe", "url": "https://tryhackme.com/", "why": "Guided rooms in the browser; many free."},
    {"name": "Hack The Box", "url": "https://www.hackthebox.com/", "why": "Practice machines and CTF challenges."},
    {"name": "CyberChef", "url": "https://gchq.github.io/CyberChef/", "why": "GCHQ's 'Swiss army knife' for encodings and ciphers."},
    {"name": "Kali documentation", "url": "https://www.kali.org/docs/", "why": "Official install and tool guides."},
    {"name": "NCSC: phishing", "url": "https://www.ncsc.gov.uk/collection/phishing-scams", "why": "UK guidance on spotting and reporting scams.", "aware": True},
    {"name": "Stop! Think Fraud", "url": "https://stopthinkfraud.campaign.gov.uk/", "why": "UK government advice on everyday fraud.", "aware": True},
    {"name": "Take Five to Stop Fraud", "url": "https://www.takefive-stopfraud.org.uk/", "why": "Banks' campaign on bank-impersonation scams.", "aware": True},
]

FORMATS = [
    {"name": "Jeopardy", "about": "A board of challenges in categories, each worth points. Solve one, find the flag, submit it. Most beginner CTFs."},
    {"name": "Attack-Defence", "about": "Every team gets the same servers. You patch yours and attack the others' copies, only within the game network."},
    {"name": "King of the Hill", "about": "Teams fight to take and hold control of shared machines; points for time held."},
    {"name": "Mixed / Boot2Root", "about": "Hack one machine from the outside to user, then to root. Common on practice sites."},
]


# ---- people: social engineering and human error (awareness, not attack scripts) ----
SOCIAL = [
    {"name": "Phishing (email)", "how": "A message pretending to be a bank, parcel firm, boss or service, with a link or attachment.",
     "flags": ["Urgency or a threat (account closed, fine, missed parcel)", "Link text and real address do not match",
               "Asks you to log in, pay, or open an attachment", "Sender address slightly wrong"],
     "do": "Do not click. Open the real app or type the real address yourself. Forward the email to report@phishing.gov.uk."},
    {"name": "Smishing (text) and messaging apps", "how": "The same trick by SMS, WhatsApp or social media; often 'Hi Mum, new number'.",
     "flags": ["A new number claiming to be someone you know", "Asks for money or a code", "A short link"],
     "do": "Call the person on the number you already have. Forward scam texts to 7726 (free)."},
    {"name": "Vishing (phone) and AI voice clones", "how": "A caller posing as your bank, the police, IT support or a relative. AI can now copy a voice from a short clip.",
     "flags": ["Asks you to move money to a 'safe account'", "Asks for a one-time code or PIN", "Wants remote access to your computer",
               "Pressure to act now and keep it secret"],
     "do": "Hang up. Call back on the number on your card or the official website, ideally from another phone. Agree a family code word."},
    {"name": "Quishing (QR codes)", "how": "A fake QR sticker on a parking meter or poster, or a QR in an email, that leads to a fake payment page.",
     "flags": ["A sticker over the original code", "A QR in an email asking you to 'verify'", "A payment page you did not expect"],
     "do": "Use the official app or type the address. Check the address the camera shows before opening it."},
    {"name": "Pretexting and business email compromise", "how": "A believable story, e.g. a supplier changing bank details or the boss needing gift cards.",
     "flags": ["Changed bank details", "Gift cards or crypto as payment", "Bypassing the normal process 'just this once'"],
     "do": "Confirm by phone on a number you already hold. Two people sign off on any bank-detail change."},
    {"name": "MFA fatigue (push bombing)", "how": "Someone has your password and keeps sending login approvals until you tap Approve.",
     "flags": ["Approval requests you did not start", "Lots of them at odd hours"],
     "do": "Never approve a request you did not start. Deny, then change that password, and use number-matching or a passkey."},
    {"name": "Tailgating and in-person tricks", "how": "Following someone through a secure door, or posing as a courier or engineer.",
     "flags": ["No badge or visitor pass", "Hands full, asking you to hold the door", "Unexpected 'maintenance'"],
     "do": "Politely direct them to reception. It is fine to check."},
    {"name": "Baiting", "how": "A USB stick left in a car park, or a 'free' download, film or game.",
     "flags": ["Found USB drives", "Free paid software", "Prizes you did not enter for"],
     "do": "Never plug in found drives. Hand them to IT. Download only from official stores."},
    {"name": "Deepfake video and fake profiles", "how": "Fake video calls, AI headshots and invented recruiters or romances.",
     "flags": ["Will not do an unplanned live call", "Odd lip-sync or lighting", "Moves the chat to another app fast", "Money or crypto 'investments'"],
     "do": "Verify through a second channel. Never send money to someone you have only met online."},
]
HUMAN_ERROR = [
    {"name": "Reused or weak passwords", "fix": "A password manager, a different password everywhere, and passkeys where offered."},
    {"name": "Email to the wrong person", "fix": "Check the To line; turn on delayed send; do not use autocomplete for sensitive mail."},
    {"name": "Oversharing online", "fix": "Pet names, school, birthdays and holiday dates are answers to security questions. Share less publicly."},
    {"name": "Skipping updates", "fix": "Turn on automatic updates for the system, browser and phone."},
    {"name": "Lost or unlocked devices", "fix": "Screen lock, device encryption and 'find my device'. Lock the screen when you walk away (Win+L, Ctrl+Cmd+Q)."},
    {"name": "Misconfigured sharing", "fix": "Check 'anyone with the link' settings on cloud files and shared folders."},
    {"name": "Pasting secrets into AI or chat", "fix": "Use DeezAI's Safe paste to cover personal data before sharing."},
    {"name": "Panic after a mistake", "fix": "Report it quickly. Fast reporting limits the damage; blame makes people hide mistakes."},
]
REPORT_UK = [
    {"what": "Suspicious email", "how": "Forward to report@phishing.gov.uk (NCSC)."},
    {"what": "Scam text", "how": "Forward to 7726 (free). For a scam call, text 'Call' and the number to 7726."},
    {"what": "Lost money or been hacked (England, Wales, Northern Ireland)", "how": "Report Fraud: reportfraud.police.uk or 0300 123 2040. Call your bank straight away too."},
    {"what": "Scotland", "how": "Police Scotland on 101."},
    {"what": "Someone in danger now", "how": "999."},
]
QUIZ = [  # fictional brands and people only
    {"msg": "From: Northbank Security <alerts@northbank-secure-login.co>\nYour account will be closed in 2 hours. Verify now: http://northbank-secure-login.co/verify",
     "scam": True, "why": "Urgent threat, a look-alike address that is not the bank's real domain, and a login link."},
    {"msg": "Hi Mum, I dropped my phone, this is my new number. Can you send £180 for rent today? I'll pay you back Friday x",
     "scam": True, "why": "New number, money request, urgency. Call your child on their old number first."},
    {"msg": "ParcelPal: We tried to deliver your parcel. A £1.45 redelivery fee is due: parcelpal-redeliver.info",
     "scam": True, "why": "Small fee to get card details, odd domain, and you did not expect a parcel."},
    {"msg": "Reminder from your dentist: appointment on Tuesday at 10:30. Reply C to confirm. No links, no payment.",
     "scam": False, "why": "No link, no payment, no request for data, and it matches something you booked."},
    {"msg": "From your manager (personal Gmail): I'm in a meeting, can't talk. Buy 5 x £100 gift cards for a client and send me the codes.",
     "scam": True, "why": "Gift cards, secrecy, can't talk, a personal address. Classic business email compromise."},
    {"msg": "Login approval request: Sign in from London. Approve?  (You are not signing in anywhere.)",
     "scam": True, "why": "MFA fatigue: someone has your password. Deny and change it."},
]


def guide():
    from . import hak5kit, socguide
    return {"soc": socguide.report(), "hak5": hak5kit.report("security"), "isos": ISOS, "vms": VMS, "verify": VERIFY, "link_kinds": list(LINK_KINDS), "kali": KALI, "learn": LEARN, "formats": FORMATS, "cats": CATS, "statuses": STATUSES,
            "social": SOCIAL, "human": HUMAN_ERROR, "report": REPORT_UK, "quiz": QUIZ}
