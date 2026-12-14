# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#106: the Index's Units section and the Hardware lab's Power supplies section (phones, laptops, PCs, boards, PoE, safe fault-finding)."""
import json
import pathlib

from deezai import hwlab, infoindex, powerguide

WEB = pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web"
HW = (WEB / "hardware.html").read_text(encoding="utf-8")
IDX = (WEB / "index.html").read_text(encoding="utf-8")


def test_units_are_an_index_section():
    assert "{id: 'units',    name: 'Units'" in IDX and "pick: es => es.filter(e => e.kind === 'unit')" in IDX
    names = " ".join(u[0] for u in powerguide.UNITS)
    for unit in ("Volt", "Ampere", "Ohm", "Watt", "Coulomb", "Farad", "Joule", "Hertz", "Milliamp-hour", "Volt-ampere"):
        assert unit in names, unit
    for lab in (False, True):                                                   # general reference: shown even while the lab is locked
        assert sum(e["kind"] == "unit" for e in infoindex.build(lab=lab)["az"]) == len(powerguide.UNITS)


def test_the_formulas_are_right():
    f = {u[0]: u[5] for u in powerguide.UNITS}
    assert "V = I × R" in f["Volt"] and "P = V × I" in f["Watt"] and "20 V × 3 A = 60 W" in f["Watt"]
    assert "Wh = mAh × V ÷ 1000" in f["Milliamp-hour"] and "1 mAh = 3.6 C" in f["Milliamp-hour"]
    assert "E = ½ × C × V²" in f["Farad"]
    assert round(0.5 * 330e-6 * 400 ** 2) == 26                                  # the capacitor example in the Farad entry


def test_power_section_covers_every_part_the_owner_asked_for():
    assert '<section class="card" id="power"' in HW and '<a href="#power">' in HW
    p = hwlab.report()["power"]
    text = json.dumps(p)
    for must in ("28, 36 or 48 V", "240 W", "+12 V", "12V-2x6", "Raspberry Pi 5", "5.1 V, 5 A", "802.3af", "802.3bt", "Passive PoE", "vcgencmd get_throttled"):
        assert must in text, must


def test_fault_finding_is_safe():
    p = powerguide.report()
    assert "Never open one" in p["danger"] and "325-400 volts DC" in p["danger"]
    steps = " ".join(t + " " + x for t, x in p["fault"])
    assert steps.index("Stop if it's dangerous") < steps.index("green-wire")                # danger first
    assert "unplugged from the wall and disconnected from every part" in steps
    assert "Never open a mains PSU or charger" in steps and "Only ever measure the low-voltage plug end" in steps
    assert "open the case" not in steps.lower() and "discharge" not in steps.lower()           # no instructions to go inside
