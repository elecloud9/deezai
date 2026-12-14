# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#112: the SCADA and ladder logic tutorial: ladder rungs, the circuit, PLC makers, live traffic-light and tank demos."""
import ast
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import scada_tutorial as sc  # noqa: E402

from deezai import indexkinds  # noqa: E402

CODE = (ROOT / "deezai" / "web" / "tutorials.html").read_text(encoding="utf-8")
HW = (ROOT / "deezai" / "web" / "hardware.html").read_text(encoding="utf-8")
ITEMS = [b for s in sc.STEPS for b in s["body"]]


def test_page_holds_the_generated_steps_and_draws_the_new_items():
    data = json.loads(re.search(r'<script type="application/json" id="scadaData">(.*?)</script>', CODE, re.S).group(1))
    assert data == sc.STEPS and "<" not in re.search(r'id="scadaData">(.*?)</script>', CODE, re.S).group(1)
    assert "tutorial({data: 'scadaData', step: 'scStep', nav: 'scNav', section: 'scada', key: 'aiw-scada'" in CODE
    for case in ("case 'ladder'", "case 'circuit'", "case 'links'", "case 'demo'"):
        assert case in CODE
    assert {b[1] for b in ITEMS if b[0] == "demo"} == {"traffic", "tank"} and any(b[0] == "circuit" for b in ITEMS)


def test_ladder_rungs_use_known_elements():
    kinds = {"no", "nc", "cmp", "fb", "coil", "reset", "move"}
    for b in ITEMS:
        if b[0] == "ladder":
            for r in b[2]:
                els = [e for br in r.get("or", []) for e in br] + r.get("and", []) + [r["out"]]
                assert all(e[0] in kinds for e in els), r


def test_plc_programs_and_python_are_consistent():
    for name in ("Pump", "Valve", "StartCmd", "StopCmd", "ValveCmd", "SetpointRaw", "Starts", "StopOK", "Level", "HighAlarm"):
        assert name in sc.ST_TANK
    assert sc.ST_TANK.count("END_VAR") == 1 and sc.ST_TANK.strip().endswith("END_PROGRAM")
    assert "LIMIT(100, SetpointRaw, 900)" in sc.ST_TANK and "Valve := ValveCmd AND NOT Pump;" in sc.ST_TANK
    assert "\n    Time :" not in sc.ST_TRAFFIC and "StageTime : TIME;" in sc.ST_TRAFFIC               # TIME is a type name in IEC 61131-3
    assert "IF GreenA AND GreenB THEN Fault := TRUE; END_IF;" in sc.ST_TRAFFIC
    ast.parse(sc.PSM); ast.parse(sc.WATCH)
    assert 'psm.set_var("IX0.0", STOP_WIRE_OK)' in sc.PSM and "shell=True" not in sc.WATCH and 'cmd = ["tshark"' in sc.WATCH
    for tag, addr, *_ in sc.TAGS:                                                               # the tag list matches the program
        assert f"{tag} AT {addr}" in sc.ST_TANK, tag


def test_recognise_and_defend_lab_only():
    text = json.dumps(sc.STEPS)
    for ip in re.findall(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", text):
        assert ip.startswith("192.168.56."), ip
    for must in ("Never bridge these VMs", "Never send Modbus commands to equipment you don't own", "qualified electricians", "change both"):
        assert must in text, must
    links = [u for b in ITEMS if b[0] == "links" for _, u in b[2]]
    assert len(links) == 2 * len(sc.MAKERS) and all(u.startswith(("https://commons.wikimedia.org/", "https://en.wikipedia.org/")) for u in links)


def test_step_references_point_at_the_right_steps():
    n = {s["id"]: i for i, s in enumerate(sc.STEPS, 1)}
    assert n["sc-segment"] == 19 and n["sc-harden"] == 20 and n["sc-watch"] == 18 and n["sc-openplc"] == 9
    assert "(step 19)" in json.dumps(sc.STEPS) and "hash it in step 20" in json.dumps(sc.STEPS)


def test_hardware_lab_links_here_and_the_index_has_the_code():
    assert HW.count('href="/tutorials#scada"') >= 2
    c = [e for e in indexkinds.entries() if e["kind"] == "code" and e["url"] == "/tutorials#scada"]
    assert len(c) >= 8 and "Structured text (IEC 61131-3)" in {e["lang"] for e in c}
