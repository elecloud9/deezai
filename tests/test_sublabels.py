# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The small labels under Hardware lab, VMs and the other side-menu links sit hard right (#69)."""
import pathlib

PAGE = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "dashboard.html").read_text(encoding="utf-8")


def test_sub_labels_are_right_aligned_with_a_right_stripe():
    assert PAGE.count(".pagesubs{margin:-1px 0 6px 0;border-left:0;padding-left:0;align-items:flex-end") == 1
    assert "text-align:right;padding:3px 0;border-radius:0 8px 8px 0" in PAGE
    assert "border-right:3px solid color-mix(in srgb,#006AA7 55%,#fff)" in PAGE


def test_no_later_rule_pushes_them_back_to_the_left():
    # the shared override further down used to say flex-start
    assert ".pagesubs{margin-left:0;border-left:0;padding-left:0;align-items:flex-start}" not in PAGE
