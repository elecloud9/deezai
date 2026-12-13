# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""DeezAI opens as a full-screen program, with no browser header, when started from the exe (FR-214)."""
import pathlib
import subprocess
import sys

from deezai import ui

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_the_command_is_a_list_that_asks_for_an_app_window_in_full_screen():
    cmd = ui._full_window_args("chrome", "http://127.0.0.1:8765/")
    assert cmd == ["chrome", "--app=http://127.0.0.1:8765/", "--start-fullscreen"]


def test_it_opens_chrome_or_edge_when_found_and_falls_back_to_the_browser_when_not(monkeypatch):
    started, opened = [], []
    monkeypatch.setattr(subprocess, "Popen", lambda cmd, **kw: started.append((cmd, kw)))
    import webbrowser
    monkeypatch.setattr(webbrowser, "open", lambda u: opened.append(u))

    monkeypatch.setattr(ui, "_app_browser", lambda: "/usr/bin/chromium")
    ui._open_full("http://127.0.0.1:8765/")
    assert started and started[0][0][0] == "/usr/bin/chromium" and not opened
    assert "shell" not in started[0][1]                                    # never a shell string

    started.clear()
    monkeypatch.setattr(ui, "_app_browser", lambda: None)
    ui._open_full("http://127.0.0.1:8765/")
    assert not started and opened == ["http://127.0.0.1:8765/"]            # no Chrome or Edge: the normal browser

    opened.clear()
    monkeypatch.setattr(ui, "_app_browser", lambda: "/usr/bin/chromium")
    def boom(cmd, **kw):
        raise OSError("will not start")
    monkeypatch.setattr(subprocess, "Popen", boom)
    ui._open_full("http://127.0.0.1:8765/")
    assert opened == ["http://127.0.0.1:8765/"]                            # a browser that will not start still ends in a dashboard


def test_only_the_built_program_and_the_window_option_open_a_window():
    launcher = (ROOT / "deezai.py").read_text(encoding="utf-8")
    assert 'sys.argv += ["--ui", "--window"]' in launcher and 'getattr(sys, "frozen", False)' in launcher
    src = (ROOT / "deezai" / "ui.py").read_text(encoding="utf-8")
    assert 'os.environ.get("AIW_OPEN_WINDOW") and not proxied' in src       # not for a hosted copy
    cli = (ROOT / "deezai" / "cli.py").read_text(encoding="utf-8")
    assert '"--window"' in cli and 'os.environ["AIW_OPEN_WINDOW"] = "1"' in cli
    out = subprocess.run([sys.executable, str(ROOT / "deezai.py"), "--help"], capture_output=True, text=True, timeout=60).stdout
    assert "--window" in out


def test_sign_in_suggests_f11_only_while_the_browser_bars_show():
    page = (ROOT / "deezai" / "web" / "signin.html").read_text(encoding="utf-8")
    assert 'id="fsHint" hidden' in page and "<kbd>F11</kbd>" in page and "Press it again to come out" in page
    assert "document.fullscreenElement" in page and "(pointer:fine)" in page and "addEventListener('resize', fsHint)" in page
