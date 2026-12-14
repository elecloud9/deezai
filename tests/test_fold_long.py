# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Every long window can be folded or opened (#84): the shared fold needs an id, and interactive windows fold to their title."""
import pathlib
import re

WEB = pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web"
JS = (WEB / "common.js").read_text(encoding="utf-8")
CSS = (WEB / "common.css").read_text(encoding="utf-8")


def test_the_windows_that_were_too_long_now_have_an_id_so_they_fold():
    want = {"code.html": ["editors", "learn", "webeditors", "managers"], "trust.html": ["owncode"], "stats.html": ["tempsCard", "coresCard"]}
    for page, ids in want.items():
        html = (WEB / page).read_text(encoding="utf-8")
        for i in ids:
            assert re.search(r'<section class="card" id="%s"' % i, html), (page, i)
    assert "querySelectorAll('section[id], .card[id]')" in JS and "FOLD_AT = 340" in JS            # the shared fold, unchanged


def test_interactive_windows_keep_no_fold_but_get_fold_away_to_their_title():
    nofold = {"tutorials.html": ["bash", "orgs", "orgadmin"], "lab.html": ["analyse"]}
    for page, ids in nofold.items():
        html = (WEB / page).read_text(encoding="utf-8")
        for i in ids:
            assert re.search(r'id="%s" aria-labelledby="[^"]+" data-dz-nofold( data-dz-shut-first)?>\s*<h2' % i, html), (page, i)   # a title the button can sit beside
    assert "function shutters()" in JS and "shutters();" in JS
    assert "'Open ▾' : 'Fold away ▴'" in JS and "setAttribute('aria-expanded'" in JS
    assert "const SHUT = 'deezai-shut';" in JS                                                           # remembered per page
    assert "addEventListener('hashchange', open)" in JS                                                  # a link into a folded window opens it
    assert "new ResizeObserver(() => { if (s.scrollHeight >= FOLD_AT)" in JS                            # contents that load late still get the button
    assert ".dz-shut>:not(h2):not(.dz-shut-btn):not(.dz-pop){display:none!important}" in CSS
    assert "[data-theme=dark] .dz-shut-btn" in CSS and "@media print{.dz-shut>*{display:revert!important}" in CSS
