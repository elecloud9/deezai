# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The side menu's page numbers stay readable over the speckled background."""
import pathlib
import re

DASH = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "dashboard.html").read_text(encoding="utf-8")


def _rule(selector):
    m = re.search(re.escape(selector) + r"\{([^}]*)\}", DASH)
    assert m, selector
    return m.group(1)


def test_page_number_buttons_are_solid_so_no_background_dot_shows_through():
    assert "background:transparent" not in _rule(".navpager button")
    assert "background:#fff" in _rule(".navpager button")
    assert "background:#1A2224" in _rule("[data-theme=dark] .navpager button")


def test_page_numbers_are_orange_and_the_current_page_is_filled():
    assert "color:#B4540A" in _rule(".navpager button")                                  # 5.0:1 on white
    assert "color:#FFA552" in _rule("[data-theme=dark] .navpager button")                # 8.3:1 on the dark fill
    assert "background:#F08A24" in _rule(".navpager button[aria-current=true]")
