# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#73: the HTML and CSS security tutorial (the LabWatch report page) on the Code editors page."""
import json
import pathlib
import re
import sys
from html.parser import HTMLParser

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import css_tutorial  # noqa: E402

from deezai import indexkinds  # noqa: E402

CODE = (ROOT / "deezai" / "web" / "tutorials.html").read_text(encoding="utf-8")
INDEX = (ROOT / "deezai" / "web" / "index.html").read_text(encoding="utf-8")
STEPS = {s["id"]: s for s in css_tutorial.STEPS}


def _block(sid, start):
    return [r[0] for b in STEPS[sid]["body"] if b[0] == "code" and b[1].startswith(start) for r in b[2]]


def test_page_holds_the_generated_steps():
    data = json.loads(re.search(r'<script type="application/json" id="cssData">(.*?)</script>', CODE, re.S).group(1))
    assert data == css_tutorial.STEPS
    assert "<" not in re.search(r'id="cssData">(.*?)</script>', CODE, re.S).group(1)
    assert '<section class="card" id="htmlcss"' in CODE
    assert "tutorial({data: 'cssData', step: 'cssStep', nav: 'cssNav', section: 'htmlcss', key: 'aiw-css', tick: 'cssDone'" in CODE


def test_the_finished_report_is_balanced_html_with_a_strict_csp():
    html = _block("css-skeleton", "File: report.html")
    assert html[0] == "<!doctype html>" and '<html lang="en-GB">' in html[1]
    stack = []

    class P(HTMLParser):
        def handle_starttag(self, tag, a):
            if tag not in ("meta", "link", "input", "br"):
                stack.append(tag)

        def handle_endtag(self, tag):
            assert stack and stack.pop() == tag, tag
    P().feed("\n".join(html))
    assert not stack                                                          # every tag closed, in order
    csp = " ".join(_block("css-csp", "Add to report.html"))
    assert "default-src 'none'; style-src 'self'" in csp and "unsafe-inline" not in csp


def test_the_style_sheet_braces_balance_and_colour_is_never_alone():
    css = "\n".join(_block("css-selectors", "File: style.css") + _block("css-box", "Add") + _block("css-layout", "Add")
                    + _block("css-colour", "Add") + _block("css-print", "Add"))
    assert css.count("{") == css.count("}")
    assert "prefers-color-scheme: dark" in css and "@media print" in css and ".lvl.high::before" in css


def test_recognise_and_defend_only():
    text = json.dumps(css_tutorial.STEPS)
    assert "frame-ancestors 'none'" in text and "X-Frame-Options: DENY" in text and "html.escape" in text
    assert "frame-ancestors (step 10) does nothing in a <meta> CSP" in text
    for ip in re.findall(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", text):
        assert ip.startswith("192.168.56."), ip
    assert "<iframe" not in text                                                # no attack page is built


def test_the_index_has_the_snippets_and_the_whole_tutorial_window():
    c = [e for e in indexkinds.entries() if e["kind"] == "code" and e["url"] == "/tutorials#htmlcss"]
    assert len(c) >= 10 and {"HTML", "CSS"} <= {e["lang"] for e in c}
    assert "'/tutorials#htmlcss': ['/tutorials', 'htmlcss', 'HTML and CSS tutorial']" in INDEX
