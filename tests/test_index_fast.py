# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#102: the Index opens at once from the top menu, and has the AI helper."""
import json
import pathlib

from deezai import infoindex

WEB = pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web"
JS = (WEB / "common.js").read_text(encoding="utf-8")
PAGE = (WEB / "index.html").read_text(encoding="utf-8")
UI = (WEB.parent / "ui.py").read_text(encoding="utf-8")


def test_ready_made_json_is_built_once_and_warmed_at_start():
    infoindex.warm()
    for lab in (False, True):
        a = infoindex.index_json(lab)
        assert a is infoindex.index_json(lab)                                    # the same text again: no rebuild, no re-encoding
        assert json.loads(a)["az"]
    assert 'threading.Thread(target=infoindex.warm, name="index-warm", daemon=True).start()' in UI
    assert 'self._ok(infoindex.index_json(aw.sec_ok(self.headers.get("X-Sec"))))' in UI


def test_the_index_is_prerendered_from_links_to_it():
    first_block = JS[:JS.index("\n})();\n")]                                     # inside the block where PAGE and NONCE exist
    assert "const NONCE = (document.currentScript && document.currentScript.nonce) || '';" in first_block
    assert "s.type = 'speculationrules'; s.nonce = NONCE;" in first_block
    assert "{prerender: [{where: {href_matches: {pathname: '/index'}}, eagerness: 'moderate'}]}" in first_block
    assert "PAGE !== '/index'" in first_block                                    # only the Index, which changes nothing when loaded


def test_the_helper_shows_on_the_index_but_not_the_bottom_bar():
    rule = next(line for line in PAGE.splitlines() if "body.idx-universe #dzDock" in line)
    assert "#dzHelpBtn" not in rule and "#dzHelp," not in rule
    assert "body.idx-view #dzHelpBtn,body.idx-view #dzHelp{display:none!important}" in PAGE
