# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#73: the JavaScript security tutorial (a password and link checker) on the Code editors page."""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import js_tutorial  # noqa: E402

from deezai import indexkinds  # noqa: E402

CODE = (ROOT / "deezai" / "web" / "tutorials.html").read_text(encoding="utf-8")
INDEX = (ROOT / "deezai" / "web" / "index.html").read_text(encoding="utf-8")
SOURCES = [src for src, _ in js_tutorial.PROGRAMS.values()] + list(js_tutorial.FILES.values())
ALL_JS = "\n".join(SOURCES)


def test_page_holds_the_generated_steps():
    raw = re.search(r'<script type="application/json" id="jsData">(.*?)</script>', CODE, re.S).group(1)
    assert json.loads(raw) == js_tutorial.STEPS and "<" not in raw
    assert '<section class="card" id="javascript"' in CODE
    assert "tutorial({data: 'jsData', step: 'jsStep', nav: 'jsNav', section: 'javascript', key: 'aiw-js', tick: 'jsDone'" in CODE


def test_every_file_shown_is_the_tested_source():
    shown = ["\n".join(r[0] for r in b[2]) for s in js_tutorial.STEPS for b in s["body"] if b[0] == "code"]
    for src in SOURCES:
        assert src.strip() in shown                                           # the page shows exactly what was run


def test_no_packages_and_safe_by_design():
    imports = set(re.findall(r"from '([^']+)'", ALL_JS))
    assert imports <= {"node:readline/promises", "node:process", "node:crypto", "node:fs/promises", "./checks.mjs"}, imports
    assert "randomInt" in ALL_JS and "new URL(" in ALL_JS
    for bad in ("eval(", "child_process", "fetch(", "http.get", "innerHTML", "exec("):
        assert bad not in ALL_JS, bad                                         # nothing runs, opens or fetches a link
    assert "report.push(`[${f.severity}] ${what}" in js_tutorial.FINAL and "pw}" not in js_tutorial.FINAL   # the password never reaches the report


def test_made_up_data_only():
    text = json.dumps(js_tutorial.STEPS, ensure_ascii=False) + ALL_JS
    for ip in re.findall(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", text):
        assert ip.startswith("192.168.56."), ip
    hosts = {h for h in re.findall(r"https?://(?:[^/@\s]*@)?([^/\s'\"]+)", text) if not re.match(r"\d", h)}
    assert hosts <= {"example.org", "exаmple.org"}, hosts


def test_the_link_output_names_the_real_host():
    out = next(b[1] for s in js_tutorial.STEPS if s["id"] == "js-functions" for b in s["body"] if b[0] == "out")
    assert "xn--exmple-4nf.org" in out and "the real host is 192.168.56.99" in out and "not a valid link" in out


def test_search_menu_and_index():
    assert "/tutorials#javascript" in (ROOT / "deezai" / "sitemap.py").read_text(encoding="utf-8")
    assert "['JavaScript security tutorial', '/tutorials#javascript']" in (ROOT / "deezai" / "web" / "common.js").read_text(encoding="utf-8")
    c = [e for e in indexkinds.entries() if e["kind"] == "code" and e["url"] == "/tutorials#javascript"]
    assert len(c) >= 9 and "JavaScript (Node.js)" in {e["lang"] for e in c}
    assert "'/tutorials#javascript': ['/tutorials', 'javascript', 'JavaScript tutorial']" in INDEX
