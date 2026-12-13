# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The dashboard in two halves, DashAI and DashMYi, with a switch at the top (FR-219, #74)."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGE = (ROOT / "deezai" / "web" / "dashboard.html").read_text(encoding="utf-8")
AI = ["agents", "models", "learn", "inapp", "tracker", "aicontent", "gpuCard", "meter", "paid", "board", "holding", "helper", "brain"]


def _cards():
    return re.findall(r'<section class="card[^"]*" id="([^"]+)"', PAGE)


def test_the_ai_windows_are_listed_and_everything_else_is_dashmyi():
    listed = re.search(r"const AI = \[([^\]]*)\];", PAGE).group(1)
    assert [x.strip(" '") for x in listed.split(",")] == AI
    assert "holding" in AI                                                                   # it holds back new AI agents (owner, 13 Dec)
    cards = _cards()
    assert all(a in cards for a in AI)                                                     # every AI window still exists
    assert "s.dataset.dashPart = AI.includes(s.id) ? 'ai' : 'myi'" in PAGE                  # not AI = DashMYi, including windows added later
    for myi in ("findingsCard", "normal", "touched", "portsCard", "nearby", "household", "containers", "vms", "cookies", "permlog"):
        assert myi in cards and myi not in AI
    assert "const BOTH = ['verdictCard'];" in PAGE                                          # the verdict is in both halves


def test_the_switch_is_a_real_switch_under_the_verdict_and_not_a_folding_window():
    i, j = PAGE.index('id="verdictCard"'), PAGE.index('id="dashSw"')
    assert i < j < PAGE.index('id="agents"')
    assert '<div class="dashsw" id="dashSw" role="group"' in PAGE                          # a div: common.js folds section[id] and .card[id]
    assert 'role="switch" aria-checked="false"' in PAGE and "setAttribute('aria-checked'" in PAGE
    assert 'data-half="ai">DashAI</button>' in PAGE and 'data-half="myi">DashMYi</button>' in PAGE


def test_the_choice_is_remembered_and_alt_shift_m_flips_it():
    assert "localStorage.getItem('deezai-dash')" in PAGE and "localStorage.setItem('deezai-dash', h)" in PAGE
    assert "e.altKey && e.shiftKey && e.code === 'KeyM'" in PAGE
    assert "data:   {label: 'Download data', key: 'D'" in PAGE                               # why it is not Alt+Shift+D
    keys = re.findall(r"key: '([A-Z])'", PAGE)
    assert "M" not in keys


def test_links_reach_the_other_half_and_popped_out_windows_are_never_hidden():
    assert "addEventListener('hashchange', follow)" in PAGE and "show(s.dataset.dashPart)" in PAGE
    assert "if (q.get('only') || q.get('win') || !sw)" in PAGE
    assert PAGE.count(":not(.float):not(.full)") == 2 and ":not(.full),[data-dash-empty]{display:none!important}" in PAGE                         # the floating helper stays, whichever half
    assert "[data-dash-empty]" in PAGE                                                        # a row with both windows hidden leaves no gap
