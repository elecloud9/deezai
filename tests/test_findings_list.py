# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The findings list (Needs a look, Worth knowing, For info): a clear close button, and dark mode all the way through (#76)."""
import pathlib

PAGE = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "dashboard.html").read_text(encoding="utf-8")


def test_the_list_has_a_clear_close_button_and_closes_from_outside():
    assert '<button type="button" id="lvClose" aria-label="Close this list">✕ Close</button>' in PAGE
    assert "#lvClose{display:inline-flex" in PAGE and "background:#0E7C86;color:#fff" in PAGE          # filled, not a plain outline
    assert "[data-theme=dark] #lvDlg #lvClose{background:#5FD3E8!important" in PAGE                   # still stands out on the dark list
    assert "if (e.target === $('lvDlg')) $('lvDlg').close();" in PAGE                                 # a click on the dimmed page closes it
    assert "#lvDlg::backdrop{background:rgba(8,14,16,.62)" in PAGE


def test_the_select_bar_follows_dark_mode():
    assert "background:var(--card,#fff);border-bottom:1px solid var(--line2)}.bulkbar" not in PAGE     # --card is not set here, so it was always white
    assert "[data-theme=dark] .bulkbar{background:#162124}" in PAGE
    assert "[data-theme=dark] #lvDlg," in PAGE                                                          # the list itself is dark too


def test_clear_this_list_sets_everything_aside_for_30_days_and_deletes_nothing():
    assert "Clear this list (${clearable.length})" in PAGE
    assert "items.filter(f => f.section !== 'holding' && !f.ack)" in PAGE                                # Needs a look, Worth knowing and For info
    assert "note: 'Cleared from the list', days: 30" in PAGE and "post('/api/ack-many'" in PAGE            # an acknowledgement, kept in the history
    assert "i += 300" in PAGE                                                                               # the server's limit per request
    assert "if (w !== 'Acknowledged' && clearable.length)" in PAGE
    from deezai import acks
    assert acks.MAX_BULK == 300 and 30 in acks.REVIEW_DAYS and "For info" in acks.RANK                     # For info can be set aside too
