# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Browser cookies and site permissions, sorted into folders. Read-only, metadata only.

Reads each browser's own cookie database in read-only mode and takes ONLY: site, cookie name,
expiry, last used, Secure/HttpOnly/SameSite flags. Cookie values are never read (the SQL never
selects them). Nothing is changed or deleted: clearing is done by the person in the browser.
Site permissions (camera, microphone, location, notifications...) come from the browser's own
settings files, again read-only.
"""
import glob
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time

HOME = os.path.expanduser("~")
LOCAL = os.environ.get("LOCALAPPDATA", "")
ROAMING = os.environ.get("APPDATA", "")

if sys.platform == "win32":
    CHROMIUM = {"Chrome": os.path.join(LOCAL, "Google", "Chrome", "User Data"),
                "Edge": os.path.join(LOCAL, "Microsoft", "Edge", "User Data"),
                "Brave": os.path.join(LOCAL, "BraveSoftware", "Brave-Browser", "User Data"),
                "Vivaldi": os.path.join(LOCAL, "Vivaldi", "User Data"),
                "Opera": os.path.join(ROAMING, "Opera Software", "Opera Stable")}
    FIREFOX = [os.path.join(ROAMING, "Mozilla", "Firefox", "Profiles")]
elif sys.platform == "darwin":
    SUP = os.path.join(HOME, "Library", "Application Support")
    CHROMIUM = {"Chrome": os.path.join(SUP, "Google", "Chrome"), "Edge": os.path.join(SUP, "Microsoft Edge"),
                "Brave": os.path.join(SUP, "BraveSoftware", "Brave-Browser"), "Vivaldi": os.path.join(SUP, "Vivaldi"),
                "Opera": os.path.join(SUP, "com.operasoftware.Opera")}
    FIREFOX = [os.path.join(SUP, "Firefox", "Profiles")]
else:
    CFG = os.path.join(HOME, ".config")
    CHROMIUM = {"Chrome": os.path.join(CFG, "google-chrome"), "Chromium": os.path.join(CFG, "chromium"),
                "Edge": os.path.join(CFG, "microsoft-edge"), "Brave": os.path.join(CFG, "BraveSoftware", "Brave-Browser"),
                "Vivaldi": os.path.join(CFG, "vivaldi"), "Opera": os.path.join(CFG, "opera"),
                "Chromium (snap)": os.path.join(HOME, "snap", "chromium", "common", "chromium")}
    FIREFOX = [os.path.join(HOME, ".mozilla", "firefox"), os.path.join(HOME, "snap", "firefox", "common", ".mozilla", "firefox"),
               os.path.join(HOME, ".var", "app", "org.mozilla.firefox", ".mozilla", "firefox")]

FOLDERS = ["Tracking & advertising", "Analytics", "Sign-in & sessions", "Consent & preferences", "Other"]
AD_DOMAINS = ("doubleclick.net", "googlesyndication.com", "googleadservices.com", "adnxs.com", "criteo.com", "criteo.net",
              "taboola.com", "outbrain.com", "scorecardresearch.com", "quantserve.com", "amazon-adsystem.com", "adsrvr.org",
              "pubmatic.com", "rubiconproject.com", "openx.net", "casalemedia.com", "bidswitch.net", "demdex.net",
              "everesttech.net", "rlcdn.com", "agkn.com", "mathtag.com", "yieldmo.com", "sharethrough.com", "tapad.com",
              "smartadserver.com", "teads.tv", "media.net", "adform.net", "3lift.com", "facebook.com", "facebook.net",
              "ads-twitter.com", "ads.linkedin.com", "bat.bing.com", "tiktok.com", "snapchat.com", "pinterest.com",
              "yahoo.com", "contextweb.com", "zemanta.com", "lijit.com", "sonobi.com", "gumgum.com", "id5-sync.com")
AN_DOMAINS = ("google-analytics.com", "hotjar.com", "hotjar.io", "mixpanel.com", "segment.io", "segment.com", "amplitude.com",
              "clarity.ms", "newrelic.com", "nr-data.net", "fullstory.com", "heap.io", "matomo", "chartbeat.com", "optimizely.com",
              "quantcount.com", "kissmetrics", "statcounter.com", "mouseflow.com", "crazyegg.com")
AD_NAMES = ("_fbp", "_fbc", "fr", "IDE", "test_cookie", "MUID", "_uetsid", "_uetvid", "_gcl_", "_ttp", "_pin_unauth", "li_sugr",
            "bcookie", "lidc", "personalization_id", "guest_id", "anj", "uuid2", "_tt_", "tuuid", "cto_", "__gads", "__gpi", "DSID")
AN_NAMES = ("_ga", "_gid", "_gat", "__utm", "_hj", "_clck", "_clsk", "ajs_", "amplitude_id", "mp_", "_pk_", "_sp_id", "_dc_gtm")
SESS_HINTS = ("sess", "sid", "auth", "token", "login", "csrf", "xsrf", "jwt", "__host-", "__secure-", "remember", "user_id", "account")
PREF_HINTS = ("consent", "optanon", "cookieyes", "cookielawinfo", "euconsent", "cmp", "gdpr", "lang", "locale", "theme",
              "currency", "country", "timezone", "pref", "settings", "dark")

PERM_TYPES = {  # Chromium content-settings key / Firefox type -> plain words
    "media_stream_camera": "Camera", "camera": "Camera", "media_stream_mic": "Microphone", "microphone": "Microphone",
    "geolocation": "Location", "notifications": "Notifications", "desktop-notification": "Notifications",
    "clipboard": "Clipboard", "clipboard-read": "Clipboard", "midi_sysex": "MIDI devices", "usb_chooser_data": "USB devices",
    "serial_chooser_data": "Serial ports", "hid_chooser_data": "HID devices", "bluetooth_chooser_data": "Bluetooth devices",
    "file_system_write_guard": "Edit files", "window_placement": "Window placement", "idle_detection": "Idle detection",
    "screen-wake-lock": "Keep screen on", "persistent-storage": "Persistent storage", "popups": "Pop-ups",
    "automatic_downloads": "Several downloads", "sensors": "Motion sensors", "xr": "VR / AR", "local-network-access": "Local network",
    "storage-access": "Third-party cookies for this site",
}
LONG = 395 * 86400        # about 13 months: the usual ceiling regulators expect


def _ends(host, doms):
    h = host.lstrip(".").lower()
    return any(h == d or h.endswith("." + d) or (("." not in d) and d in h) for d in doms)


def classify(host, name):
    n = name.lower()
    if _ends(host, AD_DOMAINS) or any(name == x or name.startswith(x) for x in AD_NAMES if len(x) > 2) or name in AD_NAMES:
        return FOLDERS[0]
    if _ends(host, AN_DOMAINS) or any(n.startswith(x.lower()) for x in AN_NAMES):
        return FOLDERS[1]
    if any(h in n for h in SESS_HINTS):
        return FOLDERS[2]
    if any(h in n for h in PREF_HINTS):
        return FOLDERS[3]
    return FOLDERS[4]


def _open_ro(path):
    """Open a browser database read-only. Browsers lock it while running, so try immutable mode, then a copy."""
    uri = "file:" + path.replace("\\", "/").replace("?", "%3f").replace("#", "%23")
    try:
        con = sqlite3.connect(uri + "?mode=ro&immutable=1", uri=True, timeout=2)
        con.execute("select 1 from sqlite_master limit 1")
        return con, None
    except sqlite3.Error:
        pass
    tmp = tempfile.mkdtemp(prefix="deezai-ck-")
    try:
        dst = os.path.join(tmp, "db")
        shutil.copyfile(path, dst)
        con = sqlite3.connect("file:" + dst.replace("\\", "/") + "?mode=ro", uri=True, timeout=2)
        con.execute("select 1 from sqlite_master limit 1")
        return con, tmp
    except (OSError, sqlite3.Error):
        shutil.rmtree(tmp, ignore_errors=True)
        return None, None


def _profiles():
    out = []
    for browser, root in CHROMIUM.items():
        if not root or not os.path.isdir(root):
            continue
        dirs = [root] if browser == "Opera" else [d for d in glob.glob(os.path.join(root, "*")) if os.path.isdir(d)]
        for d in dirs:
            ck = next((p for p in (os.path.join(d, "Network", "Cookies"), os.path.join(d, "Cookies")) if os.path.isfile(p)), None)
            pref = os.path.join(d, "Preferences")
            if ck or os.path.isfile(pref):
                out.append({"browser": browser, "profile": os.path.basename(d), "kind": "chromium", "cookies": ck,
                            "prefs": pref if os.path.isfile(pref) else None})
    for root in FIREFOX:
        for d in glob.glob(os.path.join(root, "*")):
            ck = os.path.join(d, "cookies.sqlite")
            if os.path.isfile(ck):
                pm = os.path.join(d, "permissions.sqlite")
                out.append({"browser": "Firefox", "profile": os.path.basename(d).split(".", 1)[-1], "kind": "firefox",
                            "cookies": ck, "prefs": pm if os.path.isfile(pm) else None})
    return out


def _chromium_time(us):
    """Chromium stores microseconds since 1601-01-01."""
    return (int(us) / 1_000_000 - 11644473600) if us else 0


def _rows(p):
    con, tmp = _open_ro(p["cookies"])
    if con is None:
        return None
    return _iter(p, con, tmp)


def _iter(p, con, tmp):
    try:
        if p["kind"] == "chromium":
            cols = {r[1] for r in con.execute("pragma table_info(cookies)")}
            last = "last_access_utc" if "last_access_utc" in cols else "0"
            q = f"select host_key, name, expires_utc, is_secure, is_httponly, samesite, {last} from cookies"  # nosec B608 - {last} is one of two fixed names
            for host, name, exp, sec, ho, ss, la in con.execute(q):        # value / encrypted_value are never selected
                yield host, name, _chromium_time(exp), bool(sec), bool(ho), {-1: "unset", 0: "None", 1: "Lax", 2: "Strict"}.get(ss, "?"), _chromium_time(la)
        else:
            q = "select host, name, expiry, isSecure, isHttpOnly, sameSite, lastAccessed from moz_cookies"
            for host, name, exp, sec, ho, ss, la in con.execute(q):        # value is never selected
                exp = int(exp or 0)
                if exp > 10 ** 11:          # some versions store milliseconds
                    exp //= 1000
                yield host, name, exp, bool(sec), bool(ho), {0: "None", 1: "Lax", 2: "Strict", 256: "unset"}.get(ss, "?"), (la or 0) / 1_000_000
    finally:
        con.close()
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def _site_perms(p):
    out = []
    if not p.get("prefs"):
        return out
    try:
        if p["kind"] == "chromium":
            with open(p["prefs"], encoding="utf-8") as fh:
                ex = json.load(fh).get("profile", {}).get("content_settings", {}).get("exceptions", {})
            for key, sites in ex.items():
                what = PERM_TYPES.get(key)
                if not what or not isinstance(sites, dict):
                    continue
                for pattern, v in sites.items():
                    setting = v.get("setting") if isinstance(v, dict) else None
                    if key.endswith("_chooser_data") and isinstance(v, dict) and v.get("setting") is None:
                        setting = 1                                           # a chosen device counts as allowed
                    if setting in (1, 2):
                        site = pattern.split(",")[0].replace(":443", "")
                        out.append({"site": site, "what": what, "allowed": setting == 1,
                                    "since": time.strftime("%Y-%m-%d", time.gmtime(_chromium_time(int(v.get("last_modified", 0) or 0))))
                                    if isinstance(v, dict) and v.get("last_modified") else ""})
        else:
            con, tmp = _open_ro(p["prefs"])
            if con is None:
                return out
            try:
                for origin, typ, perm, mod in con.execute("select origin, type, permission, modificationTime from moz_perms"):
                    what = PERM_TYPES.get(typ)
                    if what and perm in (1, 2):
                        out.append({"site": origin, "what": what, "allowed": perm == 1,
                                    "since": time.strftime("%Y-%m-%d", time.gmtime((mod or 0) / 1000)) if mod else ""})
            finally:
                con.close()
                if tmp:
                    shutil.rmtree(tmp, ignore_errors=True)
    except (OSError, ValueError, sqlite3.Error, AttributeError):
        pass
    return out


def app_permissions():
    """Windows only: which apps were allowed camera, microphone or location, and when last used (registry, read-only)."""
    if sys.platform != "win32":
        return []
    import winreg
    out = []
    base = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore"
    for cap, what in (("webcam", "Camera"), ("microphone", "Microphone"), ("location", "Location")):
        for sub in ("", "NonPackaged"):
            try:
                k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, base + "\\" + cap + ("\\" + sub if sub else ""))
            except OSError:
                continue
            i = 0
            while True:
                try:
                    name = winreg.EnumKey(k, i)
                except OSError:
                    break
                i += 1
                if name == "NonPackaged":
                    continue
                try:
                    with winreg.OpenKey(k, name) as ak:
                        val = winreg.QueryValueEx(ak, "Value")[0]
                        try:
                            ft = winreg.QueryValueEx(ak, "LastUsedTimeStop")[0]
                        except OSError:
                            ft = 0
                except OSError:
                    continue
                used = time.strftime("%Y-%m-%d %H:%M", time.localtime(ft / 10_000_000 - 11644473600)) if ft else ""
                app = name.replace("#", "\\").split("\\")[-1] if sub else name.split("_")[0]
                out.append({"app": app[:120], "what": what, "allowed": val == "Allow", "last_used": used})
            winreg.CloseKey(k)
    out.sort(key=lambda r: r["last_used"], reverse=True)
    return out[:300]


def report():
    now = time.time()
    browsers, perms = [], []
    for p in _profiles():
        label = f"{p['browser']} · {p['profile']}"
        entry = {"label": label, "browser": p["browser"], "folders": {f: {} for f in FOLDERS}, "total": 0, "error": None,
                 "third": 0, "long": 0, "insecure": 0}
        rows = _rows(p) if p.get("cookies") else iter(())
        if rows is None:
            entry["error"] = "Could not open the cookie list (the browser may be holding it). Close the browser and try again."
        else:
            try:
                for host, name, exp, sec, ho, ss, la in rows:
                    site = host.lstrip(".").lower()
                    f = classify(site, name)
                    s = entry["folders"][f].setdefault(site, {"site": site, "count": 0, "names": [], "longest": 0, "last": 0, "flags": set()})
                    s["count"] += 1
                    if len(s["names"]) < 60:
                        s["names"].append({"name": name[:80], "expires": time.strftime("%Y-%m-%d", time.gmtime(exp)) if exp > 0 else "when the browser closes",
                                           "secure": sec, "httponly": ho, "samesite": ss})
                    s["longest"] = max(s["longest"], exp)
                    s["last"] = max(s["last"], la)
                    if exp and exp - now > LONG:
                        s["flags"].add("lasts over 13 months")
                        entry["long"] += 1
                    if not sec:
                        s["flags"].add("not Secure-only")
                        entry["insecure"] += 1
                    if ss == "None":
                        entry["third"] += 1
                    entry["total"] += 1
            except sqlite3.Error as e:
                entry["error"] = f"Could not read the cookie list: {e}"
        for f in FOLDERS:
            sites = sorted(entry["folders"][f].values(), key=lambda s: (-s["count"], s["site"]))
            for s in sites:
                s["flags"] = sorted(s["flags"])
                s["longest"] = time.strftime("%Y-%m-%d", time.gmtime(s["longest"])) if s["longest"] > 0 else "session"
                s["last"] = time.strftime("%Y-%m-%d", time.gmtime(s["last"])) if s["last"] > 0 else ""
            entry["folders"][f] = {"count": sum(s["count"] for s in sites), "sites": sites[:300], "site_count": len(sites)}
        browsers.append(entry)
        for sp in _site_perms(p):
            sp["browser"] = label
            perms.append(sp)
    perms.sort(key=lambda x: (not x["allowed"], x["what"], x["site"]))
    return {"browsers": browsers, "site_permissions": perms, "app_permissions": app_permissions(), "folders": FOLDERS, "checked": time.strftime("%Y-%m-%d %H:%M"),
            "how_to_clear": {"Chrome": "chrome://settings/cookies", "Edge": "edge://settings/privacy/cookies",
                             "Brave": "brave://settings/cookies", "Firefox": "about:preferences#privacy"}}
