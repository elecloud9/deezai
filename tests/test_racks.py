# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#122: the Hardware lab's cabinets and racks guide."""
import json
import pathlib
import re

from deezai import appindex, hwlab, indexkinds, rackguide

WEB = pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web"
PAGE = (WEB / "hardware.html").read_text(encoding="utf-8")


def test_the_standard_sizes_are_right():
    text = json.dumps(rackguide.report())
    for fact in ("44.45 mm (1.75 inches)", "482.6 mm (19 inches)", "465.1 mm", "at least 450 mm", "EIA-310 and IEC 60297", "42U (about 2 m tall) or 47U (about 2.2 m)"):
        assert fact in text, fact


def test_the_example_cabinet_adds_up_and_every_kind_is_named():
    assert rackguide.check_example()                                            # every U from 1 to 42 used exactly once
    kinds = {u[3] for u in rackguide.EXAMPLE["units"]}
    assert kinds == set(rackguide.KINDS)                                         # a key names every colour: colour is never the only sign
    heavy = [u for u in rackguide.EXAMPLE["units"] if u[2].startswith("UPS")]
    assert all(u[0] <= 6 for u in heavy)                                         # the heaviest kit is at the bottom


def test_what_goes_in_covers_the_owners_list():
    names = " ".join(c[0] for c in rackguide.CONTENTS)
    for part in ("KVM switch", "Network switch", "Router and firewall", "Console server", "Serial device server", "Media converter",
                 "Radio units", "Satellite communications", "Server", "PDU", "UPS", "ATS", "Patch panel", "Blanking panel", "Time server"):
        assert part in names, part
    dual = json.dumps(rackguide.DUAL)
    assert "A and B" in dual and "1+1" in dual and "50%" in dual and "qualified electrician" in dual


def test_links_are_photos_and_reading_only():
    for u in re.findall(r"https?://[^\"' ]+", json.dumps(rackguide.report())):
        assert u.startswith(("https://commons.wikimedia.org/", "https://en.wikipedia.org/")), u     # no shops, no makers' sales pages
    assert "not recommended" in PAGE[PAGE.index('id="racks"'):PAGE.index('id="nodered"')]


def test_security_is_part_of_it():
    sec = json.dumps(rackguide.SECURITY)
    for w in ("management network", "never on the internet", "Default passwords", "4G modem", "Locked doors"):
        assert w in sec, w


def test_page_search_menu_and_index():
    assert '<section class="card" id="racks"' in PAGE and '<a href="#racks">Cabinets &amp; racks</a>' in PAGE
    js = PAGE[PAGE.index("const RK = D.racks;"):PAGE.index("})(RK.example);")]
    assert "innerHTML" not in js and "createElementNS(NS, tag)" in js
    assert hwlab.report()["racks"]["example"]["height"] == 42
    assert appindex.search("console server rack serial", 1)[0]["url"] == "/hardware#racks"
    assert "['Cabinets & racks', '/hardware#racks']" in (WEB / "common.js").read_text(encoding="utf-8")
    words = {e["term"] for e in indexkinds.entries() if e["kind"] == "glossary" and e["url"] == "/hardware#racks"}
    assert {"Rack unit (U)", "KVM switch", "Console server", "PDU (power distribution unit)", "A and B power feeds", "Satellite modem"} <= words
