# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The words in the lab bar's drop-down lists are centred (#67)."""
import pathlib

CSS = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "common.css").read_text(encoding="utf-8")


def test_lab_menu_items_are_centred():
    # equal borders left and right so the words sit truly in the middle
    rule = [r for r in CSS.split("\n") if r.startswith(".dz-lmenu a{font-weight:600")]
    assert rule and "text-align:center" in rule[0] and "border-right:3px solid transparent" in rule[0]
