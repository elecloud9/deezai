# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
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
    signin._FAILS[:] = [t - 400 for t in signin._FAILS]                                   # five minutes later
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
