# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#120: Clear this list clears the whole list, not only the 200 findings the dashboard is sent; long titles are found
again; Acknowledged gets a Clear that takes every acknowledgement back; the four boxes share the width evenly."""
import os
import pathlib
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import deezai as aw  # noqa: E402
from deezai import acks, core, ui  # noqa: E402

DASH = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "dashboard.html").read_text(encoding="utf-8")
LONG = "Connection to an AI service " + "with a very long name " * 20


def _many(tmp_path):
    core.LOG_DIR = str(tmp_path)
    for i in range(150):
        core.add("processes", "HIGH", f"Agent {i} opened a port", "made up")
    for i in range(120):
        core.add("network", "MEDIUM", f"Connection {i} to an AI service", "made up")
    core.add("network", "MEDIUM", LONG, "a title longer than the 300 characters an acknowledgement keeps")
    core.add("holding", "MEDIUM", "Unsafe AI moved to holding area: demo-agent", "still waiting for Freeze, Release or Keep")


def test_worth_knowing_clears_completely_even_past_the_first_200(tmp_path, capsys):
    _many(tmp_path)
    s = ui._summary(aw)
    assert len(s["findings"]) == 200 and s["counts"]["Worth knowing"] == 122          # 100 from each busy box: fewer than the boxes count
    r = acks.clear_level(ui._todays_items(aw)[0], "Worth knowing", "tester")
    assert r["ok"] and r["done"] == 121                                                 # all of them, the long title too
    c = ui._summary(aw)["counts"]
    assert c["Worth knowing"] == 1 and c["Acknowledged"] == 0                            # only the holding-area item is left; nothing piles up in Acknowledged (#124)
    assert c["Needs a look"] == 150                                                     # other lists untouched


def test_acknowledged_clears_away_and_does_not_refill_another_box(tmp_path, capsys):
    """#124: taking acknowledgements back sent them straight to Worth knowing, so no list could ever end up empty."""
    core.LOG_DIR = str(tmp_path)
    for i in range(30):
        core.add("network", "MEDIUM", f"Connection {i} to an AI service", "made up")
    acks.acknowledge_many([{"section": "network", "title": f"Connection {i} to an AI service", "level": "Worth knowing"} for i in range(30)], "expected on my lab", 30)
    assert ui._summary(aw)["counts"]["Acknowledged"] == 30
    r = acks.clear_level(ui._todays_items(aw)[0], "Acknowledged", "tester")
    assert r["ok"] and r["done"] == 30
    s = ui._summary(aw)
    assert s["counts"] == {"Needs a look": 0, "Worth knowing": 0, "For info": 0, "Acknowledged": 0} and s["cleared"] == 30
    assert any(h["action"].startswith("cleared away") for h in acks.history())          # in the history, where Take back still works

def test_a_long_title_is_found_again_after_acknowledging(tmp_path, capsys):
    core.LOG_DIR = str(tmp_path)
    core.add("network", "HIGH", LONG, "made up")
    assert acks.acknowledge("network", LONG, "Needs a look", "my own lab", 30)["ok"]
    assert ui._summary(aw)["counts"] == {"Needs a look": 0, "Worth knowing": 0, "For info": 0, "Acknowledged": 1}


def test_unknown_lists_are_refused_and_viewers_cannot_clear():
    assert not acks.clear_level([], "Everything")["ok"]
    assert "/api/clear-level" not in ui.__dict__.get("VIEWER_OK", set())
    src = (pathlib.Path(ui.__file__)).read_text(encoding="utf-8")
    ok = src[src.index("VIEWER_OK = {"):src.index("}", src.index("VIEWER_OK = {"))]
    assert "/api/clear-level" not in ok


def test_dashboard_clears_by_list_name_and_spreads_the_boxes():
    assert "post('/api/clear-level', {level: w})" in DASH
    assert "`Clear this list (${Math.max(can, 0)})`" in DASH and "clr.onclick = go;" in DASH
    assert '<div class="counts" role="group" aria-label="Today\'s findings by level">' in DASH
    assert "#verdictCard .counts{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))" in DASH
    assert "@container (max-width:540px){#verdictCard .counts{grid-template-columns:repeat(2,minmax(0,1fr))}}" in DASH
    assert "overflow-wrap:anywhere" not in DASH[DASH.index("#verdictCard .counts .count{"):][:200]   # words are never split
