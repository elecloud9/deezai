# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The still bokeh background (FR-211): shared tiles, on every page, still, and left out of print."""
import pathlib

WEB = pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web"
CSS = (WEB / "common.css").read_text(encoding="utf-8")
JS = (WEB / "common.js").read_text(encoding="utf-8")
DASH = (WEB / "dashboard.html").read_text(encoding="utf-8")


def test_both_themes_have_a_blurred_tile_and_it_is_on_every_page():
    assert "--dz-bokeh-dark:url(" in CSS and "--dz-bokeh-light:url(" in CSS
    assert "feGaussianBlur" in CSS                                    # the glow is blur, not hard dots
    assert "html body{background-image:var(--dz-bokeh-light)" in CSS
    assert "html[data-theme=dark] body{background-image:var(--dz-bokeh-dark)}" in CSS


def test_deep_dive_shading_keeps_the_bokeh_as_its_top_layer():
    assert "body.dz-deep{background:var(--dz-bokeh-light)" in CSS
    assert "body.dz-deep.dz-dark{background:var(--dz-bokeh-dark)" in CSS


def test_it_never_moves_and_is_dropped_for_print():
    bokeh_css = CSS[CSS.index("bokeh: blurred"):]
    assert "animation" not in bokeh_css and "@keyframes" not in bokeh_css
    assert "@media print{html body{background-image:none!important}}" in CSS


def test_tabs_and_helper_use_bokeh_and_the_dashboard_shares_the_same_look():
    assert "feGaussianBlur" in JS and "function speckle(" in JS       # tab and lab-bar glows
    assert "--dz-xl-light:url(" in DASH and "feGaussianBlur" in DASH   # dashboard margin and main screen
    assert "/180px 180px" not in DASH                                  # no leftover small-tile sizes
    assert "--pink-speckle:url(" in DASH and "--dz-pink-speckle:url(" in CSS
