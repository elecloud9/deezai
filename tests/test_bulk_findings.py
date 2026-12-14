# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Acting on many findings at once: acknowledge, keep watching, check repeats. Test data is made up."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import deezai as aw  # noqa: E402
from deezai import acks, core, ui  # noqa: E402

PAGE = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "deezai", "web", "dashboard.html"),
            encoding="utf-8").read()


def _items(n=3, section="processes", level="Worth knowing"):
    return [{"section": section, "title": f"Example program {i}", "level": level} for i in range(n)]


def test_acknowledge_many_needs_one_reason_and_a_valid_date(tmp_path):
    core.LOG_DIR = str(tmp_path)
    assert not acks.acknowledge_many([], "my reason", 30)["ok"]                      # nothing selected
    assert not acks.acknowledge_many(_items(), "", 30)["ok"]                         # a reason is required, said once
    assert not acks.acknowledge_many(_items(), "my reason", 365)["ok"]               # only 7/30/90 days
    assert acks.load() == {}                                                        # nothing was written by those


def test_acknowledge_many_acks_each_and_skips_the_holding_area(tmp_path):
    core.LOG_DIR = str(tmp_path)
    items = _items(3) + [{"section": "holding", "title": "Unsafe AI moved to holding area: Example held item", "level": "Needs a look"}]
    r = acks.acknowledge_many(items, "These are my own tools", 30, by="tester")
    assert r["ok"] and r["done"] == 3
    assert [s["title"] for s in r["skipped"]] == ["Unsafe AI moved to holding area: Example held item"]               # holding has its own decisions
    assert len(acks.load()) == 3
    assert len([h for h in acks.history() if h["action"] == "acknowledged"]) == 3    # every one is in the history


def test_one_request_is_capped(tmp_path):
    core.LOG_DIR = str(tmp_path)
    r = acks.acknowledge_many(_items(acks.MAX_BULK + 50), "my reason", 7)
    assert r["done"] == acks.MAX_BULK


def test_watching_marks_findings_and_changes_no_counts(tmp_path):
    core.LOG_DIR = str(tmp_path)
    core.add("processes", "MEDIUM", "Example program 0", "example.exe")
    before = ui._summary(aw)["counts"]
    assert acks.watch(_items(2), True, "tester")["count"] == 2
    s = ui._summary(aw)
    f = next(x for x in s["findings"] if x["title"] == "Example program 0")
    assert f["watched"] and s["counts"] == before                                    # watching is a note, not an action
    assert acks.watch(_items(2), False)["count"] == 2 and acks.load_watch() == {}


def test_repeat_check_reads_the_log_and_explains(tmp_path):
    core.LOG_DIR = str(tmp_path)
    core.add("processes", "MEDIUM", "Example program 0", "example.exe")
    for _ in range(3):
        core.log_event({"time": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "risk": "MEDIUM", "section": "processes", "title": "Example program 1", "detail": "example.exe"})
    r = acks.repeat_stats(_items(2), 30)
    assert r["ok"] and len(r["stats"]) == 2
    by = {x["title"]: x for x in r["stats"]}
    assert by["Example program 1"]["times"] >= 3 and by["Example program 1"]["why"]
    assert r["stats"][0]["times"] >= r["stats"][-1]["times"]                         # most frequent first
    assert acks.repeat_stats([{"section": "x"}], 30)["stats"] == []                  # incomplete items are ignored


def test_viewers_may_only_check_repeats_and_nothing_else_changes():
    src = open(ui.__file__, encoding="utf-8").read()
    ok_line = next(line for line in src.splitlines() if "VIEWER_OK = {" in line)
    assert "/api/finding-repeats" in ok_line                                         # read-only
    assert "/api/ack-many" not in ok_line and "/api/finding-watch" not in ok_line     # these change notes


def test_page_has_the_selection_bar_and_the_log_is_safe():
    for needle in ("bulkbar", "/api/ack-many", "/api/finding-watch", "/api/finding-repeats", "Make a log", "Check repeats and why"):
        assert needle in PAGE
    assert "'\"' + t.replace" in PAGE or "replace(/\"/g" in PAGE                       # quotes escaped in the CSV
    assert "[=+" in PAGE                                                            # spreadsheet formulas are neutralised
    assert "fpick" in PAGE and "aria-label': 'Select: '" in PAGE                    # each tick-box has a label


def test_dashboard_scripts_parse():
    """A redeclared name once stopped the whole dashboard script, so every count showed 0. Skipped if Node is missing."""
    import re
    import shutil
    import subprocess
    import tempfile
    node = shutil.which("node")
    if not node:
        import pytest
        pytest.skip("Node is not installed")
    for i, js in enumerate(re.findall(r"<script[^>]*>(.*?)</script>", PAGE, re.S)):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, f"s{i}.js")
            open(p, "w", encoding="utf-8").write(js)
            r = subprocess.run([node, "--check", p], capture_output=True, text=True, timeout=60)
            assert r.returncode == 0, r.stderr[:400]
