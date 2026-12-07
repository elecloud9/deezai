# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
import json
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

    def fake_post(url, body, headers, limit=0, timeout=None):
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


def test_gemini_busy_retries_then_uses_lighter_model():
    import io
    import urllib.error
    assert brains.save({"provider": "gemini", "model": "gemini-flash-latest", "key": "AIzaFAKEKEY123456789", "consent": True})["ok"]
    core.ONLINE = True
    seen = []

    def busy(url, body, headers, limit=0):
        seen.append(url)
        if "flash-latest" in url:
            raise urllib.error.HTTPError(url, 503, "busy", {}, io.BytesIO(b'{"error":{"message":"high demand"}}'))
        return {"candidates": [{"content": {"parts": [{"text": "Hi."}]}}]}
    real = brains._post, brains._gemini_pick, brains.RETRY_WAIT
    brains._post, brains.RETRY_WAIT = busy, 0
    brains._gemini_pick = lambda hdr, avoid=None, lite=False: "gemini-x-flash-lite" if lite else None
    try:
        ans, who, note = brains.ask("hi")
        assert ans == "Hi." and "flash-lite" in who and sum("flash-latest" in u for u in seen) == 2
    finally:
        brains._post, brains._gemini_pick, brains.RETRY_WAIT = real
        core.ONLINE = False


def test_backup_answers_when_main_fails_and_only_listed_models_download():
    assert brains.save({"provider": "gemini", "model": "gemini-flash-latest", "key": "AIzaFAKEKEY123456789", "consent": True})["ok"]
    assert brains.save_backup({"provider": "ollama", "model": "qwen2.5:0.5b"})["ok"]
    assert brains.settings()["backup"]["model"] == "qwen2.5:0.5b"
    core.ONLINE = False                      # main (cloud) cannot be asked; backup on this computer can
    real = brains._post
    brains._post = lambda url, body, headers, limit=0, timeout=None: {"response": "Local hello."}
    try:
        ans, who, note = brains.ask("hi")
        assert ans == "Local hello." and "(backup)" in who and "Online lookups are off" in note
    finally:
        brains._post = real
    assert not brains.save_backup({"provider": "openai", "consent": True})["ok"]          # no key saved for it
    assert not brains.pull("some-huge-model:70b")["ok"]
    assert brains.save({"provider": "gemini", "model": "x", "consent": True})["ok"]
    assert brains.settings()["backup"]["provider"] == "ollama"                              # saving main keeps the backup


def test_dial_counts_a_model_server_the_helper_can_see():
    from deezai import agents
    real = brains.local_models
    brains.local_models = lambda: {"ollama": ["llama3.2:latest", "qwen2.5:0.5b", "gemma3:1b"], "lmstudio": None}
    try:
        inst = {a["name"]: a for a in agents.installed_agents()}
        assert inst["Ollama local LLM"]["serving"] == ["llama3.2:latest", "qwen2.5:0.5b", "gemma3:1b"]
        names = {m["name"] for m in agents.local_models() if m["source"] == "Ollama"}
        assert {"llama3.2:latest", "qwen2.5:0.5b", "gemma3:1b"} <= names
    finally:
        brains.local_models = real


def test_dial_lists_cloud_ais_with_keys():
    assert brains.save({"provider": "claude", "key": "sk-ant-x", "consent": True})["ok"]
    assert brains.save({"provider": "gemini", "key": "AIzaFAKEKEY123456789", "consent": True})["ok"]
    names = {e["name"]: e for e in brains.in_use()}
    assert "Gemini (Google) (DeezAI helper)" in names and "Claude (Anthropic) (key saved)" in names
    assert all(e["kind"] == "cloud-helper" for e in names.values())


def test_local_model_server_is_reached_without_a_proxy(monkeypatch):
    """A system or university proxy must not make DeezAI think Ollama is not running."""
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            b = json.dumps({"models": [{"name": "gemma3:1b"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        for k in ("NO_PROXY", "no_proxy"):
            monkeypatch.delenv(k, raising=False)
        monkeypatch.setenv("HTTP_PROXY", "http://10.255.255.1:9")
        monkeypatch.setenv("http_proxy", "http://10.255.255.1:9")
        url = f"http://127.0.0.1:{srv.server_address[1]}"
        assert brains._get(url + "/api/tags")["models"][0]["name"] == "gemma3:1b"
        assert brains.save({"provider": "ollama", "model": "gemma3:1b", "url": url})["ok"]
        chk = brains.ollama_check()
        assert chk["state"] == "ok" and "1 model" in chk["message"]
    finally:
        srv.shutdown()
        srv.server_close()
    chk = brains.ollama_check()                     # nothing listening any more
    assert chk["state"] in ("not_running", "starting") and "Check again" in chk["message"]
    assert "ollama_check" in brains.public()


def test_ollama_uses_a_downloaded_model_when_the_chosen_one_is_missing(monkeypatch):
    seen = {}
    monkeypatch.setattr(brains, "_get", lambda url, timeout=3: {"models": [{"name": "qwen2.5:0.5b"}, {"name": "gemma3:1b"}]})

    def fake_post(url, body, headers, limit=2_000_000, timeout=None):
        seen["model"] = body["model"]
        return {"response": "ready"}
    monkeypatch.setattr(brains, "_post", fake_post)
    assert brains.save({"provider": "ollama", "model": "llama3.2"})["ok"]     # the old default, never downloaded
    ans, who, note = brains.ask("hi")
    assert ans == "ready" and seen["model"] == "gemma3:1b" and "gemma3:1b" in who
    assert brains.ollama_model("qwen2.5:0.5b") == "qwen2.5:0.5b"            # a downloaded choice is kept
    assert brains.public()["ollama_using"] == "gemma3:1b"


def test_helper_knows_who_it_is(monkeypatch):
    """A small model guessed it was Claude: identity now comes from the settings, and each model is told its real name."""
    seen = {}
    monkeypatch.setattr(brains, "_get", lambda url, timeout=3: {"models": [{"name": "gemma3:1b"}]})

    def fake_post(url, body, headers, limit=0, timeout=None):
        seen["prompt"] = body.get("prompt", "")
        return {"response": "ok"}
    monkeypatch.setattr(brains, "_post", fake_post)
    monkeypatch.setattr(brains.core, "ONLINE", True)
    assert brains.save({"provider": "openai", "model": "mistral-small-latest", "consent": True})["ok"]     # cloud, but no key saved
    assert brains.save_backup({"provider": "ollama", "model": "gemma3:1b"})["ok"]
    w = brains.who_answers("/")
    assert "no API key" in w["why"] and "OpenAI" in w["main"]["name"]
    assert w["backup"] and "gemma3:1b" in w["answering"]["name"]
    ans, who, note = brains.ask("Model: {DZ_WHO}. Question: hi")
    assert ans == "ok" and "(backup)" in who                  # the backup answered, and was told its own name, not Mistral's
    assert "gemma3:1b" in seen["prompt"] and "OpenAI" not in seen["prompt"].split("Question")[0]


def test_pasted_keys_are_cleaned_and_test_shows_the_real_reason(monkeypatch):
    assert brains.clean_key("  abc123\n") == "abc123"
    assert brains.clean_key('"abc 123"') == "abc123"
    assert brains.clean_key("Bearer abc123") == "abc123"
    import io
    import urllib.error

    def refuse(url, body, headers, limit=0, timeout=None):
        raise urllib.error.HTTPError(url, 401, "Unauthorized", {}, io.BytesIO(b'{"message": "Unauthorized"}'))
    monkeypatch.setattr(brains, "_post", refuse)
    monkeypatch.setattr(brains.core, "ONLINE", True)
    assert brains.save({"provider": "openai", "model": "mistral-small-latest", "consent": True, "key": "  k3y\n"})["ok"]
    assert brains.settings()["_keys"]["openai"] == "k3y"
    r = brains.test_main()                                   # Mistral alone: its refusal shows, not the backup's answer
    assert not r["ok"] and "refused" in r["note"] and "Copy the key again" in r["fix"]


def test_network_block_is_not_called_a_bad_key():
    assert "internet" in brains.fix_for("Could not reach Mistral (Tunnel connection failed: 403 Forbidden)")
    assert "Copy the key again" in brains.fix_for("Mistral did not answer: the API key was refused (Unauthorized)")


def test_retired_model_name_switches_to_one_the_key_can_use(monkeypatch):
    import io
    import urllib.error
    asked = []

    def post(url, body, headers, limit=0, timeout=None):
        asked.append(body.get("model"))
        if body.get("model") == "mistral-small-latest":
            raise urllib.error.HTTPError(url, 400, "Bad Request", {}, io.BytesIO(b'{"message": "Invalid model: mistral-small-latest"}'))
        return {"choices": [{"message": {"content": "Ready."}}]}

    class R(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    models = {"data": [{"id": "mistral-embed", "capabilities": {"completion_chat": False}},
                       {"id": "mistral-medium-2508", "capabilities": {"completion_chat": True}},
                       {"id": "mistral-small-2506", "capabilities": {"completion_chat": True}}]}
    monkeypatch.setattr(brains, "_post", post)
    monkeypatch.setattr(brains.urllib.request, "urlopen", lambda req, timeout=0: R(json.dumps(models).encode()))
    monkeypatch.setattr(brains.core, "ONLINE", True)
    assert brains.save({"provider": "openai", "model": "mistral-small-latest", "consent": True, "key": "k"})["ok"]
    r = brains.test_main()
    assert r["ok"] and asked == ["mistral-small-latest", "mistral-small-2506"] and "switched" in r["note"]
    assert brains.settings()["model"] == "mistral-small-2506"               # kept for next time


def test_no_plan_error_says_choose_a_plan():
    assert "Billing" in brains.fix_for("OpenAI did not answer: error 402 (You need a subscription to access this API.)")


def test_free_plan_402_tries_models_the_plan_includes(monkeypatch):
    import io
    import urllib.error
    asked = []
    free = {"ministral-8b-latest"}

    def post(url, body, headers, limit=0, timeout=None):
        asked.append(body.get("model"))
        if body.get("model") not in free:
            raise urllib.error.HTTPError(url, 402, "Payment Required", {}, io.BytesIO(b'{"message": "You need a subscription to access this API."}'))
        return {"choices": [{"message": {"content": "Ready."}}]}

    class R(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    models = {"data": [{"id": m, "capabilities": {"completion_chat": True}} for m in
                       ("mistral-small-2506", "ministral-8b-latest", "mistral-large-latest")]}
    monkeypatch.setattr(brains, "_post", post)
    monkeypatch.setattr(brains.urllib.request, "urlopen", lambda req, timeout=0: R(json.dumps(models).encode()))
    monkeypatch.setattr(brains.core, "ONLINE", True)
    assert brains.save({"provider": "openai", "model": "mistral-small-latest", "consent": True, "key": "k"})["ok"]
    r = brains.test_main()
    assert r["ok"] and asked[-1] == "ministral-8b-latest" and len(asked) <= 5
    assert brains.settings()["model"] == "ministral-8b-latest"


def test_old_mistral_settings_move_to_the_backup_and_its_key_is_deleted():
    """Mistral was removed as a helper: anyone who chose it moves to their backup, and the saved key is wiped."""
    from deezai import core
    core._jdump(os.path.join(core.LOG_DIR, "helper_brain.json"),
                {"provider": "mistral", "model": "mistral-small-latest", "consent": True, "backup": {"provider": "ollama", "model": "gemma3:1b"}})
    core._jdump(os.path.join(core.LOG_DIR, "helper_keys.json"), {"mistral": "secret", "openai": "keep"})
    s = brains.settings()
    assert s["provider"] == "ollama" and s["model"] == "gemma3:1b"
    assert "mistral" not in brains.PROVIDERS and "mistral" not in brains.KEY_GUIDES
    keys = core._jload(os.path.join(core.LOG_DIR, "helper_keys.json"), {})
    assert keys == {"openai": "keep"}
    assert not brains.save({"provider": "mistral", "model": "x"})["ok"]
