# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#73: the Python security tutorial (LabWatch) on the Code editors page, drawn by the shared tutorial renderer."""
import ast
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import py_tutorial  # noqa: E402

from deezai import indexkinds  # noqa: E402

CODE = (ROOT / "deezai" / "web" / "tutorials.html").read_text(encoding="utf-8")
INDEX = (ROOT / "deezai" / "web" / "index.html").read_text(encoding="utf-8")


def _data(block):
    return json.loads(re.search(r'<script type="application/json" id="%s">(.*?)</script>' % block, CODE, re.S).group(1))


def test_page_holds_the_generated_steps():
    assert _data("pyData") == py_tutorial.STEPS                                   # run tools/py_tutorial.py after editing
    assert '<section class="card" id="python"' in CODE and 'id="pyNav"' in CODE and 'id="pyStep"' in CODE
    block = re.search(r'id="pyData">(.*?)</script>', CODE, re.S).group(1)
    assert "<" not in block                                                       # every < written as <: no <script or <!-- inside


def test_every_python_file_in_the_tutorial_parses():
    files = [b for s in py_tutorial.STEPS for b in s["body"] if b[0] == "code" and b[1].startswith("File: ") and b[1].endswith(".py")]
    assert len(files) >= 10
    for b in files:
        ast.parse("\n".join(r[0] for r in b[2]), b[1])


def test_one_renderer_and_bash_keeps_its_ticks():
    assert "function tutorial(cfg) {" in CODE
    assert "tutorial({data: 'btData', step: 'btStep', nav: 'btNav', section: 'bash', key: 'aiw-bash', tick: 'btDone'" in CODE   # unchanged keys
    assert "tutorial({data: 'pyData', step: 'pyStep', nav: 'pyNav', section: 'python', key: 'aiw-py', tick: 'pyDone'" in CODE
    assert "'aiw-bash-done'" not in CODE                                          # no tutorial-specific keys left in the renderer


def test_defensive_and_made_up_only():
    text = json.dumps(py_tutorial.STEPS)
    for ip in re.findall(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", text):
        assert ip.startswith(("192.168.56.", "203.0.113.")), ip                   # the lab range and the range kept for documentation
    assert "Computer Misuse Act" in text and "if not is_lab_address(host):" in text
    assert "html.escape" in text and "compare_digest" in text and "secrets.token_urlsafe" in text


def test_the_index_has_the_python_snippets_and_the_whole_tutorial_window():
    py = [e for e in indexkinds.entries() if e["kind"] == "code" and e["url"] == "/tutorials#python"]
    assert len(py) >= 14 and {e["lang"] for e in py} >= {"Python", "PowerShell"}
    assert "'/tutorials#python': ['/tutorials', 'python', 'Python tutorial']" in INDEX
