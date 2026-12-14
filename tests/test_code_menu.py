# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#108: the Code editors page's left margin menu: the tutorials (types of code) with progress and parts, coming next, and tools."""
import pathlib
import re

CODE = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "tutorials.html").read_text(encoding="utf-8")


def test_menu_lists_every_tutorial_coming_next_and_tools():
    assert '<nav id="codeMenu" aria-labelledby="cmTitle">' in CODE
    tuts = re.findall(r"\['(\w+)', '[^']+', \[", CODE[CODE.index("const CM_TUTS"):CODE.index("const CM_SOON")])
    assert tuts == ["bash", "python", "htmlcss", "scada", "csharp", "javascript", "ai"]
    for sec in tuts:
        assert f"section: '{sec}'" in CODE and f'id="{sec}"' in CODE                # each one is a real tutorial on the page
    assert "const CM_SOON = [];" in CODE and "$('cmSoonH').hidden = $('cmSoon').hidden = !CM_SOON.length;" in CODE   # a tutorial moves out when it exists; empty hides the heading
    for sec in ("orgs", "orgadmin"):                                              # Bash's Parts D and E moved with it (#118)
        assert f"'{sec}'" in CODE and f'id="{sec}"' in CODE
    editors = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "code.html").read_text(encoding="utf-8")
    for sec in ("editors", "learn", "webeditors", "managers"):                    # the tools are on the Code editors page now
        assert f"['/code#{sec}'" in CODE and f'id="{sec}"' in editors


def test_progress_and_parts_come_from_the_tutorials_themselves():
    assert "(window.DZTUT = window.DZTUT || {})[cfg.section] = {S, learn, ref, go, done: () => done, cur: () => cur};" in CODE
    assert "nav.replaceChildren(...kids); told();" in CODE and "document.addEventListener('dz-tut', cmDraw);" in CODE
    assert "T.S[T.cur()].part === p" in CODE                                       # only the part you are in is current


def test_column_on_wide_screens_buttons_on_narrow():
    assert "@media (min-width:1240px){" in CODE and "#codeMenu{position:fixed;" in CODE
    assert "@media (max-width:1239px){" in CODE and "@media print{#codeMenu{display:none}}" in CODE


def test_an_empty_coming_next_hides_its_heading():
    assert '<h2 class="cm-h cm-h2" id="cmSoonH">Coming next</h2>' in CODE
    assert "#cmSoon[hidden],#cmSoonH[hidden]{display:none}" in CODE              # .cm-list's display:flex would otherwise win over [hidden]
