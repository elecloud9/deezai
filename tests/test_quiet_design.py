# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Quieter design, step 1 (#88): one plain lab bar, one main action, one ⋯ menu per window, floating controls out of the way."""
import pathlib

WEB = pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web"
JS = (WEB / "common.js").read_text(encoding="utf-8")
CSS = (WEB / "common.css").read_text(encoding="utf-8")
DASH = (WEB / "dashboard.html").read_text(encoding="utf-8")


def test_the_lab_bar_is_plain_with_one_active_style_in_the_same_order():
    order = [JS.index("{id: '%s', name: '%s'" % (i, n)) for i, n in (("dash", "Dashboard"), ("sec", "Security lab"), ("hw", "Hardware lab"), ("idx", "Index"))]
    assert order == sorted(order)
    quiet = CSS[CSS.index("quieter design, step 1"):]
    assert "#dzLabs .dz-lab::before,#dzLabs .dz-lab::after,#dzLabs .dz-hw::after{display:none!important}" in quiet   # no textures
    assert "#dzLabs .dz-lgrp:has(.on){background:#223039;box-shadow:inset 0 -3px 0 #3FB4C2}" in quiet               # one active style
    assert "#dzLabs .dz-lgrp a.dz-lab{color:#C3CED6!important}" in quiet                                             # beats the old per-lab colours
    assert "'Online lookups: On' : 'Online lookups: Off'" in JS and "role: 'switch'" in JS                           # still a labelled switch


def test_secondary_header_buttons_are_quiet_and_the_main_action_stays_solid():
    assert "SPECTRUM" not in JS and "b.classList.add('dz-quiet')" in JS
    assert "!b.classList.contains('p')" in JS and "header .homebtn" in JS
    assert ".dz-quiet{background:transparent!important" in CSS


def test_one_menu_for_each_windows_utilities():
    assert "class: 'dz-popbtn', 'aria-haspopup': 'menu', 'aria-expanded': 'false'" in JS
    for label in ("☆ Add to favourites", "⧉ Open in its own window", "⇱ Move to its own window", "📷 Screenshot"):
        assert label in JS
    assert "role: 'menuitem'" in JS and "e.key === 'ArrowDown' || e.key === 'ArrowUp'" in JS and "closePops(); opener.focus();" in JS
    assert "const own = s.querySelector('.popout');" in JS and ".popout.dz-inmenu{display:none!important}" in CSS   # the dashboard's own ⧉ moves in too
    assert "s.querySelector(':scope > .dz-pop .dz-favbtn')" in JS                                                   # the favourite label still updates


def test_floating_controls_keep_out_of_the_content():
    assert "body{padding-bottom:84px}" in CSS                                                     # room under the last lines for the bottom bar
    assert "@media (min-width:1100px){body:not(.only) main{margin-right:96px}}" in DASH            # a column for the dial, the web, ⚡ and the helper
    assert "if (!get()) x.min(true);" in DASH                       # narrow screens: small and docked above ⚡
    assert "x.place(rail.left - 16 - pad - r.width" in DASH          # wide screens: full size, snapped beside the rail


def test_dashboard_check_now_beside_the_last_check_and_the_rest_in_more():
    assert '<div class="checkrow"><span class="sub" id="host">Loading…</span><button class="btn p" id="check">Check now</button></div>' in DASH
    assert DASH.count('class="btn p" id="check"') == 1
    menu = DASH[DASH.index('id="moreMenu"'):DASH.index('</div>', DASH.index('id="moreMenu"'))]
    assert 'id="dd"' in menu and 'id="dl"' in menu and 'role="menuitem"' in menu
    assert 'aria-haspopup="menu" aria-expanded="false" aria-controls="moreMenu">More ▾</button>' in DASH


def test_the_four_counters_share_one_style():
    for i, word in ((1, "Needs a look"), (2, "Worth knowing"), (3, "For info"), (4, "Acknowledged")):
        assert '<b id="c%d">0</b>%s</button>' % (i, word) in DASH
    assert ".count{background:var(--panel,#fff)!important;color:var(--ink)!important;border:1px solid var(--line)!important;border-top:4px solid var(--lvc)!important}" in DASH
    assert "repeating-radial-gradient(circle at 50% 46%" not in DASH                                # the old radar look of ACK is gone


def test_the_lab_bar_follows_light_and_dark_and_the_arrows_are_round_buttons():
    assert "html[data-theme=light] body:not(.idx-universe) #dzLabs{background:#F6F8F9!important" in CSS   # light bar in light mode
    assert "#dzLabs{background:#10161C!important" in CSS                                                # dark bar otherwise; the Index keeps its night sky
    assert "border-radius:50%!important;background:#26323C!important" in CSS                          # ▾ in a round button
    assert "#dzLabs .dz-lmore[aria-expanded=true]::after{transform:rotate(180deg)" in CSS
    assert ".dz-quiet{background:transparent!important;border:1px solid var(--line,#C9D3D3)!important;color:inherit!important" in CSS   # readable in both themes


def test_side_panels_follow_figma():
    """#88, Figma "Dashboard · side panels": Workspace/Explore headings, ⌄ sub-page toggles, the dial and web snapped right."""
    t = (WEB / 'dashboard.html').read_text(encoding='utf-8')
    assert 'id="navWork">Workspace<' in t and 'id="navExplore">Explore<' in t
    assert "b.className = 'subtog'" in t and 'deezai-navsubs' in t and "setAttribute('aria-controls'" in t
    assert 'id="railDial"' in t and 'id="railWeb"' in t and 'aria-pressed' in t
    assert "innerWidth >= 1280" in t and "classList.toggle('dz-snap'" in t and '--snapw' in t
    assert 'body.dz-snap main{margin-right:var(--snapw' in t      # the page leaves room, so nothing covers the cards
