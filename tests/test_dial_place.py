# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The AI dial comes back where it was left when the dashboard opens again."""
import pathlib

DASH = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "dashboard.html").read_text(encoding="utf-8")


def test_a_shrunk_dial_is_shrunk_before_its_saved_spot_is_checked():
    shrink = DASH.index("if (localStorage.getItem('aiw-dial-min') === '1') { d.classList.add('min');")
    first_place = DASH.index("apply(false); place(); addEventListener('resize'")
    assert shrink < first_place


def test_tidy_docks_again_once_the_page_has_loaded():
    # once the page has loaded: wide screens snap the dial and web beside the rail; narrow screens or Tidy dock them above ⚡ (#88)
    assert "addEventListener('load', () => requestAnimationFrame(snap));" in DASH
    assert "const spots = dockSpots(); for (const k in spots) W()[k].place(spots[k].x, spots[k].y); });" in DASH
