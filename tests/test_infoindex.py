# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The Index: its data (FR-215) and the full-screen letter wheel (FR-218, #86)."""
import json
import pathlib
import re

from deezai import infoindex

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "deezai" / "web" / "index.html").read_text(encoding="utf-8")


def _names(nodes):
    return [n["name"] for n in nodes]


def _walk(node):
    yield node
    for k in node.get("kids", []):
        yield from _walk(k)


def test_everything_is_in_alphabetical_order():
    d = infoindex.build(lab=True)
    for names in (_names(d["subjects"]), _names(d["types"]), _names(d["tree"]["kids"])):
        assert names == sorted(names, key=infoindex._key)
    for node in _walk(d["tree"]):
        assert _names(node.get("kids", [])) == sorted(_names(node.get("kids", [])), key=infoindex._key), node["name"]   # every ring of slices
    for s in d["subjects"]:
        words = [w["word"] for w in s["words"]]
        assert words == sorted(words, key=str.lower)
    az = d["az"]
    assert az and [infoindex._key(e["term"]) for e in az] == sorted(infoindex._key(e["term"]) for e in az)
    assert all(e["letter"] == infoindex.letter_of(e["term"]) for e in az)
    assert infoindex.letter_of("The Index") == "I" and infoindex.letter_of("3D printing") == "#" and infoindex.letter_of("(AI) agents") == "A"


def test_the_slices_are_labs_then_subjects_then_types_and_point_at_their_items():
    d = infoindex.build(lab=True)
    tree = d["tree"]
    assert tree["name"] == "DeezAI" and {"Dashboard", "Hardware lab"} <= set(_names(tree["kids"]))
    seen = set()
    for lab in tree["kids"]:
        for sub in lab["kids"]:
            assert d["subjects"][sub["subject"]]["name"] == sub["name"]
            for leaf in sub["kids"]:
                assert leaf["type"] in ("places", "links") and leaf["n"] == len(d["subjects"][leaf["subject"]][leaf["type"]]) > 0
                seen.add(leaf["id"])
    assert len(seen) > 20                                        # more categories, more slices
    assert tree["n"] == sum(len(s["places"]) + len(s["links"]) for s in d["subjects"])


def test_security_lab_is_left_out_until_it_is_unlocked():
    locked, unlocked = infoindex.build(lab=False), infoindex.build(lab=True)
    pages = lambda d: {s["page"] for s in d["subjects"]}
    assert not pages(locked) & {"/security", "/secmine", "/ctf"} and {"/security", "/ctf"} <= pages(unlocked)
    assert "Security lab" not in _names(locked["tree"]["kids"]) and "Security lab" in _names(unlocked["tree"]["kids"])
    assert len(locked["az"]) < len(unlocked["az"]) and locked["types"][0]["count"] < unlocked["types"][0]["count"]
    assert "ctf.html" not in json.dumps(locked)


def test_links_are_web_addresses_with_titles_and_not_repeated():
    d = infoindex.build(lab=True)
    links = [l for s in d["subjects"] for l in s["links"]]
    assert len(links) > 50
    assert all(l["url"].startswith(("https://", "http://")) and l["title"] for l in links)
    assert len({l["url"] for l in links}) == len(links)
    for e in d["az"]:
        assert e["kind"] != "link" or e["url"].startswith("http")


def test_every_subject_can_be_reached_from_a_query():
    for s in infoindex.build(lab=True)["subjects"]:
        assert s["places"]
        for w in s["words"]:
            assert w["query"] == f"Where is {w['word']}?" and w["url"].startswith("/")


def test_nothing_from_the_computer_goes_into_the_index():
    src = (ROOT / "deezai" / "infoindex.py").read_text(encoding="utf-8")
    assert "LOG_DIR" not in src and "open(" not in src and "subprocess" not in src and "requests" not in src


def test_it_is_a_lab_with_its_own_colour_and_is_found_by_search():
    js = (ROOT / "deezai" / "web" / "common.js").read_text(encoding="utf-8")
    css = (ROOT / "deezai" / "web" / "common.css").read_text(encoding="utf-8")
    assert "{id: 'idx', name: 'Index', href: '/index'" in js and ".dz-idx{" in css
    ui = (ROOT / "deezai" / "ui.py").read_text(encoding="utf-8")
    assert '("/index", "index.html")' in ui and '"/api/infoindex"' in ui and "sec_ok" in ui.split('"/api/infoindex"', 1)[1][:200]
    from deezai import sitemap
    assert any(u == "/index" for _, u, *_ in sitemap.SITE)


def test_the_rolodex_holds_real_words_only():
    from deezai import infoindex
    data = infoindex.build(True)
    assert all(len(w["word"]) >= 2 and any(c.isalpha() for c in w["word"]) for s in data["subjects"] for w in s["words"])


def test_the_rolodex_writes_short_forms_and_names_as_the_pages_do():
    data = infoindex.build(True)
    words = {w["word"] for s in data["subjects"] for w in s["words"]}
    queries = {w["query"] for s in data["subjects"] for w in s["words"]}
    for spelt in ("CPU", "USB", "AR", "Pi"):                       # not "Where is ar?"
        assert spelt in words and f"Where is {spelt}?" in queries
    for low in ("cpu", "usb", "ar", "pi"):
        assert low not in words
    for plain in ("code", "data", "free", "home"):                 # ordinary words stay in lower case
        assert plain in words


def test_short_form_spellings_only_change_case():
    for low, spelt in infoindex._spellings().items():
        assert spelt.lower().replace("-", "") == low, (low, spelt)


# ---------- the page: one wheel, full screen (#86, from the owner's Figma "Index-wheel", in the universe theme) ----------

def test_the_page_follows_the_page_rules():
    assert "__AIW_TOKEN__" in PAGE and "/api/infoindex" in PAGE
    assert not re.search(r"\son(click|load|input|change)=", PAGE)                        # no inline handlers
    assert "<section id=" not in PAGE and 'class="card" id=' not in PAGE                  # the shared page code folds those
    assert "rel: 'noopener noreferrer'" in PAGE and "innerHTML" not in PAGE
    assert PAGE.count("fetch(") == 1 and "/api/appsearch" not in PAGE                      # only the Index data; nothing typed is sent


def test_the_wheel_is_the_whole_page():
    for gone in ('id="sphere"', "function drawSystem(", "function slicePath(", 'id="rolodex"', 'id="az"', 'id="links"', 'id="types"', 'id="peek"', "ART.p"):
        assert gone not in PAGE, gone
    assert '<svg id="wheel" viewBox="0 0 600 600" role="application" tabindex="0"' in PAGE
    assert ".stage{position:fixed;left:0;right:0;bottom:0;top:var(--dz-labs-h,48px)" in PAGE and "overflow:hidden" in PAGE
    assert "body.idx-universe #dzDock" in PAGE and "#dzWidgets" in PAGE and "#dzHelpBtn" in PAGE   # only the lab bar stays, so you can leave


def test_the_search_is_in_the_hub():
    hub = PAGE[PAGE.index('<div class="hub" id="hub">'):PAGE.index('</div>', PAGE.index('<div class="hub" id="hub">'))]
    assert 'id="idxFind"' in hub and 'aria-label="Search everything in the Index"' in hub and 'id="back"' in hub
    assert "'(^|[^a-z0-9])'" in PAGE and "w.replace(/[.*+?^${}()|[\\]\\\\]/g" in PAGE         # word starts; typed symbols cannot break it


def test_letters_then_sections_like_the_prototype():
    assert "const LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('');" in PAGE
    names = re.findall(r"\{id: '\w+',\s*name: '([^']+)'", PAGE)
    assert names == ["Glossary", "Diagrams", "Charts and plots", "Units", "Connectors", "Code snippets", "Web links", "Examples", "All entries"]   # Charts (#100), Units (#106) and Connectors (#110) added
    assert "const items = () => level === 'az' ? LETTERS : SECTIONS;" in PAGE
    assert "if (level === 'az') { if (!AZN[LETTERS[at]]) return; letter = LETTERS[at]; level = 'letter';" in PAGE


def test_more_sections_can_be_added_with_one_line():
    # the wedges come from the list: no count of six is written anywhere in the drawing
    assert "step = TAU / n" in PAGE and "list.forEach((it, i) =>" in PAGE and "n > 7 ? 13 : 15" in PAGE
    assert "To add a seventh, eighth or ninth, add a line here" in PAGE
    assert "SECTIONS.length} SECTIONS" in PAGE


def test_the_wheel_turns_with_scroll_arrows_swipe_and_letters():
    assert "svg.addEventListener('wheel'" in PAGE and "{passive: false}" in PAGE and "turnBy(e.deltaY > 0 ? 1 : -1)" in PAGE
    assert "k === 'ArrowDown' || k === 'ArrowRight'" in PAGE and "k === 'Enter' || k === ' '" in PAGE
    assert "/^[a-z]$/i.test(k)" in PAGE and "if (countOf(i)) break;" in PAGE                   # turning skips the empty ones
    assert "svg.addEventListener('pointerup'" in PAGE                                         # a swipe on a phone
    assert "if (e.key === 'Escape' && back())" in PAGE


def test_universe_look():
    assert "rg('sunlit'" in PAGE and "'#FFC878'" in PAGE and "url(#glow)" in PAGE             # the picked wedge glows sun-gold
    assert "rg('glass'" in PAGE and "href: ART.sphere" in PAGE and "'clip-path': 'url(#hubclip)'" in PAGE   # dark glass wedges, the galaxy at the hub
    assert "k < 120" in PAGE and "class: 'star'" in PAGE                                          # the orbit calibration ring and the star status light
    art = json.loads(re.search(r"^const ART = (\{.*\});", PAGE, re.M).group(1))
    assert list(art) == ["sphere"] and art["sphere"].startswith("data:image/webp;base64,")


def test_sections_with_nothing_yet_say_so_and_lists_open_in_a_drawer():
    assert "Nothing under this letter yet." in PAGE                                            # every section now has entries (#90)
    assert "pick: es => es.filter(e => e.kind === 'link')" in PAGE and "pick: es => es}" in PAGE
    assert 'role="dialog" aria-labelledby="dTitle"' in PAGE and "✕ Close" in PAGE
    assert "if (location.hash === '#links') allLinks();" in PAGE                               # the lab bar's web links still work
