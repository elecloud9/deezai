# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The colour book: traditional Japanese colours and the colours of the solar system (FR-216)."""
import pathlib
import re

from deezai import colourbook, infoindex

PAGE = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "index.html").read_text(encoding="utf-8")
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def test_every_colour_has_a_name_in_japanese_and_english_and_a_valid_value():
    assert len(colourbook.JAPANESE) >= 12
    names = [c[0] for c in colourbook.JAPANESE]
    assert len(set(names)) == len(names)
    for romaji, kanji, english, hex_, look in colourbook.JAPANESE:
        assert re.fullmatch(r"[a-z\-]+", romaji) and kanji and english and look and HEX.match(hex_), romaji
    assert all(HEX.match(v) for v in colourbook.SPACE.values())


def test_the_index_uses_colours_from_the_book_and_the_space_palette():
    p = colourbook.palette()
    book = {c[3] for c in colourbook.JAPANESE}
    assert {p["subject"], p["guide"], p["pole"], *p["types"].values()} <= book
    assert set(p["types"]) == {t[0] for t in infoindex.TYPES}                        # every type has a colour
    assert len({p["subject"], *p["types"].values()}) == 1 + len(p["types"])          # subjects and types are told apart
    assert len(set(p["slices"])) >= 8 and set(p["slices"]) <= book                    # slices take these in turn
    assert {"void", "deep", "sun", "earth", "mars", "jupiter", "saturn", "neptune"} <= set(p["space"])
    assert infoindex.build(lab=False)["palette"] == p                                # served with the Index data


def test_the_index_is_always_a_night_sky_that_lab_page_shading_cannot_override():
    assert '<body class="idx-universe">' in PAGE
    assert "html body.idx-universe,html body.idx-universe.dz-deep,html body.idx-universe.dz-deep.dz-dark{" in PAGE
    assert "background-image:" in PAGE and "!important" in PAGE.split("idx-universe.dz-deep.dz-dark{", 1)[1][:900]
    assert "[data-theme=light]" in PAGE and "color-scheme:dark" in PAGE                    # dark whichever theme the rest of the app is in
    assert "(DATA.palette || {}).space" in PAGE                                            # the sky's colours come from the colour book (the slices went in #86)
    assert "@media print{html body.idx-universe" in PAGE


def test_the_colour_book_reads_nothing_from_the_computer():
    src = (pathlib.Path(colourbook.__file__)).read_text(encoding="utf-8")
    assert "open(" not in src and "import os" not in src and "requests" not in src
