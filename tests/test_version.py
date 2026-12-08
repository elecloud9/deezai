# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Check for a new version: only when asked, only with Online lookups on, never downloads or installs."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from deezai import __version__, core, online  # noqa: E402


def _setup(tmp_path, monkeypatch, on, answer=None):
    monkeypatch.setattr(core, "LOG_DIR", str(tmp_path))
    monkeypatch.setattr(core, "ONLINE", on)
    calls = []

    def fake_get(url, limit=0, timeout=0):
        calls.append(url)
        return json.dumps(answer or {})
    monkeypatch.setattr(online, "_get", fake_get)
    return calls


def test_offline_never_asks(tmp_path, monkeypatch):
    calls = _setup(tmp_path, monkeypatch, False)
    r = online.check_version()
    assert calls == [] and "Online lookups are off" in r["error"] and r["current"] == __version__


def test_newer_release_is_reported_and_remembered(tmp_path, monkeypatch):
    calls = _setup(tmp_path, monkeypatch, True, {"tag_name": "v99.0.0", "html_url": "https://github.com/elecloud9/deezai/releases/tag/v99.0.0"})
    r = online.check_version()
    assert calls == [online.RELEASES_API]
    assert r["newer"] is True and r["latest"] == "99.0.0" and r["notes_url"].endswith("v99.0.0")
    monkeypatch.setattr(core, "ONLINE", False)
    assert online.last_version_check()["newer"] is True    # the dashboard reads this without going online


def test_same_or_older_is_not_newer(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, True, {"tag_name": "v0.9.0"})
    assert online.check_version()["newer"] is False


def test_odd_answers_are_refused(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, True, {"tag_name": "nightly", "html_url": "https://evil.example.org/"})
    assert "error" in online.check_version()
    _setup(tmp_path, monkeypatch, True, {"tag_name": "v99.1", "html_url": "https://evil.example.org/x"})
    assert online.check_version()["notes_url"] == online.RELEASES_PAGE    # only link to DeezAI's own releases


def test_version_order():
    assert online._vtuple("v.1.1.1") == (1, 1, 1)
    assert online._vtuple("v1.10.0") > online._vtuple("1.9.9") > online._vtuple("v1.0") > online._vtuple("junk")


def test_routes_and_viewers():
    ui = open(os.path.join(os.path.dirname(online.__file__), "ui.py"), encoding="utf-8").read()
    assert 'path == "/api/version"' in ui and 'path == "/api/version/check"' in ui
    assert "/api/version/check" not in ui.split("VIEWER_OK = ", 1)[1].split("\n", 1)[0]
