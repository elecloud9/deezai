# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The bouncing logo behind the sign-in box (FR-212): decoration only, no new files or permissions, still when asked."""
import pathlib

WEB = pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web"
PAGE = (WEB / "signin.html").read_text(encoding="utf-8")
UI = (WEB.parent / "ui.py").read_text(encoding="utf-8")


def test_logo_is_decoration_behind_the_box_and_uses_a_file_already_public():
    assert 'id="bounce" src="/apple-touch-icon.png" alt="" aria-hidden="true"' in PAGE
    assert ".bounce{position:fixed" in PAGE and "pointer-events:none" in PAGE      # never in the way of typing
    assert "z-index:1}" in PAGE.split(".box{", 1)[1].split("}", 1)[0] + "}"          # the box sits above it
    assert '"/apple-touch-icon.png"' in UI.split("PUBLIC = {", 1)[1].split("}", 1)[0]   # reachable before sign-in


def test_it_moves_with_the_frame_clock_and_stays_still_for_reduced_motion():
    assert "requestAnimationFrame" in PAGE and "prefers-reduced-motion: reduce" in PAGE
    assert "still.matches" in PAGE


def test_the_sign_in_page_gains_no_inline_handlers_and_no_dangerous_calls():
    assert "onclick=" not in PAGE.split("<body>", 1)[1].split("<script>", 1)[0]
    for bad in ("eval(", "new Function", "document.write"):
        assert bad not in PAGE
