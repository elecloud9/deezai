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
    assert '<span class="ack" aria-hidden="true">ACK</span><span class="vh">Acknowledged</span>' in html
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


def test_tennis_screensaver_is_on_every_page_but_not_sign_in_or_small_windows():
    """The screensaver lives in common.js (every page) and keeps away from sign-in, the mini window, the share screen
    and pop-outs; it can be closed with Esc and turned off."""
    import pathlib
    js = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "common.js").read_text(encoding="utf-8")
    assert "window.DZSaver" in js and "'Escape'" in js and "never (off)" in js
    assert "P === '/signin' || P === '/mini' || P === '/share' || Q.get('win')" in js
    assert "prefers-reduced-motion" in js                     # off by default for people who asked for less motion
