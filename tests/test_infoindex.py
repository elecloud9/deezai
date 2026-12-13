# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The Index: a sphere cut into slices, with a smaller sphere inside each slice, all in alphabetical order (FR-215)."""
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


def test_the_page_follows_the_page_rules():
    assert "__AIW_TOKEN__" in PAGE and "/api/infoindex" in PAGE
    assert not re.search(r"\son(click|load|input|change)=", PAGE)                        # no inline handlers
    assert "<section id=" not in PAGE and 'class="card" id=' not in PAGE                  # these fold away in the shared page code
    assert "rel: 'noopener noreferrer'" in PAGE and "innerHTML" not in PAGE
    for sel in ('id="sphere"', 'id="idxFind"', 'id="linkFind"', 'id="letters"', 'id="goIn"', 'id="back"', 'id="crumbs"'):
        assert sel in PAGE


def test_the_sphere_is_cut_into_slices_with_a_smaller_sphere_inside():
    assert "function slicePath(" in PAGE and "SHRINK = .6" in PAGE and "const radius = d => R0 * Math.pow(SHRINK, d - zoomPos)" in PAGE
    assert "function goIn()" in PAGE and "function backTo(depth)" in PAGE and "levels.push(mk(k, j))" in PAGE        # go inside, and zoom back out
    assert "kidsOf(l).length" in PAGE and "'sl'" in PAGE                                                            # the more categories, the more slices
    assert "const lit = active ? l.sel === i : l.go === i" in PAGE                                                  # the slice being inspected lights up
    assert "if (cur().sys || levels.length > 1) backOut();" in PAGE and "k === 'Enter'" in PAGE and "'ArrowLeft'" in PAGE      # keyboard works
    assert "prefers-reduced-motion:reduce" in PAGE and "const REDUCED" in PAGE                                      # no animation for people who ask for none
    assert "if (!svg.hasPointerCapture(e.pointerId)) svg.setPointerCapture" in PAGE                                 # a plain click must still reach the slice
    assert "svg.setPointerCapture(e.pointerId); });" not in PAGE.split("pointerdown", 1)[1][:200]


def test_it_is_a_lab_with_its_own_colour_and_is_found_by_search():
    js = (ROOT / "deezai" / "web" / "common.js").read_text(encoding="utf-8")
    css = (ROOT / "deezai" / "web" / "common.css").read_text(encoding="utf-8")
    assert "{id: 'idx', name: 'Index', href: '/index'" in js and ".dz-idx{" in css
    ui = (ROOT / "deezai" / "ui.py").read_text(encoding="utf-8")
    assert '("/index", "index.html")' in ui and '"/api/infoindex"' in ui and "sec_ok" in ui.split('"/api/infoindex"', 1)[1][:200]
    from deezai import sitemap
    assert any(u == "/index" for _, u, *_ in sitemap.SITE)


def test_universe_sphere_and_foldaway_buttons():
    assert "function systems(" in PAGE and "function starsOf(" in PAGE      # stars, golden spiral, solar systems
    assert "spiral" not in PAGE.lower() and "GOLDEN" not in PAGE and "PHI" not in PAGE                                          # planets and spiral follow the golden ratio
    assert ".sys,.sys *{pointer-events:none}" in PAGE and ".star{" in PAGE                                # clicks still reach the slices
    assert "function foldable(" in PAGE and "'aria-expanded'" in PAGE and "'aria-controls'" in PAGE      # folding is announced
    assert "localStorage.getItem('deezai-fold-'" in PAGE and PAGE.count("catch (e) {}") >= 2             # remembered, but works without storage
    for k in ("types", "az", "links"):
        assert f"['{k}'," in PAGE                                                                         # every long list can be folded


def test_three_views_main_slices_and_solar_system():
    assert "function drawSystem(" in PAGE and "function enterSphere(" in PAGE and "function backOut()" in PAGE   # a slice opens as a solar system
    assert "function labels(" in PAGE and "N <= 8" in PAGE and "class: 'eq'" in PAGE                           # names on leader lines, or numbers on the equator
    assert "const ART = {" in PAGE and "href: ART.sphere" in PAGE and "href: ART.stage" in PAGE and "id: 'rim'" in PAGE                    # glowing glass, galaxies, instrument arcs
    assert "'‹ Back to orbital slices'" in PAGE and "l.sys" in PAGE                                                 # a clear way back from the system view
    assert ".planet2{cursor:pointer" in PAGE and "rel: 'noopener noreferrer'" in PAGE                           # planets can be clicked; links stay safe
    assert "border-radius:50%}" not in PAGE.split("#sphere{", 1)[1].split("}", 1)[0] + "}"                      # the wide scene is not clipped to a circle


def test_two_line_titles_follow_where_you_are():
    assert 'id="hudB"' in PAGE and 'id="hudS"' in PAGE                                                          # a title and a line under it
    for words in ("'Main menu'", "'Sub-menu: '", "'Selected sub-menu: '", "sub-subject menu index"):
        assert words in PAGE                                                                                  # main menu, a sphere of slices, a solar system
    assert "aria-live=\"polite\"" in PAGE.split('id="hudT"')[0][-60:] + PAGE.split('id="hudT"')[1][:40]       # the change is announced


def test_helpers_used_by_the_drawing_code_are_defined():
    """A helper dropped while editing once left the sphere blank, with no error in the tests. Skipped if Node is missing."""
    import shutil
    import subprocess
    import tempfile
    if not shutil.which("node"):
        import pytest
        pytest.skip("Node is not installed")
    for name in ("narrow", "ART", "CX", "CY", "R0", "defsOf", "labels", "drawSystem", "systems", "starsOf", "enterSphere", "backOut", "foldable"):
        assert (f"const {name} " in PAGE or f"function {name}(" in PAGE or f"{name} = " in PAGE), name


def test_solar_system_view_gives_each_planet_its_own_ring_and_card():
    # one planet per ring, the names sit in cards down both sides so they never run over each other
    assert "class: 'card2'" in PAGE and "class: 'lead'" in PAGE and "j % 2" in PAGE
    assert "'orbit2'" in PAGE and "sides[j % 2].push(j)" in PAGE


def test_main_sections_open_a_sphere_and_sub_menus_open_the_solar_system():
    # slices are main sections; a sub-menu's planets are its sub-sub menus
    assert "k.kids.some(x => (x.kids || []).length)) { enterSphere(0); return; }" in PAGE
    assert "sub-sub menus" in PAGE


def test_every_solar_system_has_its_own_look():
    # sun colour, orbit size, tilt, squash and planet mix come from the system's name, so they differ and stay the same each time
    assert "function flavour(name)" in PAGE and "const SUNS = [" in PAGE
    assert "fl.sun" in PAGE and "fl.ring" in PAGE and "fl.tilt" in PAGE and "(fl.off + j * fl.step) % ART.p.length" in PAGE


def test_there_are_plenty_of_planets_to_choose_from():
    import json, re
    art = json.loads(re.search(r"^const ART = (\{.*\});", PAGE, re.M).group(1))
    assert len(art["p"]) >= 25 and all(p.startswith("data:image/webp;base64,") for p in art["p"])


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


def test_sphere_fills_the_screen_and_a_picked_slice_lists_its_sub_menus():
    assert ".card.hero{position:relative;width:100vw" in PAGE and "function stageImg()" in PAGE and "maskImage" in PAGE
    assert "class: 'sub-row'" in PAGE and "enterSphere(i)" in PAGE


def test_the_query_goes_straight_to_the_information():
    # no "find more" step: the button opens the place itself, and the sphere's top point says web links
    assert "Find more information" not in PAGE and 'id="qMore"' not in PAGE and "/api/appsearch" not in PAGE
    assert "'∞ web links'" in PAGE


def test_the_sphere_is_the_page_and_the_lists_start_folded():
    # a picked slice opens its sub-menu on the sphere itself; the reference lists wait folded away until opened
    assert 'id="peek"' in PAGE and "const subBtn = " in PAGE and "function openSystem(i)" in PAGE
    assert "let shut = !openByDefault;" in PAGE and "FOLD['f-types'].open()" in PAGE


def test_the_whole_sphere_is_one_full_see_through_circle_and_the_lists_start_folded():
    assert "class: 'glass'" in PAGE and ".glass{fill:rgba(170,220,255,.07)" in PAGE
    assert "foldable(b, 'f-' + k, false)" in PAGE


def test_the_rolodex_panel_is_gone_and_a_spoke_wheel_sits_inside_the_glass():
    for gone in ('id="rolodex"', 'id="wheelS"', 'id="wheelW"', 'id="qOpen"', "function wheel(", "function showSubject("):
        assert gone not in PAGE
    assert "const LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.split('');" in PAGE
    assert "function spokeWheel(R, g, d)" in PAGE and "function letterRing(R, g)" in PAGE
    assert "spokeWheel(R, g, d);" in PAGE and "letterRing(R, g); }" in PAGE                # drawn in the sphere you are in, letters on top so they take the clicks
    assert "href: ART.sphere" in PAGE and "'clip-path': `url(#hub${d})`" in PAGE                # the galaxy is the hub now
    assert "LETTERS.length * 2" in PAGE and "class: 'wmark'" in PAGE                           # a spoke for each letter, thin ones between, a mark at the top
    assert "(n ? '' : ' off')" in PAGE and "if (n) e.addEventListener('click'" in PAGE          # an empty letter is dimmed and cannot be picked


def test_the_wheel_turns_with_the_mouse_wheel_and_the_up_and_down_keys():
    assert "svg.addEventListener('wheel'" in PAGE and "{passive: false}" in PAGE and "turnWheel(e.deltaY > 0 ? 1 : -1)" in PAGE
    assert "turnWheel(k === 'ArrowUp' ? -1 : 1)" in PAGE
    assert "turn(0, -.1)" not in PAGE                                                            # up and down no longer tilt; the buttons and dragging do
    assert "$('tiltUp').addEventListener('click', () => turn(0, -.12))" in PAGE
    assert "/^[a-z]$/i.test(k)" in PAGE and "openLetter(k.toUpperCase())" in PAGE              # type a letter to jump to it
    assert "const have = LETTERS.filter(L => AZN[L]);" in PAGE                                   # turning skips letters with nothing under them
    assert "function spinTo(L)" in PAGE and "tween('wheel', 320" in PAGE


def test_a_letter_lists_its_topics_by_kind_beside_the_sphere():
    assert "const KINDS = [['subject', 'Subjects'], ['place', 'In DeezAI'], ['link', 'Web links']];" in PAGE
    assert "letter ? letterList(letter)" in PAGE and "show = !!query || !!letter || menu" in PAGE
    assert "if (closeLetter()) return;" not in PAGE and "if (clearSearch() || closeLetter()) return;" in PAGE   # Esc closes the search, then the letter


def test_the_search_runs_on_the_page_and_matches_word_starts():
    assert 'id="idxFind"' in PAGE and 'aria-label="Search everything in the Index"' in PAGE
    assert "function searchList(q)" in PAGE and "'(^|[^a-z0-9])'" in PAGE                     # "pi" finds Pi, not api
    assert "fetch(" in PAGE and PAGE.count("fetch(") == 1 and "/api/appsearch" not in PAGE       # only the Index data is fetched; nothing typed is sent
    assert "w.replace(/[.*+?^${}()|[\\]\\\\]/g" in PAGE                                    # typed symbols cannot break the search


def test_the_sphere_moves_off_centre_for_the_menu_and_menu_items_light_their_planet():
    assert 'id="stagegrid"' in PAGE and ".stagegrid.has-peek{grid-template-columns:minmax(250px,320px) minmax(0,1fr)}" in PAGE
    assert "function hover(i)" in PAGE and "l.hov === j && i === l.sel" in PAGE
