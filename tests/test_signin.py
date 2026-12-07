# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deezai import core, signin  # noqa: E402


def test_setup_login_lockout_change_and_reset():
    core.LOG_DIR = tempfile.mkdtemp()
    signin.SESSIONS.clear(); signin._FAILS.clear()
    assert not signin.is_set() and signin.login("tester", "482915")[0] is None
    assert not signin.setup("a b", "482915")[0] and not signin.setup("tester", "123")[0] and not signin.setup("tester", "111111")[0]
    assert signin.setup("tester", "482915")[0] and signin.is_set() and not signin.setup("other", "482915")[0]
    saved = json.load(open(os.path.join(core.LOG_DIR, "signin.json")))
    assert "482915" not in json.dumps(saved) and saved["kdf"].startswith("scrypt")       # only a hash is kept
    tok, _ = signin.login("Tester", "482915")                                             # username is not case-sensitive
    assert tok and signin.ok(tok) and not signin.ok("made-up") and not signin.ok("")
    signin.logout(tok)
    assert not signin.ok(tok)
    for _ in range(5):
        assert signin.login("tester", "000001")[0] is None
    tok, msg = signin.login("tester", "482915")                                           # right PIN, but paused
    assert tok is None and "Wait" in msg
    for k in signin._FAILS:                                                               # five minutes later
        signin._FAILS[k] = [t - 400 for t in signin._FAILS[k]]
    tok, _ = signin.login("tester", "482915")
    assert tok
    assert not signin.change("tester", "999999", "", "730194")[0]
    assert signin.change("tester", "482915", "", "730194")[0] and not signin.ok(tok)     # everyone signs in again
    assert signin.login("tester", "730194")[0] and signin.login("tester", "482915")[0] is None
    s = signin.new_session(); signin.SESSIONS[s]["seen"] = time.time() - 30 * 3600
    assert signin.ok(s, touch=False) is False                                             # 30 h with nothing open: ended
    s = signin.new_session(); t0 = time.time() - signin.IDLE + 60; signin.SESSIONS[s]["seen"] = t0
    assert signin.ok(s, touch=False) and signin.SESSIONS[s]["seen"] == t0                # the lock check never extends it
    assert signin.ok(s) and signin.SESSIONS[s]["seen"] > t0                               # an open dashboard does
    assert "Max-Age" not in signin.set_cookie("t")                                        # ends when the browser closes
    assert signin.cookie_from("a=1; deezai_s=xyz; b=2") == "xyz" and "HttpOnly" in signin.set_cookie("t") and "SameSite=Strict" in signin.set_cookie("t")
    signin.reset()
    assert not signin.is_set()


def test_accounts_roles_old_file_and_per_user_lockout():
    core.LOG_DIR = tempfile.mkdtemp()
    signin.SESSIONS.clear(); signin._FAILS.clear()
    # a sign-in file from before accounts existed is read as one owner
    salt = "ab" * 16
    json.dump({"user": "olduser", "salt": salt, "hash": signin._hash("olduser", "482915", salt)}, open(os.path.join(core.LOG_DIR, "signin.json"), "w"))
    tok, _ = signin.login("olduser", "482915")
    assert tok and signin.session(tok)["role"] == "owner" and signin.session(tok)["lab"]
    assert signin.add_account("bob", "730194", "user")[0] and signin.add_account("carol", "618273", "viewer", lab=True)[0]
    assert not signin.add_account("Bob", "555123", "user")[0] and not signin.add_account("x y", "555123")[0] and not signin.add_account("eve", "555123", "god")[0]
    acc = {a["user"]: a for a in signin.accounts()}
    assert acc["carol"]["role"] == "viewer" and not acc["carol"]["lab"] and "hash" not in acc["bob"]   # viewers never get the lab
    b = signin.login("bob", "730194")[0]
    assert signin.session(b) == {"user": "bob", "role": "user", "lab": False}
    assert signin.update_account("bob", lab=True)[0] and signin.session(b) is None                   # a change signs them out
    assert not signin.update_account("olduser", role="user")[0]                                      # never zero owners
    assert not signin.remove_account("olduser")[0] and signin.remove_account("carol")[0]
    for _ in range(5):                                                                             # someone guessing bob's PIN...
        signin.login("bob", "000001", addr="198.51.100.7")
    assert signin.login("bob", "730194", addr="192.0.2.1")[0] is None                               # ...pauses bob
    assert signin.login("olduser", "482915", addr="192.0.2.1")[0]                                   # but not everyone else
    assert signin.login("olduser", "482915", addr="198.51.100.7")[0] is None                        # and pauses that address
    signin.SECURE_COOKIE = True
    assert "Secure" in signin.set_cookie("t")
    signin.SECURE_COOKIE = False
    saved = json.load(open(os.path.join(core.LOG_DIR, "signin.json")))
    assert saved["version"] == 2 and all("730194" not in json.dumps(a) for a in saved["accounts"])
