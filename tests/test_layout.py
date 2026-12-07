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
    assert html.count("#dial .legend.arc span:nth-child(") == 5
    sec = _read("deezai", "web", "security.html")
    assert all(f'class="eg{i}"' in sec for i in (1, 2, 3))
