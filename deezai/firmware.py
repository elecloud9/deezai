# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""BIOS / UEFI firmware: what this computer runs, how old it is, and whether an update is offered (read-only).

DeezAI never installs or flashes firmware. On Linux it asks fwupd (the Linux Vendor Firmware Service client),
which many makers publish to. On Windows it reads the BIOS version and points to the maker's support page;
some makers also deliver BIOS updates through Windows Update.
"""
import datetime as dt
import glob
import json
import os
import platform
import re
import shutil
import subprocess

from .core import add

SUPPORT = {   # maker -> official support / driver page (search by model or serial there)
    "dell": "https://www.dell.com/support/home",
    "hp": "https://support.hp.com/drivers", "hewlett": "https://support.hp.com/drivers",
    "lenovo": "https://pcsupport.lenovo.com",
    "asus": "https://www.asus.com/support/download-center/",
    "acer": "https://www.acer.com/support",
    "msi": "https://www.msi.com/support/download",
    "micro-star": "https://www.msi.com/support/download",
    "gigabyte": "https://www.gigabyte.com/Support",
    "asrock": "https://www.asrock.com/support/index.asp",
    "microsoft": "https://support.microsoft.com/surface",
    "samsung": "https://www.samsung.com/support/",
    "toshiba": "https://support.dynabook.com", "dynabook": "https://support.dynabook.com",
    "framework": "https://knowledgebase.frame.work/",
    "intel": "https://www.intel.com/content/www/us/en/support.html",
    "supermicro": "https://www.supermicro.com/en/support/resources/downloadcenter/",
}
VIRTUAL = ("innotek", "virtualbox", "vmware", "qemu", "seabios", "bochs", "xen", "parallels", "hyper-v", "microsoft corporation virtual",
           "amazon ec2", "google compute", "kvm", "proxmox")


def _run(cmd, timeout=20):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, check=False)
        return r.returncode, r.stdout[:2_000_000].decode("utf-8", "replace"), r.stderr[:20000].decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired) as e:
        return -1, "", str(e)


def _date(s):
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%Y%m%d", "%d/%m/%Y"):
        try:
            return dt.datetime.strptime(s.strip()[:10], fmt).date()
        except ValueError:
            continue
    m = re.match(r"(\d{8})", s or "")
    if m:
        try:
            return dt.datetime.strptime(m.group(1), "%Y%m%d").date()
        except ValueError:
            pass
    return None


def _linux():
    def rd(n):
        try:
            with open(f"/sys/class/dmi/id/{n}", encoding="utf-8", errors="replace") as f:
                return f.read().strip()
        except OSError:
            return ""
    info = {"bios_vendor": rd("bios_vendor"), "bios_version": rd("bios_version"), "bios_date": rd("bios_date"),
            "maker": rd("sys_vendor"), "model": rd("product_name"), "board": " ".join(x for x in (rd("board_vendor"), rd("board_name")) if x)}
    info["mode"] = "UEFI" if os.path.isdir("/sys/firmware/efi") else "Legacy BIOS"
    sb = None
    for f in glob.glob("/sys/firmware/efi/efivars/SecureBoot-*"):
        try:
            with open(f, "rb") as fh:
                b = fh.read()
            sb = bool(b[-1]) if b else None
        except OSError:
            pass
    if sb is None and shutil.which("mokutil"):
        code, out, _ = _run(["mokutil", "--sb-state"], 8)
        if code == 0:
            sb = "enabled" in out.lower()
    info["secure_boot"] = sb
    if shutil.which("systemd-detect-virt"):
        code, out, _ = _run(["systemd-detect-virt"], 5)
        if code == 0 and out.strip() and out.strip() != "none":
            info["hypervisor"] = out.strip()
    return info


def _windows():
    ps = ("$b=Get-CimInstance Win32_BIOS; $c=Get-CimInstance Win32_ComputerSystem; $m=Get-CimInstance Win32_BaseBoard;"
          "$sb=$null; try { $sb=Confirm-SecureBootUEFI -ErrorAction Stop } catch {};"
          "$fw=$env:firmware_type;"
          "[pscustomobject]@{bios_vendor=$b.Manufacturer; bios_version=$b.SMBIOSBIOSVersion; bios_date=$b.ReleaseDate.ToString('yyyy-MM-dd');"
          "maker=$c.Manufacturer; model=$c.Model; board=($m.Manufacturer+' '+$m.Product); secure_boot=$sb; mode=$fw} | ConvertTo-Json -Compress")
    code, out, err = _run(["powershell", "-NoProfile", "-Command", ps], 25)
    try:
        info = json.loads(out)
    except ValueError:
        return {"error": (err or "Could not read the BIOS details.").strip()[:200]}
    info["mode"] = {"UEFI": "UEFI", "Legacy": "Legacy BIOS"}.get(info.get("mode") or "", info.get("mode") or "Unknown")
    return info


def info():
    s = platform.system()
    d = _linux() if s == "Linux" else _windows() if s == "Windows" else {"error": f"Firmware details are not read on {s}."}
    if d.get("error"):
        return d
    when = _date(d.get("bios_date") or "")
    d["bios_date"] = when.isoformat() if when else (d.get("bios_date") or None)
    d["age_years"] = round((dt.date.today() - when).days / 365.25, 1) if when else None
    blob = " ".join(str(d.get(k) or "") for k in ("bios_vendor", "maker", "model", "board")).lower()
    d["virtual"] = any(v in blob for v in VIRTUAL) or bool(d.get("hypervisor"))
    if not any(d.get(k) for k in ("bios_vendor", "bios_version", "maker")):
        d["note"] = "This computer does not share its BIOS details with programs (common in containers and some cloud machines)."
    maker = (d.get("maker") or "").lower()
    d["support_url"] = next((u for k, u in SUPPORT.items() if k in maker), None) or \
        next((u for k, u in SUPPORT.items() if k in (d.get("board") or "").lower()), None)
    advice = []
    if d["virtual"]:
        advice.append("This is a virtual machine: its 'BIOS' comes from the hypervisor. Update the hypervisor (VirtualBox, VMware, Hyper-V, Proxmox) instead.")
    elif d["age_years"] is not None and d["age_years"] >= 3:
        advice.append(f"The BIOS is about {d['age_years']:.0f} years old. Makers often fix security problems in BIOS updates, so it is worth checking for a newer one.")
    if d.get("secure_boot") is False and d.get("mode") == "UEFI" and not d["virtual"]:
        advice.append("Secure Boot is off. It helps stop harmful code loading before Windows or Linux starts.")
    if d.get("mode") == "Legacy BIOS" and not d["virtual"] and not d.get("note"):
        advice.append("The computer starts in legacy BIOS mode, which cannot use Secure Boot.")
    d["advice"] = advice
    d["updates_via"] = "fwupd" if s == "Linux" and shutil.which("fwupdmgr") else ("Windows Update or the maker's support page" if s == "Windows" else "the maker's support page")
    return d


def check_updates():
    """Ask for available firmware updates without installing anything. Linux: fwupd. Others: guidance only."""
    d = info()
    res = {"info": d, "checked": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "updates": [], "how": d.get("updates_via")}
    if platform.system() == "Linux" and shutil.which("fwupdmgr"):
        from . import core as _core
        if _core.ONLINE:
            _run(["fwupdmgr", "refresh", "--force", "--no-reboot-check"], 60)   # fetch LVFS metadata (no install)
        else:
            res["offline"] = "Online lookups are off, so this uses the firmware list fwupd already has. Switch them on for the newest list."
        code, out, err = _run(["fwupdmgr", "get-updates", "--json", "--no-reboot-check"], 60)
        try:
            data = json.loads(out) if out.strip() else {}
        except ValueError:
            data = {}
        for dev in data.get("Devices", []):
            for rel in dev.get("Releases", [])[:1]:
                res["updates"].append({"device": dev.get("Name"), "current": dev.get("Version"), "new": rel.get("Version"),
                                       "summary": rel.get("Summary") or "", "urgency": rel.get("Urgency") or "",
                                       "security": "security" in json.dumps(rel).lower()})
        if not data and code != 0:
            msg = (err or out).strip().splitlines()[-1:] or [""]
            res["note"] = "fwupd: " + (msg[0][:200] or "no answer") if "No updatable devices" not in (err + out) else "fwupd found no devices it can update on this computer."
        elif not res["updates"]:
            res["note"] = "fwupd: no firmware updates are offered for this computer right now." + (" " + res["offline"] if res.get("offline") else "")
    elif platform.system() == "Linux":
        res["note"] = "fwupd is not installed. Install it with:  sudo apt install fwupd   then check again. Or use the maker's support page."
    else:
        res["note"] = ("Windows does not offer one place to check BIOS versions. Open the maker's support page, enter the model "
                       "or serial number, and compare the newest BIOS version with yours. Some makers also send BIOS updates through Windows Update.")
    for u in res["updates"]:
        add("firmware", "MEDIUM" if u["security"] else "LOW", f"Firmware update offered: {u['device']}",
            f"{u['current']} -> {u['new']}. {u['summary']}"[:300])
    return res
