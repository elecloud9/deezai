# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
import json
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deezai import cookies, core, perms  # noqa: E402


def _fake_chrome(root):
    d = os.path.join(root, "Default", "Network")
    os.makedirs(d)
    con = sqlite3.connect(os.path.join(d, "Cookies"))
    con.execute("create table cookies (host_key text, name text, value text, encrypted_value blob, expires_utc int, "
                "is_secure int, is_httponly int, samesite int, last_access_utc int)")
    far = (2_000_000_000 + 11644473600) * 1_000_000
    rows = [(".doubleclick.net", "IDE", "SECRET1", b"", far, 1, 1, 0, far), (".example.com", "_ga", "SECRET2", b"", far, 1, 0, 1, far),
            ("shop.example.com", "sessionid", "SECRET3", b"", 0, 1, 1, 1, far), ("example.com", "lang", "en", b"", far, 0, 0, 1, far),
            ("example.com", "widget", "x", b"", far, 1, 0, 1, far)]
    con.executemany("insert into cookies values (?,?,?,?,?,?,?,?,?)", rows)
    con.commit(); con.close()
    with open(os.path.join(root, "Default", "Preferences"), "w") as fh:
        json.dump({"profile": {"content_settings": {"exceptions": {"media_stream_camera": {"https://meet.example.com:443,*": {"setting": 1}},
                   "geolocation": {"https://maps.example.com:443,*": {"setting": 2}}}}}}, fh)


def test_cookies_sorted_without_values():
    root = tempfile.mkdtemp()
    _fake_chrome(root)
    cookies.CHROMIUM, cookies.FIREFOX = {"Chrome": root}, []
    r = cookies.report()
    b = r["browsers"][0]
    assert b["total"] == 5
    f = b["folders"]
    assert f["Tracking & advertising"]["count"] == 1 and f["Analytics"]["count"] == 1
    assert f["Sign-in & sessions"]["count"] == 1 and f["Consent & preferences"]["count"] == 1 and f["Other"]["count"] == 1
    assert "SECRET" not in json.dumps(r)
    sp = {(p["site"], p["what"], p["allowed"]) for p in r["site_permissions"]}
    assert ("https://meet.example.com", "Camera", True) in sp and ("https://maps.example.com", "Location", False) in sp


def test_permissions_log_tracks_standing():
    core.LOG_DIR = tempfile.mkdtemp()
    perms.log("router", True, "192.168.1.1")
    perms.log("network-scan", True, "192.168.1.0/24")
    perms.log("online", True); perms.log("online", False)
    perms.log("bogus", True)
    r = perms.report()
    assert r["count"] == 4
    assert [a["kind"] for a in r["active"]] == ["router"]
    assert r["log"][0]["kind"] == "online" and r["log"][0]["granted"] is False
