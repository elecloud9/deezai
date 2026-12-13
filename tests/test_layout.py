# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Layout rules the pages rely on: the fixed lab bar, airplane mode in the Activity bar, ACK, the curved dial legend."""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from deezai import place  # noqa: E402


def _read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as fh:
        return fh.read()


def test_lab_bar_stays_at_the_top_and_sticky_parts_sit_under_it():
    css = _read("deezai", "web", "common.css")
    assert re.search(r"#dzLabs\{position:sticky!important;top:0", css)
    assert ".tabs{top:var(--dz-labs-h" in css and "scroll-padding-top" in css


def test_activity_bar_has_airplane_mode_on_every_page():
    js = _read("deezai", "web", "common.js")
    assert "function airButton()" in js and "airButton()," in js and "id: 'dzSnap'" in js
    ui = _read("deezai", "ui.py")
    assert ui.count('path == "/api/airplane"') == 2          # GET (status) and POST (change)


def test_airplane_status_shape_for_the_button():
    st = place.airplane_status()
    assert {"on", "profile", "profiles", "off", "groups"} <= set(st)
    assert st["profile"] in st["profiles"]


def test_left_margin_has_no_dashboard_or_security_links_and_ack_is_labelled():
    html = _read("deezai", "web", "dashboard.html")
    assert 'id="seclink"' not in html and 'id="homelink"' not in html
    assert '<b id="c4">0</b>Acknowledged</button>' in html                                  # one style for all four counters (#88)
    sec = _read("deezai", "web", "security.html")
    assert all(f'class="eg{i}"' in sec for i in (1, 2, 3))


def test_dial_legend_follows_the_outside_of_the_rim_and_hides_when_shrunk():
    html = _read("deezai", "web", "dashboard.html")
    face = re.search(r'<div class="face2" id="dialFace">(.*?)</svg></div>', html, re.S)
    assert face and 'class="dlegend"' in face.group(1)            # inside the face: hidden with it when the dial is shrunk
    assert "#dial.min .face2" in html
    assert re.search(r'<path id="dialArc" d="M-?[\d.]+ -?[\d.]+ A150 150 ', face.group(1))    # rim is 136: text runs outside it
    assert "<textPath" in face.group(1)
    for word in ("Active", "Sleeping", "Stasis", "Installed", "Cloud"):
        assert word in face.group(1)


def test_every_element_the_pages_look_up_exists():
    # A missing element stops the page's drawing code part-way (the dial was left empty this way once).
    for page in ("dashboard.html", "cloud.html", "trust.html"):
        html = _read("deezai", "web", page)
        ids = set(re.findall(r'id="([^"]+)"', html)) | set(re.findall(r"id: '([A-Za-z0-9_-]+)'", html))
        used = set(re.findall(r"\$\('([A-Za-z0-9_-]+)'\)", html)) | set(re.findall(r"getElementById\('([A-Za-z0-9_-]+)'\)", html))
        assert not used - ids, (page, sorted(used - ids))


def test_favourites_star_windows_tabs_and_menu_buttons_and_open_from_the_bottom_bar():
    js = _read("deezai", "web", "common.js")
    css = _read("deezai", "web", "common.css")
    # a star beside the pop-out button in every window, and in a window opened on its own
    assert "item('dz-favbtn', '☆ Add to favourites'" in js and "id: 'dzWinFav'" in js           # in each window's ⋯ menu (#88)
    # one address lights up the window, its tab (#id or data-p) and its lab-bar menu button
    assert "PAGE + '#' + s.id" in js and ".tabs [role=tab][data-p]" in js and "#dzLabs .dz-lgrp" in js
    # the favourites button sits in the bottom bar, before light/dark, and opens its own menu
    assert "id: 'dzFav'" in js and "dk.insertBefore(fb, $c('dzTheme'))" in js and "id: 'dzFavs'" in js
    # kept in this browser only, shared between open windows
    assert "FAVS = 'deezai-favs'" in js and "e.key === FAVS" in js
    # stars in the Dashboard button's colours, kept to the edges so names stay readable; not by colour alone
    assert "#DFA86C" in js and "#8A4418" in js and "repeat-x" in css and "aria-description" in js
    # the yellow menu arrow keeps its ::after; the favourite badge uses ::before
    assert ".dz-lmore.dz-hasfav::before" in css and ".dz-lmore.dz-hasfav::after" not in css
    # on a phone the bottom bar wraps rather than running under the helper button
    assert "#dzDock{flex-wrap:wrap" in css


def test_tennis_screensaver_is_on_every_page_but_not_sign_in_or_small_windows():
    """The screensaver lives in common.js (every page) and keeps away from sign-in, the mini window, the share screen
    and pop-outs; it can be closed with Esc and turned off."""
    import pathlib
    js = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "common.js").read_text(encoding="utf-8")
    assert "window.DZSaver" in js and "'Escape'" in js and "never (off)" in js
    assert "P === '/signin' || P === '/mini' || P === '/share' || Q.get('win')" in js
    assert "prefers-reduced-motion" in js                     # off by default for people who asked for less motion


def test_power_button_offers_the_screensaver_and_the_screensaver_has_ways_to_play():
    """⏻ opens a menu (screensaver or sign out); in the game, scrolling or M shows automatic, 1 player left/right and 2 players."""
    js = _read("deezai", "web", "common.js")
    css = _read("deezai", "web", "common.css")
    # the power button opens a menu instead of signing out at once, and sign out is still there
    assert "id: 'dzPower'" in js and "'aria-haspopup': 'dialog'" in js and "() => DZ.signOut()" in js
    assert "window.DZSaver.start()" in js and "#dzPowerMenu" in css
    # it can be switched on or off there (the same setting as in the game), with the wait, and says it is not a lock
    assert "role: 'switch'" in js and "S.setMinutes(on ? 0 : S.lastOn())" in js and "[2, 5, 10, 15].map" in js
    assert "Not a lock: anyone can press Esc to come back." in js
    assert "if (v > 0) localStorage.setItem(LAST, String(v))" in js      # switching on again goes back to the last wait
    # four ways to play, each with its key
    for mode, key in (("auto", "A"), ("left", "L"), ("right", "R"), ("two", "2")):
        assert f"{{id: '{mode}', key: '{key}'" in js
    # scrolling, M or the Players button shows them; Esc hides the panel before closing the game
    assert "el.addEventListener('wheel'" in js and "k === 'M'" in js and "Players (M)" in js
    assert "if (modesBox && !modesBox.hidden) showModes(false); else stop();" in js
    # a one-player side keeps its player; only Automatic hands an idle side back to the machine
    assert "G.mode === 'auto' && b.human && now - b.seen > 20000" in js and "if (machineOnly(b.side)) up = down = false;" in js


def test_full_screen_from_the_power_menu_with_a_way_back_after_opening_another_page():
    js = _read("deezai", "web", "common.js")
    css = _read("deezai", "web", "common.css")
    # in the ⏻ menu and on Alt+Shift+F, using the browser's own full-screen mode
    assert "DZ.fullScreen()" in js and "e.code === 'KeyF'" in js and "requestFullscreen" in js
    # browsers drop full screen on a new page: remembered here, and one tap or key press goes back in (touch counts on release)
    assert "FS_KEY = 'deezai-fullscreen'" in js and "id: 'dzFullAgain'" in js and "'pointerup'" in js
    # Esc is respected: leaving by Esc (not by navigating away) turns the memory off
    assert "pageGone" in js and "fullscreenchange" in js
    # browsers that cannot (iPhone Safari) are told so, not left with a dead button
    assert "FS_OK" in js and "Home Screen" in js
    assert "#dzFullAgain" in css
