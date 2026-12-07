# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deezai import chats, core  # noqa: E402


def test_save_list_update_delete():
    core.LOG_DIR = tempfile.mkdtemp()
    assert not chats.save([])["ok"]
    r = chats.save([{"who": "me", "text": "What is a finding?"}, {"who": "bot", "text": "A thing DeezAI noticed.", "by": "Gemini"},
                    {"who": "evil", "text": "dropped"}])
    assert r["ok"] and r["title"] == "What is a finding?"
    c = chats.get(r["id"])
    assert len(c["msgs"]) == 2 and c["msgs"][1]["by"] == "Gemini"
    assert chats.save(c["msgs"] + [{"who": "me", "text": "thanks"}], cid=r["id"])["id"] == r["id"]
    assert chats.listing()[0]["count"] == 3 and len(chats.listing()) == 1
    assert chats.delete(r["id"])["ok"] and chats.listing() == []
