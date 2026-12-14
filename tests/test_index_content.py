# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#90: the Index's Glossary, Diagrams, Code snippets and Examples are filled from DeezAI's own pages and guides."""
import collections
import pathlib
import re

from deezai import diagramguides, indexkinds, infoindex, sitemap

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "deezai" / "web"
PAGE = (WEB / "index.html").read_text(encoding="utf-8")
FILES = {"/": "dashboard", "/lab": "lab", "/stats": "stats", "/crypto": "crypto", "/hardware": "hardware", "/cloud": "cloud",
         "/trust": "trust", "/index": "index", "/code": "code", "/tutorials": "tutorials", "/notes": "notes", "/reading": "reading", "/router": "router",
         "/hosting": "hosting", "/security": "security", "/secmine": "secmine", "/ctf": "ctf"}


def test_every_section_has_entries():
    c = collections.Counter(e["kind"] for e in infoindex.build(lab=True)["az"])
    assert c["glossary"] >= 120 and c["code"] >= 120 and c["diagram"] >= 25 and c["example"] >= 20


def test_bash_counts_as_code():
    code = [e for e in indexkinds.entries() if e["kind"] == "code"]
    assert sum(e["url"] == "/tutorials#bash" for e in code) >= 30                     # every Bash tutorial block
    assert any(e["code"].startswith("mkdir -p ~/scripts") for e in code)
    assert any(e["url"] == "/tutorials#orgadmin" and e["code"].startswith("sudo manage_org.sh") for e in code)
    assert len({" ".join(e["code"].split()) for e in code}) == len(code)         # no snippet twice


def test_links_point_at_real_places():
    """Every entry opens a page DeezAI has, at a section that exists on it (or one the sitemap names)."""
    named = {u for _t, u, *_ in sitemap.SITE}
    for e in indexkinds.entries() + diagramguides.entries():
        page, _, anchor = e["url"].partition("#")
        assert page in FILES, e
        if anchor and e["url"] not in named:
            html = (WEB / (FILES[page] + ".html")).read_text(encoding="utf-8")
            assert f'id="{anchor}"' in html or f'id="p-{anchor}"' in html or f"id: '{anchor}'" in html, e["url"]   # the CTF corner's tabs are p-<name>


def test_security_lab_code_stays_hidden_while_locked():
    locked = infoindex.build(lab=False)["az"]
    assert not any(e["kind"] in ("code", "example", "place", "link") and e["url"].split("#")[0] in ("/security", "/secmine", "/ctf") for e in locked)
    assert any(e["kind"] == "glossary" and e["url"].startswith("/ctf") for e in locked)   # general meanings stay


def test_policy_link_dont_copy():
    """Free online help: the Index links, it does not copy. Its own words are short, and it stores no other site's text."""
    for t, meaning, _u in indexkinds.GLOSSARY:
        assert len(meaning) <= 160 and "://" not in meaning, t
    for e in infoindex.build(lab=True)["az"]:
        if e["kind"] == "link":
            assert "what" not in e and "code" not in e
    src = (ROOT / "deezai" / "indexkinds.py").read_text(encoding="utf-8") + (ROOT / "deezai" / "diagramguides.py").read_text(encoding="utf-8")
    assert "import requests" not in src and "urlopen" not in src and "subprocess" not in src and "LOG_DIR" not in src


def test_only_own_pages_are_read():
    assert indexkinds._page("../../etc/passwd") == "" and indexkinds._page("notapage") == ""
    assert indexkinds._page("code").lower().startswith("<!doctype html>")


def test_made_up_data_only():
    """AGENTS.md: examples use made-up names and addresses."""
    text = repr(diagramguides.GUIDES)
    for ip in re.findall(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", text):
        assert ip.startswith("192.168.56."), ip


def test_diagram_guides_cover_visual_modelling():
    terms = " ".join(g["term"] for g in diagramguides.GUIDES)
    for kind in ("Class diagram", "Object diagram", "Use case", "Activity", "Sequence", "State", "Component", "Deployment",
                 "Flowchart", "Entity-relationship", "Data-flow", "Attack tree", "Network"):
        assert kind in terms, kind
    for g in diagramguides.entries():
        gd = g["guide"]
        assert gd["parts"] and gd["use"] and gd["drawio"].startswith("https://") and "Arrange > Insert > Mermaid" in gd["how"]
        assert gd["group"] in ("Visual modelling (UML)", "Design analysis", "Security design analysis")
        d = gd["draw"]
        if d["type"] == "boxes":
            ids = {n["id"] for row in d["rows"] for n in row}
            assert all(a in ids and b in ids for a, b, *_ in d["edges"]), g["term"]
        else:
            assert all(a in d["actors"] and b in d["actors"] for a, b, *_ in d["msgs"])


def test_class_guide_shows_attributes_and_methods():
    g = diagramguides.GUIDES[0]
    assert g["mermaid"].startswith("classDiagram") and "+string Name" in g["mermaid"] and "+Scan() void" in g["mermaid"]
    obj = diagramguides.GUIDES[1]["mermaid"]
    assert 'myLaptop["myLaptop : Device"]' in obj and "..> Device : instance of" in obj


def test_wheel_sections_pick_each_kind():
    for kind in ("glossary", "diagram", "code", "example"):
        assert f"pick: es => es.filter(e => e.kind === '{kind}')" in PAGE
    assert "function codeBox(" in PAGE and "navigator.clipboard.writeText" in PAGE       # copy, never run
    assert "function drawBoxes(" in PAGE and "function drawSequence(" in PAGE
    assert ".innerHTML" not in PAGE and "onclick=" not in PAGE


def test_helper_offers_the_index():
    dash = (WEB / "dashboard.html").read_text(encoding="utf-8")
    js = (WEB / "common.js").read_text(encoding="utf-8")
    assert 'id="hindex" href="/index"' in dash and "Look it up in the Index" in dash
    assert "withK('/index?q=' + encodeURIComponent(" in js and "Look it up in the Index" in js
    assert "new URLSearchParams(location.search).get('q')" in PAGE


def test_own_windows_for_an_entry_a_list_and_a_whole_tutorial():
    """Owner, 14 Dec: open a diagram or entry, the list, or the whole tutorial in a window of its own."""
    assert "ownWin('/index?entry=' + encodeURIComponent(e.key)" in PAGE and 'id="dOwn"' in PAGE
    assert "const TUTORIALS = {'/tutorials#bash': ['/tutorials', 'bash', 'Bash tutorial']" in PAGE       # /tutorials?win=bash: the whole tutorial
    assert "function showView()" in PAGE and "d.open = true" in PAGE                         # one entry: everything open, larger
    assert "if (VIEW) document.body.classList.add('dz-win', 'idx-view')" in PAGE
    code = (WEB / "tutorials.html").read_text(encoding="utf-8")                              # the tutorials' own page (#118)
    assert '<section class="card" id="bash"' in code                                       # the id the tutorial window opens
