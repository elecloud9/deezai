# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Calm desktop notifications: only "Needs a look", at most one every 10 minutes, never in quiet hours.

Uses what the system already has: Windows toast (PowerShell), macOS Notification Centre (osascript),
Linux notify-send. Finding text is passed as data (environment variables or argv), never built into a script.
"""
import os
import platform
import shutil
import subprocess
import threading
import time

from . import core

MIN_GAP = 600                 # seconds between notifications
QUIET = (22, 7)               # no notifications from 22:00 to 07:00
_last = {"t": 0.0, "held": 0}
_lock = threading.Lock()


def _quiet_now(hour=None):
    h = time.localtime().tm_hour if hour is None else hour
    start, end = QUIET
    return (h >= start or h < end) if start > end else (start <= h < end)


def _send(title, body):
    sysname = platform.system()
    title, body = title[:80], body[:200]
    try:
        if sysname == "Windows":
            ps = ("$t=$env:DZ_TITLE;$b=$env:DZ_BODY;"
                  "[Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime]|Out-Null;"
                  "$x=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02);"
                  "$n=$x.GetElementsByTagName('text');$n.Item(0).AppendChild($x.CreateTextNode($t))|Out-Null;"
                  "$n.Item(1).AppendChild($x.CreateTextNode($b))|Out-Null;"
                  "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('DeezAI').Show([Windows.UI.Notifications.ToastNotification]::new($x))")
            env = dict(os.environ, DZ_TITLE=title, DZ_BODY=body)
            subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env, timeout=15,
                           capture_output=True, check=False)
        elif sysname == "Darwin":
            script = 'on run argv\ndisplay notification (item 2 of argv) with title (item 1 of argv)\nend run'
            subprocess.run(["osascript", "-e", script, title, body], timeout=15, capture_output=True, check=False)
        elif shutil.which("notify-send"):
            subprocess.run(["notify-send", "--app-name=DeezAI", "--", title, body], timeout=15, capture_output=True, check=False)
        else:
            return False
        return True
    except (OSError, subprocess.TimeoutExpired):
        return False


def should_notify(finding, now=None, hour=None):
    """Decide (and record) whether this finding gets a notification. Pure apart from the rate-limit state."""
    if finding.get("risk") != "HIGH":
        return False
    from . import place
    if place.off("notices"):                    # airplane mode: quiet in class, the finding is still listed
        with _lock:
            _last["held"] += 1
        return False
    with _lock:
        now = time.time() if now is None else now
        if _quiet_now(hour) or now - _last["t"] < MIN_GAP:
            _last["held"] += 1
            return False
        _last["t"] = now
        return True


def on_finding(finding):
    if not should_notify(finding):
        return
    held = _last["held"]
    _last["held"] = 0
    body = finding.get("detail", "")[:160] + (f"  (+{held} more since the last notice)" if held else "")
    threading.Thread(target=_send, args=("DeezAI: " + finding.get("title", "Needs a look"), body), daemon=True).start()


def enable(quiet=None):
    global QUIET
    if quiet:
        QUIET = quiet
    core.ON_FINDING = on_finding


def test_notification():
    return _send("DeezAI notifications are on", "You'll only hear from DeezAI when something needs a look.")
