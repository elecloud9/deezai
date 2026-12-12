# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The faded logo on every page and the side panel with the AI dial and news web (FR-213)."""
import json
import os
import pathlib
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "deezai" / "web"
JS = (WEB / "common.js").read_text(encoding="utf-8")
CSS = (WEB / "common.css").read_text(encoding="utf-8")
DASH = (WEB / "dashboard.html").read_text(encoding="utf-8")


def test_logo_colour_follows_the_lab_and_it_is_not_on_the_dashboard_itself():
    assert "SIDE_COLOURS = {dash: " in JS and "sec: ['#FF6B76', 164]" in JS and "hw: ['#2BB55A', -51]" in JS and "other: ['#3FB4C2', 0]" in JS
    assert "LABS.find(L => L.on(PAGE))" in JS                                        # the same lab as the lab bar highlights
    assert "['/', '/signin', '/share', '/read'].includes(PAGE)" in JS                # the dashboard already has them
    assert "#dzDialBtn{position:fixed;right:0;bottom:100px" in CSS and "opacity:.45" in CSS      # faded, above the helper
    assert "id: 'dzSide'" not in JS.split("function sideDial()")[1].split("function barSpeckles")[0]   # dzSide is the bottom bar's arrow


def test_panel_is_a_labelled_region_that_closes_with_a_button_and_escape_and_follows_you():
    block = JS.split("function sideDial()")[1].split("function barSpeckles")[0]
    assert "'aria-label': 'Open the AI dial and the news web'" in block and "'aria-label': 'Close the AI dial and the news web'" in block
    assert "mk('aside', {id: 'dzDialPanel', 'aria-label': 'AI dial and news web'" in block
    assert "e.key !== 'Escape'" in block and "sessionStorage" in block                  # stays open from page to page
    assert "about:blank" in block                                                       # nothing runs in the frame when closed
    assert "prefers-reduced-motion" in CSS.split("/* the AI dial and news web on every page")[1]
    assert "@media print{#dzDialBtn,#dzDialPanel{display:none!important}}" in CSS


def test_the_frame_is_embed_mode_of_the_dashboard_and_never_saves_anything():
    assert "withK('/?embed=1')" in JS
    assert "const EMBED = new URLSearchParams(location.search).get('embed') === '1';" in DASH
    shim = DASH.split("if (EMBED) {", 1)[1].split("(function () {                       // theme", 1)[0]
    assert "setItem: (k, v) => { mem[k] = String(v); }" in shim                         # writes go to memory only
    assert "'aiw-dial-min': '0', 'aiw-web-min': '0'" in shim                           # open, whatever the dashboard has saved
    assert "body.embed > *:not(#dial):not(#nweb)" in DASH
    assert "(EMBED ? window.top : window).location.href" in DASH                       # the web's links leave the frame
    assert "const EMBED = PAGE === '/' && Q.get('embed') === '1';" in JS and "const MINI = PAGE === '/mini' || EMBED;" in JS


def _free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def test_only_the_embed_view_can_be_framed_and_only_by_the_same_address(tmp_path):
    port = _free_port()
    proc = subprocess.Popen([sys.executable, str(ROOT / "deezai.py"), "--ui", "--ui-port", str(port), "--logdir", str(tmp_path),
                             "--reportdir", str(tmp_path / "r"), "--no-agent-notice"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(base + "/signin", timeout=2); break
            except OSError:
                time.sleep(0.25)
        req = urllib.request.Request(base + "/signin/api", data=b'{"action":"setup","user":"tester","pin":"482915"}', method="POST", headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            assert json.loads(r.read())["ok"]
            cookie = r.headers.get("Set-Cookie").split(";")[0]

        def head(path):
            with urllib.request.urlopen(urllib.request.Request(base + path, headers={"Cookie": cookie}), timeout=5) as r:
                return r.headers.get("X-Frame-Options"), r.headers.get("Content-Security-Policy", "")
        xfo, csp = head("/?embed=1")
        assert xfo == "SAMEORIGIN" and "frame-ancestors 'self'" in csp and "frame-ancestors 'none'" not in csp
        for path in ("/", "/?embed=0", "/hardware?embed=1", "/security", "/signin"):        # every other page still refuses to be framed
            xfo, csp = head(path)
            assert xfo == "DENY" and "frame-ancestors 'none'" in csp, path
    finally:
        proc.terminate(); proc.wait(timeout=10)
