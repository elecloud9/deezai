# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deezai import brains, core  # noqa: E402


def setup_module(_):
    core.LOG_DIR = tempfile.mkdtemp()


def test_cloud_needs_consent_and_key_never_returned():
    assert not brains.save({"provider": "claude", "key": "sk-x"})["ok"]
    assert brains.save({"provider": "claude", "key": "sk-secret", "consent": True})["ok"]
    pub = brains.public()
    assert pub["provider"] == "claude" and pub["has_key"]["claude"] and "sk-secret" not in str(pub)


def test_cloud_not_asked_when_offline():
    core.ONLINE = False
    ans, who, note = brains.ask("hi")
    assert ans is None and "Online lookups are off" in note


def test_local_helper_must_be_local():
    assert not brains.save({"provider": "ollama", "url": "http://evil.example:11434"})["ok"]
    assert brains.save({"provider": "builtin"})["ok"]
    assert brains.ask("hi")[0] is None


def test_gemini_retired_model_falls_back_and_errors_are_explained():
    import io
    import urllib.error
    assert brains.save({"provider": "gemini", "model": "gemini-old", "key": "AIzaFAKEKEY123456789", "consent": True})["ok"]
    core.ONLINE = True
    calls = []

    def fake_post(url, body, headers, limit=0):
        calls.append(url)
        if "gemini-old" in url:
            raise urllib.error.HTTPError(url, 404, "nf", {}, io.BytesIO(b'{"error":{"message":"not found"}}'))
        return {"candidates": [{"content": {"parts": [{"text": "Ready."}]}}]}
    real_post, real_pick = brains._post, brains._gemini_pick
    brains._post, brains._gemini_pick = fake_post, lambda hdr: "gemini-new-flash"
    try:
        ans, who, note = brains.ask("hi")
        assert ans == "Ready." and "gemini-new-flash" in who and note is None

        def bad_key(url, body, headers, limit=0):
            raise urllib.error.HTTPError(url, 400, "bad", {}, io.BytesIO(b'{"error":{"message":"API key not valid. AIzaFAKEKEY123456789"}}'))
        brains._post = bad_key
        ans, who, note = brains.ask("hi")
        assert ans is None and "API key was refused" in note and "AIzaFAKE" not in note
    finally:
        brains._post, brains._gemini_pick = real_post, real_pick
        core.ONLINE = False
