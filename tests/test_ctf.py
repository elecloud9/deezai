# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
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


def test_download_menus_and_saved_links():
    g = ctf.guide()
    assert "isos" not in g and "vms" not in g          # moved to the VMs, containers & cloud page
    from deezai import vmcloud
    v = vmcloud.report()
    vms = [x for grp in v["hypervisors"] for x in grp["items"]]
    assert any("Kali" in x["name"] for x in v["isos"]) and any("VirtualBox" in x["name"] for x in vms)
    assert all(x["url"].startswith("https://") for x in v["isos"]) and all(u.startswith("https://") for x in vms for _, u in x["links"])
    assert ctf.save_link({"name": "x", "url": "http://example.com/a.iso"})["ok"] is False
    assert ctf.save_link({"name": "x", "url": "javascript:alert(1)"})["ok"] is False
    r = ctf.save_link({"name": "Kali mirror", "url": "https://cdimage.kali.org/current/", "kind": "ISO", "note": "sha256 ok"})
    assert r["ok"]
    links = ctf.load()["links"]
    assert len(links) == 1 and links[0]["kind"] == "ISO" and links[0]["name"] == "Kali mirror"
    assert ctf.save_link({"url": "https://example.com/vm.ova", "kind": "nonsense"})["ok"]
    assert {l["kind"] for l in ctf.load()["links"]} == {"ISO", "Other"} and any(l["name"] == "example.com" for l in ctf.load()["links"])
    ctf.delete_link(r["id"])
    assert [l["kind"] for l in ctf.load()["links"]] == ["Other"]


def test_tracked_ctfs_from_links_expire_unless_kept():
    import time as _t
    assert ctf.from_link("http://tryhackme.com/room/blue") is None
    aoc = ctf.from_link("https://tryhackme.com/adventofcyber")
    assert aoc["source"] == "TryHackMe" and aoc["start"].startswith("2026-12-01") and aoc["end"]
    room = ctf.from_link("https://tryhackme.com/room/blue")
    assert room["name"] == "TryHackMe room: Blue" and room["end"] == ""
    assert ctf.from_link("https://ctftime.org/event/2345")["ctftime_id"] == 2345
    assert ctf.track_link("https://tryhackme.com/room/blue")["ok"]
    assert ctf.track_link("https://tryhackme.com/room/blue")["ok"] and len(ctf.load()["tracked"]) == 1   # same link: no duplicate
    ctf.track({"name": "Ended", "url": "https://ended.example/", "end": "2026-01-01T00:00:00Z"})
    kept = ctf.track({"name": "Ended but kept", "url": "https://kept.example/", "end": "2026-01-01T00:00:00Z", "saved": True})
    ctf.track({"name": "Running", "url": "https://running.example/", "end": ctf._iso(_t.time() + 86400)})
    v = ctf.tracked_view()
    names = [r["name"] for r in v["tracked"]]
    assert v["removed"] == ["Ended"] and "Ended but kept" in names and "Running" in names and "TryHackMe room: Blue" in names
    ctf.untrack(kept["id"])
    assert "Ended but kept" not in [r["name"] for r in ctf.load()["tracked"]]
    old = ctf.core.ONLINE
    ctf.core.ONLINE = False
    try:
        assert ctf.upcoming()["ok"] is False
        assert ctf.set_auto(True, "beginner")["ok"] and ctf.auto_add(force=True)["added"] == []   # offline: never goes online
    finally:
        ctf.core.ONLINE = old
