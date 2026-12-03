# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deezai import core, ctf, sandbox, tally  # noqa: E402


def setup_module(_):
    core.LOG_DIR = tempfile.mkdtemp()


def test_inspect_finds_hidden_zip_and_flag():
    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20 + b"IEND\xaeB`\x82" + b"PK\x03\x04 flag{abc_123} tail"
    r = ctf.inspect(png, "x.png")
    assert r["kind"] == "PNG image"
    assert any(e["what"].startswith("ZIP") for e in r["embedded"])
    assert "flag{abc_123}" in r["flags"]
    assert r["after_end"] and r["after_end"] > 0


def test_notebook_save_and_delete():
    r = ctf.save_challenge({"name": "Warmup", "cat": "Crypto", "points": "50", "status": "Solved", "notes": "b64"})
    d = ctf.load()
    assert d["challenges"][0]["points"] == 50 and d["challenges"][0]["cat"] == "Crypto"
    ctf.save_challenge({"name": "x", "cat": "Bogus", "status": "Bogus"})
    assert ctf.load()["challenges"][1]["cat"] == "Misc"
    ctf.delete_challenge(r["id"])
    assert all(c["id"] != r["id"] for c in ctf.load()["challenges"])


def test_tally_counts_today():
    tally.bump("spots"); tally.bump("spots", 2); tally.bump("nonsense", 5)
    rows = {r["key"]: r["count"] for r in tally.today()["rows"]}
    assert rows["spots"] == 3 and "nonsense" not in rows


def test_sandbox_stage_is_read_only_and_flat():
    d = sandbox._stage({"../../etc/passwd": b"x", ".hidden": b"y"})
    names = sorted(os.listdir(d))
    assert names == ["hidden", "passwd"]
    if os.name != "nt":                                   # Windows has no read-only folders in this sense
        assert not os.access(d, os.W_OK) or os.geteuid() == 0
    sandbox._unstage(d)
    assert not os.path.exists(d)
