# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#94: tiny yellow speckles on the lab bar buttons, in dark and light, in every state; decoration only."""
import pathlib

CSS = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "common.css").read_text(encoding="utf-8")


def test_lab_bar_buttons_have_tiny_yellow_speckles():
    block = CSS[CSS.index("tiny yellow speckles on the lab bar buttons"):]
    assert "#dzLabs .dz-lgrp,#dzLabs .dz-lgrp:hover,#dzLabs .dz-lgrp:has(.on){" in block       # also on the active and hovered button
    assert block.count("radial-gradient(") >= 10 and "#FFD54A" in block and "#C99A00" in block  # yellow on dark, a deeper gold on light
    assert "transparent 1.4px" in block and ".8px" in block                                     # tiny: about a pixel and a half across
    assert "@media print{#dzLabs .dz-lgrp{background-image:none!important}}" in block


def test_each_lab_button_has_its_own_speckle_colour():
    """#104: Dashboard yellow, Security lab red, Hardware lab green, Index purple, in dark and light."""
    js = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "common.js").read_text(encoding="utf-8")
    assert "mk('div', {class: 'dz-lgrp', 'data-lab': L.id}, main, more, menu)" in js
    for lab, dark, light in (("dash", "#FFD54A", "#C99A00"), ("sec", "#FF5C6C", "#C8102E"), ("hw", "#4ADE80", "#15803D"), ("idx", "#C084FC", "#7E22CE")):
        dark_rule = next(l for l in CSS.splitlines() if l.startswith(f"#dzLabs .dz-lgrp[data-lab={lab}]"))
        light_rule = next(l for l in CSS.splitlines() if l.startswith(f"html[data-theme=light] body:not(.idx-universe) #dzLabs .dz-lgrp[data-lab={lab}]"))
        assert dark in dark_rule and light in light_rule and ":has(.on)" in dark_rule
