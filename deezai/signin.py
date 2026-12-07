# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Sign-in for the dashboard: accounts with a username and a PIN (or password), and a role.

Roles: owner (everything, and manages accounts), user (everything except accounts), viewer (can look, cannot change
anything). The Security lab needs its own passcode on top, and only accounts allowed the lab may open it.
The first account is made on this computer (or with --add-account on a server) and is always an owner.
Only salted scrypt hashes are kept (signin.json in the DeezAI folder, readable by this user only).
A good sign-in gives a random session in a cookie that page scripts cannot read and other sites
cannot send (HttpOnly, SameSite=Strict). It stays signed in while the dashboard is open; it ends after
2 hours with nothing open, when the browser closes, on sign-out, or when DeezAI restarts.
Five wrong tries in five minutes pause sign-in for five minutes, and each wrong try is a finding.
The Security lab keeps its own passcode on top of this."""
import hashlib
import hmac
import json
import os
import secrets
import time

from . import core

COOKIE = "deezai_s"
IDLE = 2 * 3600            # signed out after 2 hours with no DeezAI page open or used
# No fixed limit beyond that: while the dashboard is open it keeps the sign-in alive, and every window
# opened from it shares it. The cookie lasts until the browser closes, and sessions end when DeezAI restarts.
LOCK_TRIES, LOCK_WINDOW, LOCK_FOR = 5, 300, 300
_N, _R, _P = 2 ** 15, 8, 1  # scrypt: about 0.1 s and 32 MB per try, so guessing a PIN offline is slow

SESSIONS = {}              # token -> {"seen": t, "user": name, "role": role}
_FAILS = {}                # "u:<name>" or "a:<address>" -> [times]
ROLES = ("owner", "user", "viewer")
MAX_ACCOUNTS = 200
MAX_SESSIONS = 300


def _path():
    return os.path.join(core.LOG_DIR or ".", "signin.json")


def _cfg():
    try:
        with open(_path(), encoding="utf-8") as fh:
            d = json.load(fh)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _accounts():
    """All accounts as dicts. A file from before accounts existed (one user) is read as that owner."""
    c = _cfg()
    if isinstance(c.get("accounts"), list):
        return [a for a in c["accounts"] if isinstance(a, dict) and a.get("hash") and a.get("salt") and a.get("user")]
    if c.get("hash") and c.get("salt"):
        return [{"user": c.get("user", ""), "salt": c["salt"], "hash": c["hash"], "role": "owner", "lab": True, "set": c.get("set", "")}]
    return []


def _save(accts):
    d = {"version": 2, "kdf": f"scrypt n={_N} r={_R} p={_P}", "accounts": accts}
    tmp = _path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh)
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, _path())


def _find(user, accts=None):
    u = (user or "").strip().lower()
    return next((a for a in (accts if accts is not None else _accounts()) if a["user"].lower() == u), None)


def is_set():
    return bool(_accounts())


def username():
    a = next((a for a in _accounts() if a.get("role") == "owner"), None)
    return a["user"] if a else ""


def accounts():
    """For the owner's account list: names, roles and dates, never hashes."""
    return [{"user": a["user"], "role": a.get("role", "user"), "lab": bool(a.get("lab")), "set": a.get("set", ""),
             "signed_in": any(s.get("user", "").lower() == a["user"].lower() for s in SESSIONS.values())} for a in _accounts()]


def _hash(user, pin, salt):
    return hashlib.scrypt(f"{user.strip().lower()}\0{pin}".encode(), salt=bytes.fromhex(salt), n=_N, r=_R, p=_P, maxmem=64 * 1024 * 1024, dklen=32).hex()


def _check_new(user, pin):
    user = (user or "").strip()
    if not 3 <= len(user) <= 40 or any(c.isspace() for c in user) or any(c in user for c in "<>\"'&;,"):
        return "Use a username of 3 to 40 characters, with no spaces or < > \" ' & ; ,"
    if not 6 <= len(pin or "") <= 128:
        return "Use a PIN or password of at least 6 characters."
    if pin.isdigit() and len(set(pin)) == 1 or pin in ("123456", "654321", "123123", "000000", "111111", "121212", "112233", "password", "qwerty"):
        return "That PIN is one of the first ones people guess. Choose another."
    return None


def _record(user, pin, role, lab):
    salt = secrets.token_hex(16)
    return {"user": user.strip(), "salt": salt, "hash": _hash(user, pin, salt), "role": role, "lab": bool(lab), "set": time.strftime("%Y-%m-%d %H:%M:%S")}


def setup(user, pin):
    """First account only (always an owner). Returns (ok, message)."""
    if is_set():
        return False, "A sign-in is already set. Sign in, then change it."
    err = _check_new(user, pin)
    if err:
        return False, err
    _save([_record(user, pin, "owner", True)])
    _log(True, "first dashboard account created (owner; stored as a salted scrypt hash)")
    return True, "Sign-in created."


def add_account(user, pin, role="user", lab=False):
    """Owner action, or --add-account on the DeezAI computer. Returns (ok, message)."""
    if role not in ROLES:
        return False, "Role must be owner, user or viewer."
    err = _check_new(user, pin)
    if err:
        return False, err
    accts = _accounts()
    if _find(user, accts):
        return False, "That username is taken."
    if len(accts) >= MAX_ACCOUNTS:
        return False, f"At most {MAX_ACCOUNTS} accounts."
    if not accts:
        role, lab = "owner", True                  # the very first account is always an owner
    accts.append(_record(user, pin, role, lab and role != "viewer"))
    _save(accts)
    _log(True, f"account added: {user.strip()} ({role})")
    return True, f"Account {user.strip()} added as {role}."


def update_account(user, role=None, lab=None, pin=None):
    """Owner action: change role, Security lab access, or set a new PIN (which signs that person out)."""
    accts = _accounts()
    a = _find(user, accts)
    if not a:
        return False, "No such account."
    if role is not None:
        if role not in ROLES:
            return False, "Role must be owner, user or viewer."
        if a.get("role") == "owner" and role != "owner" and sum(1 for x in accts if x.get("role") == "owner") <= 1:
            return False, "There must always be at least one owner."
        a["role"] = role
        if role == "viewer":
            a["lab"] = False
    if lab is not None:
        a["lab"] = bool(lab) and a.get("role") != "viewer"
    if pin is not None:
        err = _check_new(a["user"], pin)
        if err:
            return False, err
        a.update({k: v for k, v in _record(a["user"], pin, a.get("role", "user"), a.get("lab")).items() if k in ("salt", "hash", "set")})
    _save(accts)
    end_sessions(a["user"])
    _log(True, f"account changed: {a['user']}" + (f" role={role}" if role else "") + (f" lab={lab}" if lab is not None else "") + (" new PIN" if pin else ""))
    return True, f"{a['user']} updated. They sign in again."


def remove_account(user):
    accts = _accounts()
    a = _find(user, accts)
    if not a:
        return False, "No such account."
    if a.get("role") == "owner" and sum(1 for x in accts if x.get("role") == "owner") <= 1:
        return False, "You cannot remove the last owner."
    _save([x for x in accts if x is not a])
    end_sessions(a["user"])
    _log(False, f"account removed: {a['user']}")
    return True, f"{a['user']} removed."


def _fails(key):
    t = time.time()
    lst = [f for f in _FAILS.get(key, []) if t - f < LOCK_WINDOW + LOCK_FOR]
    _FAILS[key] = lst
    if len(_FAILS) > 5000:                         # keep memory bounded under a guessing storm
        for k in list(_FAILS)[:2500]:
            _FAILS.pop(k, None)
    return lst


def _locked(keys):
    t = time.time()
    worst = 0
    for k in keys:
        recent = [f for f in _fails(k) if t - f < LOCK_WINDOW]
        if len(recent) >= LOCK_TRIES:
            worst = max(worst, int(max(recent) + LOCK_FOR - t))
    return max(0, worst)


def login(user, pin, addr=""):
    """Returns (session token or None, message). Wrong tries pause that username and that address, not everyone."""
    keys = ["u:" + (user or "").strip().lower()[:60]] + (["a:" + addr] if addr else [])
    wait = _locked(keys)
    if wait > 0:
        return None, f"Too many wrong tries. Wait {max(1, wait // 60 + (1 if wait % 60 else 0))} minute(s)."
    accts = _accounts()
    if not accts:
        return None, "No sign-in set yet."
    a = _find(user, accts)
    # the same scrypt work happens for unknown names, so timing does not reveal which usernames exist
    good = hmac.compare_digest(_hash(user or "", pin or "", a["salt"] if a else "00" * 16), a["hash"] if a else "0" * 64) and a is not None
    if not good:
        for k in keys:
            _FAILS.setdefault(k, []).append(time.time())
        left = LOCK_TRIES - len([f for f in _fails(keys[0]) if time.time() - f < LOCK_WINDOW])
        try:
            core.add("security", "MEDIUM", "Wrong dashboard sign-in", "a wrong username or PIN was tried" + (f" from {addr}" if addr else ""))
        except Exception:
            pass
        return None, "That username and PIN do not match." + (f" {left} more tr{'y' if left == 1 else 'ies'} before a 5-minute pause." if 0 < left <= 3 else "")
    for k in keys:
        _FAILS.pop(k, None)
    return new_session(a["user"], a.get("role", "user")), "Signed in."


def new_session(user=None, role="owner"):
    _prune()
    tok = secrets.token_urlsafe(32)
    if user is None:
        user = username()
    SESSIONS[tok] = {"seen": time.time(), "user": user, "role": role}
    return tok


def _prune():
    t = time.time()
    for k in [k for k, v in SESSIONS.items() if t - v["seen"] > IDLE]:
        SESSIONS.pop(k, None)
    while len(SESSIONS) > MAX_SESSIONS:
        SESSIONS.pop(next(iter(SESSIONS)))


def ok(tok, touch=True):
    """touch=False only looks (the open windows' lock check must not keep a session alive)."""
    return session(tok, touch) is not None


def session(tok, touch=True):
    """The signed-in account for a token: {"user", "role", "lab"} or None."""
    _prune()
    s = SESSIONS.get(tok or "")
    if not s:
        return None
    if touch:
        s["seen"] = time.time()
    a = _find(s.get("user", ""))
    if not a:                                      # account removed meanwhile
        SESSIONS.pop(tok, None)
        return None
    return {"user": a["user"], "role": a.get("role", "user"), "lab": bool(a.get("lab"))}


def end_sessions(user):
    u = (user or "").lower()
    for k in [k for k, v in SESSIONS.items() if v.get("user", "").lower() == u]:
        SESSIONS.pop(k, None)


def logout(tok):
    SESSIONS.pop(tok or "", None)
    _lock_security_lab()


def _lock_security_lab():
    """Signing out of the dashboard locks the Security lab too."""
    try:
        from . import security
        security.SEC_SESSIONS.clear()
    except Exception:
        pass


def change(user, pin, new_user, new_pin):
    """Change your own username and PIN (needs the current ones)."""
    accts = _accounts()
    a = _find(user, accts)
    if not a or not hmac.compare_digest(_hash(user or "", pin or "", a["salt"]), a["hash"]):
        _FAILS.setdefault("u:" + (user or "").strip().lower()[:60], []).append(time.time())
        return False, "The current username and PIN do not match."
    new_user = (new_user or user).strip()
    err = _check_new(new_user, new_pin)
    if err:
        return False, err
    if new_user.lower() != a["user"].lower() and _find(new_user, accts):
        return False, "That username is taken."
    old = a["user"]
    a.update(_record(new_user, new_pin, a.get("role", "user"), a.get("lab")))
    _save(accts)
    end_sessions(old)
    _lock_security_lab()
    _log(True, f"dashboard sign-in changed for {old}")
    return True, "Changed. Sign in with the new details."


def reset():
    """From the command line on this computer only: forget every account (the next visit sets a new owner)."""
    try:
        os.remove(_path())
    except OSError:
        pass
    SESSIONS.clear()
    _log(False, "dashboard sign-in removed from the command line")


def cookie_from(header):
    for part in (header or "").split(";"):
        k, _, v = part.strip().partition("=")
        if k == COOKIE:
            return v
    return ""


SECURE_COOKIE = False      # set when DeezAI is served over HTTPS (--public-url https://...)


def set_cookie(tok):
    return f"{COOKIE}={tok}; Path=/; HttpOnly; SameSite=Strict" + ("; Secure" if SECURE_COOKIE else "")   # no Max-Age: gone when the browser closes


def clear_cookie():
    return f"{COOKIE}=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0" + ("; Secure" if SECURE_COOKIE else "")


def _log(on, note):
    try:
        from . import perms
        perms.log("dashboard-sign-in", on, "", note)
    except Exception:
        pass
