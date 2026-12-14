# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#124: lists clear for good. Clearing files findings away (out of every box, still in the history, back at the review
date or if worse); every box sends findings to the page; For info clears even when its findings were crowded out; and
random (dynamic) ports are learned per program, so a program like Spotify can't refill Worth knowing forever."""
import os
import pathlib
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import deezai as aw  # noqa: E402
from deezai import acks, baseline, core, ui  # noqa: E402

DASH = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "dashboard.html").read_text(encoding="utf-8")


def test_every_box_empties_and_stays_empty(tmp_path, capsys):
    core.LOG_DIR = str(tmp_path)
    for i in range(230):
        core.add("baseline", "MEDIUM", f"New open port {55000 + i}/UDP (Spotify.exe)", "made up")
    for i in range(26):
        core.add("baseline", "LOW", f"Something normal {i}", "made up")
    s = ui._summary(aw)
    assert s["counts"]["For info"] == 26 and sum(f["level"] == "For info" for f in s["findings"]) == 26   # not crowded out
    for level in ("For info", "Worth knowing", "Acknowledged"):
        assert acks.clear_level(ui._todays_items(aw)[0], level, "tester")["ok"]
    assert ui._summary(aw)["counts"] == {"Needs a look": 0, "Worth knowing": 0, "For info": 0, "Acknowledged": 0}


def test_a_cleared_finding_comes_back_if_it_gets_worse_or_at_its_review_date(tmp_path, capsys):
    core.LOG_DIR = str(tmp_path)
    core.add("network", "MEDIUM", "Connection to an AI service", "made up")
    acks.clear_level(ui._todays_items(aw)[0], "Worth knowing", "tester")
    assert ui._summary(aw)["counts"]["Worth knowing"] == 0
    item = [{"section": "network", "title": "Connection to an AI service", "level": "Worth knowing"}]
    acks.apply(item, now=time.time() + 31 * 86400)
    assert "ack_due" in item[0] and "filed" not in item[0]                                # back at its review date
    worse = [{"section": "network", "title": "Connection to an AI service", "level": "Needs a look"}]
    acks.apply(worse)
    assert "ack_due" in worse[0]                                                          # back at once if it gets worse


def test_dynamic_ports_are_learned_per_program(tmp_path, capsys):
    core.LOG_DIR = str(tmp_path)
    b = baseline.load()
    b["started"] = time.time() - 8 * 86400                                               # past the learning week
    baseline.save(b)
    ports = [{"port": 55860 + i, "proto": "UDP", "program": "Spotify.exe", "exposed": True} for i in range(50)]
    ports.append({"port": 8080, "proto": "TCP", "program": "python.exe", "exposed": True})
    first = [u["title"] for u in baseline.observe(ports=ports)]
    assert first == ["Spotify.exe opened short-lived UDP ports (from 49152)", "New open port 8080/TCP (python.exe)"]
    assert baseline.observe(ports=[{"port": 61000, "proto": "UDP", "program": "Spotify.exe", "exposed": True}]) == []
    assert baseline.port_key({"port": 443, "proto": "TCP"}) == ("443/TCP", False)


def test_the_dialog_always_offers_clear():
    assert "clr.disabled = !(can > 0);" in DASH and "clr.onclick = go;" in DASH
    assert "Clear this list above clears every one." in DASH and "[head, out, none]" in DASH
    assert "Take back all ${total} acknowledgements?" not in DASH                           # clearing never refills another box
