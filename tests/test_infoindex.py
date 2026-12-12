# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The Index: subjects by type of information, built only from DeezAI's own pages and guides (FR-215)."""
import json
import pathlib
import re

from deezai import infoindex

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "deezai" / "web" / "index.html").read_text(encoding="utf-8")


def test_every_subject_has_a_place_and_the_coordinates_make_a_grid():
    d = infoindex.build(lab=True)
    assert d["subjects"] and [t["id"] for t in d["types"]] == ["places", "links"]
    lats = [s["lat"] for s in d["subjects"]]
    assert lats == sorted(lats, reverse=True) and all(-90 < x < 90 for x in lats)        # latitude: one row per subject, top to bottom
    assert len({t["lon"] for t in d["types"]}) == len(d["types"])                        # longitude: one column per type
    for s in d["subjects"]:
        assert s["places"] and s["lab"] in ("dash", "sec", "hw")
        for w in s["words"]:
            assert w["query"] == f"Where is {w['word']}?" and w["url"].startswith("/")


def test_security_lab_is_left_out_until_it_is_unlocked():
    locked, unlocked = infoindex.build(lab=False), infoindex.build(lab=True)
    pages = lambda d: {s["page"] for s in d["subjects"]}
    assert not pages(locked) & {"/security", "/secmine", "/ctf"} and {"/security", "/ctf"} <= pages(unlocked)
    blob = json.dumps(locked)
    assert "ctf.html" not in blob and len(locked["subjects"]) < len(unlocked["subjects"])
    assert locked["types"][1]["count"] < unlocked["types"][1]["count"]                   # the Security lab's links stay hidden too


def test_links_are_web_addresses_with_titles_and_not_repeated():
    d = infoindex.build(lab=True)
    links = [l for s in d["subjects"] for l in s["links"]]
    assert len(links) > 50
    assert all(l["url"].startswith(("https://", "http://")) and l["title"] for l in links)
    assert len({l["url"] for l in links}) == len(links)


def test_nothing_from_the_computer_goes_into_the_index():
    src = (ROOT / "deezai" / "infoindex.py").read_text(encoding="utf-8")
    assert "LOG_DIR" not in src and "open(" not in src and "subprocess" not in src and "requests" not in src


def test_the_page_follows_the_page_rules():
    assert "__AIW_TOKEN__" in PAGE and "/api/infoindex" in PAGE and "/api/appsearch" in PAGE
    assert not re.search(r"\son(click|load|input|change)=", PAGE)                        # no inline handlers
    assert "<section id=" not in PAGE and 'class="card" id=' not in PAGE                  # these fold away in the shared page code
    assert "rel: 'noopener noreferrer'" in PAGE and "innerHTML" not in PAGE
    for sel in ('id="sphere"', 'id="wheelS"', 'id="wheelW"', 'id="qMore"', 'id="linkFind"'):
        assert sel in PAGE


def test_it_is_a_lab_with_its_own_colour_and_is_found_by_search():
    js = (ROOT / "deezai" / "web" / "common.js").read_text(encoding="utf-8")
    css = (ROOT / "deezai" / "web" / "common.css").read_text(encoding="utf-8")
    assert "{id: 'idx', name: 'Index', href: '/index'" in js and ".dz-idx{" in css
    ui = (ROOT / "deezai" / "ui.py").read_text(encoding="utf-8")
    assert '("/index", "index.html")' in ui and '"/api/infoindex"' in ui and "sec_ok" in ui.split('"/api/infoindex"', 1)[1][:200]
    from deezai import sitemap
    assert any(u == "/index" for _, u, *_ in sitemap.SITE)


def test_the_sphere_folds_into_a_chart_and_zooms_into_a_section():
    assert "Γ = (z − 1) / (z + 1)" in PAGE and "const q = a * a + b * b" in PAGE                 # one grid: flat chart and sphere, infinity at the top
    assert 'id="fold"' in PAGE and "setFold(fold > .5 ? 0 : 1)" in PAGE
    assert "const DELVE = 2.4" in PAGE and 'id="zoomOut"' in PAGE and "e.key === 'Escape' && zoom > 1.001" in PAGE
    assert "prefers-reduced-motion:reduce" in PAGE and "const REDUCED" in PAGE                    # no animation for people who ask for none
    assert "if (!svg.hasPointerCapture(e.pointerId)) svg.setPointerCapture" in PAGE               # a plain click must still reach the dot
    assert "svg.setPointerCapture(e.pointerId); });" not in PAGE.split("pointerdown", 1)[1][:200]
