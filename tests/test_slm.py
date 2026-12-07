# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deezai import appindex, slmguide  # noqa: E402


def test_specialists_are_well_formed_and_routed_by_page():
    assert slmguide.area_for("/ctf") == "security" and slmguide.area_for("/hardware") == "hardware" and slmguide.area_for("/") == "dashboard"
    assert slmguide.area_for("/something-new") == "dashboard"
    for area, sp in slmguide.SPECIALISTS.items():
        body = slmguide.create_body(area, "gemma3:1b")
        assert body["from"] == "gemma3:1b" and body["model"].startswith("deezai-") and body["parameters"]["temperature"] <= 0.3
        assert len(body["messages"]) == 2 * len(sp["examples"]) >= 12
        assert "Never invent" in body["system"]                               # the guard rail is built in
        assert slmguide.modelfile(area, "gemma3:1b").startswith("# DeezAI") and "FROM gemma3:1b" in slmguide.modelfile(area, "gemma3:1b")
        rows = [json.loads(x) for x in slmguide.dataset(area).splitlines()]
        assert rows and all([m["role"] for m in r["messages"]] == ["system", "user", "assistant"] for r in rows)
    refusals = [a for sp in slmguide.SPECIALISTS.values() for q, a in sp["examples"] if a.startswith("I can't help")]
    assert len(refusals) >= 2                                                 # examples teach saying no, not only answering


def test_guide_is_findable():
    assert appindex.search("how do I fine-tune a small model with lora", 1)[0]["url"] == "/hardware#slm"
