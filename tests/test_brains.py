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
