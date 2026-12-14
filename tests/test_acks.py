# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import deezai as aw  # noqa: E402
from deezai import acks, core, ui  # noqa: E402

RECALL = "Windows Recall (screen capture AI)  (screen-capture)"


def test_acknowledged_finding_stays_visible_but_stops_needing_a_look(tmp_path):
    core.LOG_DIR = str(tmp_path)
    core.add("processes", "HIGH", RECALL, "AIXHost.exe")
    s = ui._summary(aw)
    assert s["counts"]["Needs a look"] == 1 and s["verdict"] == "HAVE A LOOK"

    assert not acks.acknowledge("processes", RECALL, "Needs a look", "", 30)["ok"]          # a reason is required
    assert not acks.acknowledge("processes", RECALL, "Needs a look", "my choice", 365)["ok"]  # only 7/30/90 days
    assert not acks.acknowledge("holding", "Unsafe AI moved to holding area: " + RECALL, "Needs a look", "my choice", 30)["ok"]   # waiting: decided there
    r = acks.acknowledge("processes", RECALL, "Needs a look", "Recall is my own choice", 30, by="tester")
    assert r["ok"] and r["ack"]["by"] == "tester"

    s = ui._summary(aw)
    f = next(x for x in s["findings"] if x["title"] == RECALL)
    assert f["ack"]["note"] == "Recall is my own choice"                  # still listed, with the reason
    assert s["counts"]["Needs a look"] == 0 and s["counts"]["Acknowledged"] == 1
    assert s["verdict"] != "HAVE A LOOK"

    later = time.time() + 31 * 86400                                      # review date passed: it counts again
    g = acks.apply([{"section": "processes", "title": RECALL, "level": "Needs a look"}], now=later)[0]
    assert "ack" not in g and "Review date" in g["ack_due"]["why"]

    acks.acknowledge("lan", "Something", "Worth knowing", "known printer", 7)
    h = acks.apply([{"section": "lan", "title": "Something", "level": "Needs a look"}])[0]
    assert "more serious" in h["ack_due"]["why"]                          # got worse: counts again

    assert acks.take_back("processes", RECALL, by="tester")["ok"]
    assert ui._summary(aw)["counts"]["Needs a look"] == 1
    actions = [x["action"] for x in acks.history()]
    assert actions[:2] == ["taken back", "acknowledged"] and len(actions) == 3   # every step kept
