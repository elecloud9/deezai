# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#118: Code tutorials as their own lab (/tutorials, ultraviolet), a text-size slider, hiding the top menu and the
tutorials menu, a bare own window for a tutorial, tutorials folded on first look, and content that always fits the window."""
import pathlib
import re

WEB = pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web"
JS = (WEB / "common.js").read_text(encoding="utf-8")
CSS = (WEB / "common.css").read_text(encoding="utf-8")
TUT = (WEB / "tutorials.html").read_text(encoding="utf-8")
CODE = (WEB / "code.html").read_text(encoding="utf-8")
UI = (WEB.parent / "ui.py").read_text(encoding="utf-8")
IDS = ["bash", "python", "htmlcss", "scada", "csharp", "javascript", "ai", "orgs", "orgadmin"]


def test_tutorials_have_their_own_page_and_old_links_still_work():
    assert '("/tutorials", "tutorials.html")' in UI
    for sid in IDS:
        assert f'<section class="card" id="{sid}"' in TUT and f'id="{sid}"' not in CODE, sid
        assert f'id="{sid}" aria-labelledby="h-{sid}" data-dz-nofold data-dz-shut-first>' in TUT     # folded on first look
    assert "const ids = ['bash', 'python', 'htmlcss', 'scada', 'csharp', 'javascript', 'ai', 'orgs', 'orgadmin']" in CODE
    assert "location.replace('/tutorials' + location.search + location.hash)" in CODE
    for sid in ("editors", "learn", "webeditors", "managers"):
        assert f'id="{sid}"' in CODE and f'id="{sid}"' not in TUT
    for page in (CODE, TUT):                                                          # "Dashboard should be enough; the rest is in the margin"
        header = page[page.index("<header>"):page.index("</header>")]
        assert header.count("<a ") == 1 and 'class="homebtn"' in header
    for f in WEB.parent.parent.joinpath("tools").glob("*_tutorial.py"):
        assert '"web" / "tutorials.html"' in f.read_text(encoding="utf-8"), f.name


def test_code_tutorials_button_is_ultraviolet_and_menus_are_tidy():
    assert "{id: 'tut', name: 'Code tutorials', href: '/tutorials', on: p => p === '/tutorials'" in JS
    assert "['.dz-tut', '#A99BFF', 5]" in JS and "    tut: '<svg" in JS
    assert ".dz-tut{" in CSS and CSS.count("data-lab=tut") >= 2 and "#8B7CFF" in CSS and "#4B2BD6" in CSS
    dash = JS[JS.index("{id: 'dash'"):JS.index("{id: 'sec'")]
    assert "/tutorials#" not in dash and "['Code editors & AI agent managers', '/code']" in dash
    idx = JS[JS.index("{id: 'idx'"):]
    assert "/index#links" not in idx[:idx.index("]}")]                                 # web links live in the wheel
    assert "tut: ['#8B7CFF', 63]" in (WEB / "widgets.js").read_text(encoding="utf-8")


def test_text_size_slider_reflows_the_content_only():
    assert "const n = Math.max(90, Math.min(150, Math.round((+v || 100) / 5) * 5))" in JS
    assert "mk('input', {type: 'range', id: 'dzSize', min: '90', max: '150', step: '5'" in JS
    assert "html[data-dz-size] body > .wrap,html[data-dz-size] body main{zoom:var(--dz-size,1)}" in CSS
    assert "!/^(SELECT|INPUT)$/.test(document.activeElement.tagName)" in JS             # arrow keys work on the slider
    for rule in (":where(select, label, input:not([type=checkbox], [type=radio], [type=range]), textarea){max-width:100%}", ":where(td, th){overflow-wrap:anywhere}"):
        assert rule in CSS


def test_grids_shrink_on_a_phone_at_large_text():
    for page in ("dashboard", "lab", "stats", "security", "secmine", "ctf"):
        text = (WEB / f"{page}.html").read_text(encoding="utf-8")
        assert not re.search(r"minmax\((2[0-9]{2}|[3-9][0-9]{2})px,", text), page             # min(Npx,100%) lets a column narrow


def test_hide_the_top_menu_and_the_tutorials_menu():
    assert "id: 'dzLabsHide'" in JS and "id: 'dzLabsTab'" in JS and "'▾ Menu'" in JS
    assert "e.altKey && e.shiftKey && e.code === 'KeyB'" in JS                            # Alt+Shift+M is DashMYi, so B for "bar"
    assert "localStorage.setItem('deezai-labs-off'" in JS and "body.dz-labs-off #dzLabs{display:none}" in CSS
    assert 'id="cmHide"' in TUT and 'id="cmShow"' in TUT and "localStorage.setItem('deezai-cm-off'" in TUT
    assert "body.cm-off #codeMenu{display:none}" in TUT


def test_a_tutorial_in_its_own_window_shows_only_the_way_back():
    assert "if (PAGE === '/tutorials') {" in JS and "'← Code tutorials'" in JS
    assert "body.dz-win-bare #dzDock,body.dz-win-bare #dzLive{display:none!important}" in CSS


def test_folded_on_first_look_then_your_choice():
    assert "if (s.hasAttribute('data-dz-shut-first')) {" in JS and "ls.get(SHUT + '-seen', {})" in JS
    assert "if (document.body.classList.contains('dz-win')) return;" in JS
