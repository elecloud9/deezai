# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#73: the C# security tutorial (LogonCheck) on the Code editors page."""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import cs_tutorial  # noqa: E402

from deezai import indexkinds, sitemap  # noqa: E402

CODE = (ROOT / "deezai" / "web" / "tutorials.html").read_text(encoding="utf-8")
INDEX = (ROOT / "deezai" / "web" / "index.html").read_text(encoding="utf-8")
ALL_CS = "\n".join(list(cs_tutorial.FILES.values()) + list(cs_tutorial.PROGRAMS.values()))


def test_page_holds_the_generated_steps():
    raw = re.search(r'<script type="application/json" id="csData">(.*?)</script>', CODE, re.S).group(1)
    assert json.loads(raw) == cs_tutorial.STEPS and "<" not in raw
    assert '<section class="card" id="csharp"' in CODE
    assert "tutorial({data: 'csData', step: 'csStep', nav: 'csNav', section: 'csharp', key: 'aiw-cs', tick: 'csDone'" in CODE


def test_every_file_shown_matches_the_tested_source():
    shown = {s["id"]: [b for b in s["body"] if b[0] == "code"] for s in cs_tutorial.STEPS}
    flat = ["\n".join(r[0] for r in b[2]) for bs in shown.values() for b in bs]
    for src in list(cs_tutorial.FILES.values()) + list(cs_tutorial.PROGRAMS.values()):
        assert src.strip() in flat                                            # the page shows exactly what was compiled


def test_braces_balance_and_course_order():
    for name, src in {**cs_tutorial.FILES, **cs_tutorial.PROGRAMS}.items():
        code = re.sub(r'\$?"(?:[^"\\]|\\.)*"', '""', src)                     # ignore braces inside strings
        assert code.count("{") == code.count("}"), name
    parts = [s["part"] for s in cs_tutorial.STEPS]
    assert parts[0].startswith("A. Think in objects") and parts[-1] == "Quick reference"


def test_safe_by_design():
    assert "FixedTimeEquals" in ALL_CS and "Pbkdf2" in ALL_CS and "600_000" in ALL_CS
    assert "StartsWith(baseDir" in ALL_CS and "TryParse" in ALL_CS
    for bad in ("Process.Start", "MD5", "SHA1", "HttpClient", "Assembly.Load", "BinaryFormatter"):
        assert bad not in ALL_CS, bad
    text = json.dumps(cs_tutorial.STEPS) + cs_tutorial.LOGONS
    for ip in re.findall(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", text):
        assert ip.startswith("192.168.56."), ip


def test_the_final_output_matches_the_made_up_log():
    rows = cs_tutorial.LOGONS.splitlines()[1:]
    good = [r for r in rows if r.count(",") == 3]
    out = next(b[1] for s in cs_tutorial.STEPS if s["id"] == "cs-all" for b in s["body"] if b[0] == "out")
    assert out.startswith(f"Read {len(good)} events ({len(rows) - len(good)} bad line skipped).")
    fails = sum(1 for r in good if r.endswith("192.168.56.99,4625"))
    assert f"{fails} failed sign-ins from 192.168.56.99" in out and "03:12" in out


def test_search_menu_and_index():
    assert "/tutorials#csharp" in json.dumps(sitemap.__dict__.get("PAGES") or sitemap.__dict__.get("SITEMAP") or (ROOT / "deezai" / "sitemap.py").read_text(encoding="utf-8"))
    assert "['C# security tutorial', '/tutorials#csharp']" in (ROOT / "deezai" / "web" / "common.js").read_text(encoding="utf-8")
    c = [e for e in indexkinds.entries() if e["kind"] == "code" and e["url"] == "/tutorials#csharp"]
    assert len(c) >= 10 and "C#" in {e["lang"] for e in c}
    assert "'/tutorials#csharp': ['/tutorials', 'csharp', 'C# tutorial']" in INDEX
