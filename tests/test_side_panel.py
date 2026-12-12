# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The AI dial and news web on every page except the dashboard (FR-213): the dashboard's own widgets, brought by a faded logo."""
import json
import pathlib
import re
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "deezai" / "web"
JS = (WEB / "widgets.js").read_text(encoding="utf-8")
CSS = (WEB / "widgets.css").read_text(encoding="utf-8")
DASH = (WEB / "dashboard.html").read_text(encoding="utf-8")
COMMON = (WEB / "common.js").read_text(encoding="utf-8")
UI = (ROOT / "deezai" / "ui.py").read_text(encoding="utf-8")


def test_the_widgets_are_the_dashboards_own_code_with_the_same_saved_place_and_size():
    # the dial's and web's code is copied from the dashboard, so they drag, shrink and open the same way
    assert "// ---- Rotary dial: drag anywhere, remembered ----" in JS and "// ---- News web:" in JS and "function renderDock(s)" in JS
    for key in ("aiw-dial", "aiw-dial-min", "aiw-web", "aiw-web-min"):
        assert f"'{key}'" in JS and f"'{key}'" in DASH                        # one set of settings, shared with the dashboard
    assert "pointerdown" in JS and "setMin" in JS
    # nothing that the dashboard's page would object to: no dynamic code, no inline handlers
    for bad in ("eval(", "new Function", "document.write", "onclick="):
        assert bad not in JS


def test_the_widgets_come_with_the_logo_one_page_at_a_time():
    assert "['/', '/signin', '/share', '/read', '/mini'].includes(PAGE)" in JS      # not where the dashboard has its own
    assert "btn.onclick = () => show(wrap.hidden)" in JS                             # the logo shows and hides them
    assert "sessionStorage.setItem" not in JS and "localStorage.setItem('deezai-side" not in JS   # nothing carries over to the next page
    assert "if (on && !mounted) mount(wrap)" in JS and "clearInterval(timer); if (on)" in JS      # nothing is polled while hidden
    assert "'aria-pressed': 'false'" in JS and "'Hide the AI dial and the news web'" in JS and "'Show the AI dial and the news web on this page'" in JS


def test_logo_colour_follows_the_lab():
    assert "sec: ['#FF6B76', 164], hw: ['#2BB55A', -51], idx: ['#9FB0FF', 40], other: ['#3FB4C2', 0]" in JS
    assert "DZ.labOf = p => (LABS.find(L => L.on(p)) || {}).id || 'other';" in COMMON    # the lab bar's own idea of which lab a page is in
    assert "#dzDialBtn{position:fixed;right:0;bottom:100px" in CSS and "opacity:.45" in CSS      # faded, just above the helper
    assert "@media print{#dzDialBtn,#dzWidgets{display:none!important}}" in CSS


def test_the_widgets_css_cannot_change_the_dashboard():
    rules = [r for r in re.findall(r"(?m)^(?!@|/\*)([^{}\n]+)\{", CSS)]
    assert rules
    for sel in rules:
        for one in sel.split(","):
            assert "body.dz-wid" in one or one.strip().startswith("#dzDialBtn"), one          # every rule is scoped to the pages that mount the widgets
    assert "prefers-reduced-motion" in CSS


def test_they_are_sent_with_the_shared_page_script_and_no_page_can_be_framed():
    assert '_web("widgets.css")' in UI and '_web("widgets.js")' in UI
    assert "frame-ancestors 'none'" in UI and "SAMEORIGIN" not in UI and "'self'" not in UI.split("frame-ancestors", 1)[1][:12]


def _free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def test_every_page_is_still_refused_a_frame_and_the_widgets_arrive_with_a_token(tmp_path):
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
        for path in ("/", "/?embed=1", "/hardware", "/security"):
            with urllib.request.urlopen(urllib.request.Request(base + path, headers={"Cookie": cookie}), timeout=5) as r:
                assert r.headers.get("X-Frame-Options") == "DENY" and "frame-ancestors 'none'" in r.headers.get("Content-Security-Policy", ""), path
                page = r.read().decode("utf-8")
            if path == "/hardware":
                assert "id=\"dial\"" in page and "body.dz-wid" in page and "__AIW_TOKEN__" not in page          # widgets present, token filled in
    finally:
        proc.terminate(); proc.wait(timeout=10)
