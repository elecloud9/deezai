# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#110: Connectors and cables: a Hardware lab section and an Index section, with DeezAI's own drawings."""
import json
import pathlib

from deezai import connectors, hwlab, infoindex

WEB = pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web"
HW = (WEB / "hardware.html").read_text(encoding="utf-8")
IDX = (WEB / "index.html").read_text(encoding="utf-8")


def test_the_connectors_the_owner_named_are_there():
    names = " ".join(c[1] + " " + c[3] for c in connectors.CONNECTORS).lower()
    for must in ("rj45", "rj11", "d-sub", "serial", "kettle lead", "usb-c", "usb-a", "usb-b (printer cable)", "hdmi", "vga", "fibre", "sata", "xlr"):
        assert must in names, must
    assert len(connectors.CONNECTORS) >= 45 and len({c[0] for c in connectors.CONNECTORS}) == len(connectors.CONNECTORS)


def test_every_connector_is_complete_with_plug_and_socket_and_a_drawing():
    kinds = {"r", "f", "o", "d", "p", "q", "t"}
    for c in connectors.CONNECTORS:
        cid, name, group, also, use, plugs, rating, note, draw = c
        assert group in connectors.GROUPS and all((also, use, plugs, rating, note)), cid
        assert draw and all(p[0] in kinds for p in draw), cid
        assert "http" not in json.dumps(c)                                        # no links, no copied pictures


def test_a_hardware_lab_section_and_an_index_section():
    assert '<section class="card" id="connectors"' in HW and 'id="connFind"' in HW and "function drawConnector(" in HW
    assert len(hwlab.report()["connectors"]["items"]) == len(connectors.CONNECTORS)
    assert "{id: 'connectors', name: 'Connectors'" in IDX and "function drawConnector(" in IDX
    for lab in (False, True):
        assert sum(e["kind"] == "connector" for e in infoindex.build(lab=lab)["az"]) == len(connectors.CONNECTORS)


def test_safety_and_security_notes_where_they_matter():
    notes = {c[0]: c[7] for c in connectors.CONNECTORS}
    assert "BadUSB" in notes["usb-a"] and "DMA" in notes["thunderbolt"] and "console port" in notes["serial"]
    assert "never look into" in notes["fibre-lc"].lower() and "same rating" in notes["uk-plug"] and "C15/C16" in notes["c13"]


def test_photo_and_read_more_links_go_only_to_free_sources():
    """Owner, 14 Dec: links to photos and lists. Wikimedia Commons and Wikipedia only; nothing is fetched by DeezAI."""
    r = connectors.report()
    for x in r["items"]:
        assert x["photos"].startswith("https://commons.wikimedia.org/w/index.php?title=Special:MediaSearch&type=image&search=")
        assert x["read"].startswith("https://en.wikipedia.org/w/index.php?go=Go&search=")
    assert set(r["lists"]) == set(connectors.GROUPS) and all(u.startswith("https://en.wikipedia.org/") for u in r["lists"].values())
    assert "ext(x.photos, 'Photos ↗')" in HW and "ext(c.photos, 'Photos ↗')" in IDX
    src = (pathlib.Path(connectors.__file__)).read_text(encoding="utf-8")
    assert "urlopen" not in src and "requests" not in src
