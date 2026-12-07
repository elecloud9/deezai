# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Run DeezAI in the background when you sign in, and remove it again. Per-user only: no administrator rights.

  Windows  Task Scheduler task "DeezAI" (at log on, limited rights)
  macOS    ~/Library/LaunchAgents/com.deezai.agent.plist (launchd user agent)
  Linux    ~/.config/systemd/user/deezai.service (systemd user unit)
The service runs the dashboard on this computer only (127.0.0.1) with calm notifications on.
"""
import os
import platform
import shlex
import shutil
import subprocess
import sys
from xml.sax.saxutils import escape

LABEL = "com.deezai.agent"
TASK = "DeezAI"


def _command(extra=()):
    """The command the service runs: the frozen program, or this Python with deezai.py."""
    if getattr(sys, "frozen", False):
        base = [sys.executable]
    else:
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        base = [sys.executable, os.path.join(here, "deezai.py")]
    from . import core
    data = os.path.abspath(core.LOG_DIR or "deezai_data")
    return base + ["--ui", "--notify", "--logdir", data] + list(extra)


def _paths():
    home = os.path.expanduser("~")
    return {"Darwin": os.path.join(home, "Library", "LaunchAgents", LABEL + ".plist"),
            "Linux": os.path.join(home, ".config", "systemd", "user", "deezai.service")}


def _run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
        return r.returncode == 0, (r.stdout + r.stderr).strip()[:400]
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)


def install():
    cmd = _command()
    sysname = platform.system()
    if sysname == "Windows":
        tr = subprocess.list2cmdline(cmd)
        if len(tr) > 261:
            return False, "The command is too long for Task Scheduler; move DeezAI to a shorter folder path."
        return _run(["schtasks", "/Create", "/TN", TASK, "/SC", "ONLOGON", "/RL", "LIMITED", "/F", "/TR", tr])
    if sysname == "Darwin":
        path = _paths()["Darwin"]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        args = "".join(f"<string>{escape(a)}</string>" for a in cmd)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                     '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict>'
                     f"<key>Label</key><string>{LABEL}</string><key>ProgramArguments</key><array>{args}</array>"
                     "<key>RunAtLoad</key><true/><key>KeepAlive</key><true/><key>ProcessType</key><string>Background</string>"
                     "</dict></plist>\n")
        return _run(["launchctl", "load", "-w", path])
    if sysname == "Linux":
        if not shutil.which("systemctl"):
            return False, "systemd is not available here; start DeezAI from your desktop's autostart settings instead."
        path = _paths()["Linux"]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("[Unit]\nDescription=DeezAI awareness app\nAfter=network-online.target\n\n"
                     f"[Service]\nExecStart={shlex.join(cmd)}\nRestart=on-failure\nRestartSec=30\n"
                     "NoNewPrivileges=yes\nPrivateTmp=yes\n\n[Install]\nWantedBy=default.target\n")
        ok, msg = _run(["systemctl", "--user", "daemon-reload"])
        return _run(["systemctl", "--user", "enable", "--now", "deezai.service"]) if ok else (ok, msg)
    return False, f"Background service is not supported on {sysname}."


def uninstall():
    sysname = platform.system()
    if sysname == "Windows":
        return _run(["schtasks", "/Delete", "/TN", TASK, "/F"])
    if sysname == "Darwin":
        path = _paths()["Darwin"]
        ok, msg = _run(["launchctl", "unload", "-w", path])
        if os.path.exists(path):
            os.remove(path)
        return True, msg or "removed"
    if sysname == "Linux":
        _run(["systemctl", "--user", "disable", "--now", "deezai.service"])
        path = _paths()["Linux"]
        if os.path.exists(path):
            os.remove(path)
        _run(["systemctl", "--user", "daemon-reload"])
        return True, "removed"
    return False, f"Not supported on {sysname}."


def status():
    sysname = platform.system()
    if sysname == "Windows":
        ok, msg = _run(["schtasks", "/Query", "/TN", TASK])
        return "installed" if ok else "not installed"
    path = _paths().get(sysname)
    return "installed" if path and os.path.exists(path) else "not installed"
