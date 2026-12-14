# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#91: records of holding-area decisions ("frozen by you") can be cleared from Worth knowing; waiting items cannot."""
import pathlib

import deezai as aw
from deezai import acks, core, ui

PAGE = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "dashboard.html").read_text(encoding="utf-8")


def test_frozen_by_you_records_can_be_cleared_from_worth_knowing(tmp_path):
    core.LOG_DIR = str(tmp_path)
    core.add("holding", "MEDIUM", "Holding area: example-agent frozen by you", "action=freeze pids=[] not=[]")
    core.add("network", "MEDIUM", "New device on your network: 192.168.56.20 (my-laptop)", "made-up")
    core.add("holding", "HIGH", "Unsafe AI moved to holding area: example-agent", "made-up")
    s = ui._summary(aw)
    assert s["counts"]["Worth knowing"] == 2
    items = [{"section": f["section"], "title": f["title"], "level": f["level"]} for f in s["findings"]]
    r = acks.acknowledge_many(items, "Cleared from the list", 30)
    assert r["done"] == 2 and [x["title"] for x in r["skipped"]] == ["Unsafe AI moved to holding area: example-agent"]
    s = ui._summary(aw)
    assert s["counts"]["Worth knowing"] == 0 and s["counts"]["Acknowledged"] == 2 and s["counts"]["Needs a look"] == 1
    waiting = [f for f in s["findings"] if f["title"].startswith("Unsafe AI")]
    assert waiting and waiting[0].get("decide_in_holding") is True


def test_the_dashboard_uses_the_same_rule():
    import inspect
    from deezai import acks
    assert 'not f.get("decide_in_holding")' in inspect.getsource(acks.clear_level)        # Clear this list now runs on the server (#120)
    assert "const waiting = items.filter(f => f.decide_in_holding).length;" in PAGE
    assert "pickedItems().filter(f => !f.decide_in_holding && f.level !== 'For info' && !f.ack)" in PAGE
    assert "f.section !== 'holding'" not in PAGE
