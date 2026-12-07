# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Nearby Bluetooth devices and USB/serial devices (read-only)."""
import platform
import os
import re
import time

from .core import add, header, psutil
from .signatures import match_signature, AI_WEARABLES, USB_IDS


def scan_nearby(seconds=8, assume_yes=False):
    header("6. Nearby Bluetooth devices")
    try:
        import asyncio
        from bleak import BleakScanner
    except ImportError:
        print("  Bluetooth scan needs:  pip install bleak")
        return []
    if not assume_yes:
        try:
            if input("  Listen for nearby Bluetooth devices for a few seconds? This only hears what devices "
                     "already broadcast and never connects. [y/N] ").strip().lower() not in ("y", "yes"):
                print("  Bluetooth scan skipped.")
                return []
        except EOFError:
            return []

    async def run():
        return await BleakScanner.discover(timeout=seconds, return_adv=True)
    try:
        found = asyncio.run(run())
    except Exception as e:
        print(f"  Bluetooth not available: {e}")
        return []
    out = []
    for dev, adv in found.values():
        name = (adv.local_name or dev.name or "").strip()
        wear = next((v for k, v in AI_WEARABLES.items()
                     if re.search(rf"(^|\W){re.escape(k)}(\W|$)", name.lower())), None)
        rssi = adv.rssi
        dist = "very close" if rssi > -60 else "in the room" if rssi > -75 else "further away"
        out.append({"name": name or "(no name)", "ai": wear, "signal": rssi, "distance": dist})
        if wear:
            # no hardware address logged: these may be other people's devices
            add("nearby", "MEDIUM", f"AI wearable nearby: {wear}", f"name='{name}'  {dist} (signal {rssi} dBm)")
    named = sum(1 for d in out if d["name"] != "(no name)")
    add("nearby", "INFO", f"Bluetooth scan: {len(out)} devices nearby ({named} named)",
        f"{sum(1 for d in out if d['ai'])} AI wearables; addresses not stored")
    for d in sorted(out, key=lambda d: -d["signal"])[:15]:
        print(f"    {d['distance']:<13} {d['name'][:40]:<40} {d['ai'] or ''}")
    return out


def serial_devices():
    try:
        from serial.tools import list_ports
    except ImportError:
        return None
    out = []
    for p in list_ports.comports():
        vid = f"{p.vid:04x}" if p.vid is not None else ""
        pid = f"{p.pid:04x}" if p.pid is not None else ""
        out.append({"port": p.device, "description": p.description or "", "manufacturer": p.manufacturer or "",
                    "product": p.product or "", "serial": p.serial_number or "", "vid_pid": f"{vid}:{pid}" if vid else "",
                    "kind": USB_IDS.get(vid, "")})
    return out


def scan_serial():
    header("7. Devices connected by USB / serial")
    devs = serial_devices()
    if devs is None:
        print("  USB/serial listing needs:  pip install pyserial")
        return []
    for d in devs:
        add("serial", "INFO", f"Connected device on {d['port']}: {d['kind'] or d['description'] or 'unknown'}",
            f"{d['manufacturer']} {d['product']}  id={d['vid_pid']}  serial={d['serial'] or '-'}")
    if not devs:
        print("  No USB/serial devices connected.")
    return devs


def serial_listen(port, baud=115200, seconds=5):
    """Read-only: open the port, never write, capture what the device prints."""
    try:
        import serial
    except ImportError:
        return {"error": "Needs:  pip install pyserial"}
    if port not in {d["port"] for d in (serial_devices() or [])}:
        return {"error": "That port is not connected."}
    baud = int(baud) if int(baud) in (9600, 19200, 38400, 57600, 115200, 230400) else 115200
    seconds = max(1, min(int(seconds), 15))
    try:
        with serial.Serial(port, baud, timeout=0.5, write_timeout=0, dsrdtr=False, rtscts=False) as ser:
            ser.dtr = False          # don't reset boards that reboot on DTR
            data, end = b"", time.time() + seconds
            while time.time() < end and len(data) < 8192:
                data += ser.read(512)
    except Exception as e:
        return {"error": f"Could not open {port}: {e}"}
    text = data.decode("utf-8", "replace")
    text = "".join(ch for ch in text if ch in "\n\t" or ch.isprintable())[:4000]
    hints = [w for w in ("U-Boot", "OpenWrt", "RouterOS", "Cisco", "Juniper", "Linux version", "login:", "BusyBox",
                         "ESP-ROM", "Arduino", "ollama", "llama") if w.lower() in text.lower()]
    add("serial", "LOW", f"Listened to {port} for {seconds}s (read-only)",
        f"{len(data)} bytes at {baud} baud; recognised: {', '.join(hints) or 'nothing specific'}")
    return {"port": port, "baud": baud, "bytes": len(data), "text": text, "hints": hints}


# --------------------------------------------------------------------------
# Camera and microphone in use (FR-07) - read-only
# --------------------------------------------------------------------------
def _linux_av_users():
    users = {}
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        fd_dir = f"/proc/{pid}/fd"
        try:
            for fd in os.listdir(fd_dir)[:4096]:
                try:
                    target = os.readlink(os.path.join(fd_dir, fd))
                except OSError:
                    continue
                kind = ("camera" if target.startswith("/dev/video") else
                        "microphone" if re.match(r"/dev/snd/pcmC\d+D\d+c$", target) else None)
                if kind:
                    users.setdefault(int(pid), set()).add(kind)
        except (PermissionError, FileNotFoundError, ProcessLookupError):
            continue
    out = []
    for pid, kinds in users.items():
        try:
            p = psutil.Process(pid)
            out.append({"pid": pid, "app": p.name(), "path": p.exe() or "", "uses": sorted(kinds),
                        "cmd": " ".join(p.cmdline())[:200]})
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return out


def _windows_av_users():
    import winreg
    out = []
    base = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore"
    for kind, cap in (("camera", "webcam"), ("microphone", "microphone")):
        for sub in ("NonPackaged", ""):
            try:
                root = winreg.OpenKey(winreg.HKEY_CURRENT_USER, f"{base}\\{cap}" + (f"\\{sub}" if sub else ""))
            except OSError:
                continue
            i = 0
            while True:
                try:
                    name = winreg.EnumKey(root, i)
                except OSError:
                    break
                i += 1
                try:
                    k = winreg.OpenKey(root, name)
                    stop, _ = winreg.QueryValueEx(k, "LastUsedTimeStop")
                    start, _ = winreg.QueryValueEx(k, "LastUsedTimeStart")
                except OSError:
                    continue
                if start and stop == 0:                    # started and not stopped = in use now
                    path = name.replace("#", "\\")
                    out.append({"pid": None, "app": os.path.basename(path) or name, "path": path, "uses": [kind], "cmd": ""})
    return out


def camera_mic_in_use():
    """Programs using the camera or a microphone right now, flagged when they are AI."""
    sysname = platform.system()
    try:
        users = (_linux_av_users() if sysname == "Linux" else
                 _windows_av_users() if sysname == "Windows" else None)
    except Exception as e:
        return {"supported": False, "note": f"could not check: {e}", "users": []}
    if users is None:
        return {"supported": False, "users": [],
                "note": "macOS does not let apps see which program uses the camera or microphone; watch for the green/orange dot in the menu bar."}
    for u in users:
        hits = match_signature(f"{u['app']} {u['path']} {u['cmd']}".lower())
        u["ai"] = hits[0][0] if hits else None
        what = " and ".join(u["uses"])
        if u["ai"]:
            add("processes", "HIGH", f"{u['ai']} is using the {what}", f"{u['path'] or u['app']} PID {u['pid'] or '-'}")
        else:
            add("processes", "INFO", f"{u['app']} is using the {what}", f"{u['path'] or u['app']}")
    return {"supported": True, "users": users}
