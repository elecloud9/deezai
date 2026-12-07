# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""DeezAI key repository and password vault.

- One encrypted file (vault.bin) in the data folder.
- Key from the master password with scrypt (n=2^15, r=8, p=1); data sealed with AES-256-GCM.
- Unlocked key lives only in memory and auto-locks after inactivity.
- Secrets are never logged, exported, shown to the helper, or sent anywhere.
Requires:  pip install cryptography
"""
import base64
import hmac
import json
import os
import re
import secrets
import string
import threading
import time
import uuid
from datetime import datetime, timezone

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    HAVE_CRYPTO = True
except ImportError:      # the rest of DeezAI still works
    HAVE_CRYPTO = False

MAGIC = b"AIWV1"
AUTO_LOCK_SECONDS = 10 * 60
ROTATE_AFTER_DAYS = 90

PROVIDERS = [  # (prefix regex, provider, usual environment variable name)
    (r"^sk-ant-", "Anthropic", "ANTHROPIC_API_KEY"),
    (r"^sk-proj-|^sk-svcacct-|^sk-[A-Za-z0-9]{20,}", "OpenAI", "OPENAI_API_KEY"),
    (r"^AIza[0-9A-Za-z_\-]{30,}", "Google (Gemini)", "GEMINI_API_KEY"),
    (r"^hf_", "Hugging Face", "HF_TOKEN"),
    (r"^gsk_", "Groq", "GROQ_API_KEY"),
    (r"^xai-", "xAI (Grok)", "XAI_API_KEY"),
    (r"^pplx-", "Perplexity", "PERPLEXITY_API_KEY"),
    (r"^sk-or-", "OpenRouter", "OPENROUTER_API_KEY"),
    (r"^r8_", "Replicate", "REPLICATE_API_TOKEN"),
    (r"^ghp_|^github_pat_", "GitHub", "GITHUB_TOKEN"),
]


def _wipe(buf):
    if isinstance(buf, bytearray):
        for i in range(len(buf)):
            buf[i] = 0


def detect_provider(secret):
    for rx, name, env in PROVIDERS:
        if re.match(rx, secret.strip()):
            return name, env
    return None, None


def mask(secret):
    s = secret or ""
    return ("•" * 8 + s[-4:]) if len(s) > 8 else "•" * len(s)


def generate_password(length=20, symbols=True):
    length = max(12, min(int(length), 128))
    alphabet = string.ascii_letters + string.digits + ("!#$%&*+-=?@^_~" if symbols else "")
    while True:
        pw = "".join(secrets.choice(alphabet) for _ in range(length))
        if (any(c.islower() for c in pw) and any(c.isupper() for c in pw) and any(c.isdigit() for c in pw)
                and (not symbols or any(not c.isalnum() for c in pw))):
            return pw


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")


class Vault:
    def __init__(self, path):
        self.path = path
        self._key = None
        self._data = None
        self._salt = None
        self._last = 0.0
        self._lock = threading.Lock()

    # ---- state ----
    def exists(self):
        return os.path.exists(self.path)

    def is_unlocked(self):
        if self._key and time.time() - self._last > AUTO_LOCK_SECONDS:
            self.lock()
        return self._key is not None

    def lock(self):
        _wipe(self._key)
        self._key = None
        self._data = None          # dropped; Python frees it (strings cannot be overwritten in place)

    def _touch(self):
        self._last = time.time()

    # ---- crypto ----
    @staticmethod
    def _derive(password, salt):
        return Scrypt(salt=salt, length=32, n=2 ** 15, r=8, p=1).derive(password.encode("utf-8"))

    def _write(self):
        nonce = os.urandom(12)
        blob = AESGCM(bytes(self._key)).encrypt(nonce, json.dumps(self._data).encode("utf-8"), MAGIC)
        tmp = self.path + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(MAGIC + self._salt + nonce + blob)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, self.path)

    def create(self, password):
        if not HAVE_CRYPTO:
            return False, "The vault needs the cryptography package:  pip install cryptography"
        if self.exists():
            return False, "A vault already exists."
        if len(password) < 12:
            return False, "Use a master password of at least 12 characters."
        with self._lock:
            self._salt = os.urandom(16)
            self._key = bytearray(self._derive(password, self._salt))
            self._data = {"created": _now(), "entries": []}
            self._write()
            self._touch()
        return True, "Vault created and unlocked."

    def unlock(self, password):
        if not HAVE_CRYPTO:
            return False, "The vault needs the cryptography package:  pip install cryptography"
        try:
            raw = open(self.path, "rb").read()
        except OSError:
            return False, "No vault yet."
        if not raw.startswith(MAGIC) or len(raw) < len(MAGIC) + 28:
            return False, "The vault file is damaged."
        salt, nonce, blob = raw[5:21], raw[21:33], raw[33:]
        key = bytearray(self._derive(password, salt))
        del password
        try:
            data = json.loads(AESGCM(bytes(key)).decrypt(nonce, blob, MAGIC))
        except Exception:
            _wipe(key)
            return False, "Wrong master password."
        with self._lock:
            self._salt, self._key, self._data = salt, key, data
            self._touch()
        return True, "Vault unlocked."

    def change_password(self, old, new):
        """Re-seal the vault under a new master password (new salt, new key)."""
        if not self.is_unlocked():
            return False, "Unlock the vault first."
        if len(new) < 12:
            return False, "Use a new master password of at least 12 characters."
        check = bytearray(self._derive(old, self._salt))
        same = hmac.compare_digest(bytes(check), bytes(self._key))
        _wipe(check)
        if not same:
            return False, "The current master password is wrong."
        with self._lock:
            old_key = self._key
            self._salt = os.urandom(16)
            self._key = bytearray(self._derive(new, self._salt))
            self._write()
            _wipe(old_key)
            self._touch()
        return True, "Master password changed."

    # ---- entries ----
    def _need(self):
        if not self.is_unlocked():
            raise PermissionError("Vault is locked.")
        self._touch()

    def list(self):
        self._need()
        out = []
        for e in self._data["entries"]:
            age = None
            try:
                age = (datetime.now(timezone.utc) - datetime.strptime(e.get("rotated") or e["created"], "%Y-%m-%d %H:%M")
                       .replace(tzinfo=timezone.utc)).days
            except Exception:
                pass
            out.append({k: v for k, v in e.items() if k != "secret"} | {
                "masked": mask(e.get("secret", "")), "age_days": age,
                "rotate": e["type"] == "api_key" and age is not None and age >= ROTATE_AFTER_DAYS})
        return out

    def add(self, entry):
        self._need()
        secret = str(entry.get("secret", ""))
        if not secret:
            raise ValueError("Nothing to store.")
        kind = entry.get("type") if entry.get("type") in ("api_key", "password", "note", "snippet") else "password"
        prov, env = detect_provider(secret) if kind == "api_key" else (None, None)
        e = {"id": uuid.uuid4().hex[:12], "type": kind, "name": str(entry.get("name") or prov or "Untitled")[:80],
             "provider": str(entry.get("provider") or prov or "")[:60], "env": str(entry.get("env") or env or "")[:60],
             "username": str(entry.get("username", ""))[:120], "url": str(entry.get("url", ""))[:300],
             "agent": str(entry.get("agent", ""))[:80], "notes": str(entry.get("notes", ""))[:1000],
             "language": str(entry.get("language", ""))[:20] if kind == "snippet" else "",
             "secret": secret[:100_000] if kind == "snippet" else secret[:4096], "created": _now(), "rotated": None}
        with self._lock:
            self._data["entries"].append(e)
            self._write()
        return {k: v for k, v in e.items() if k != "secret"} | {"masked": mask(secret)}

    def reveal(self, entry_id):
        self._need()
        for e in self._data["entries"]:
            if e["id"] == entry_id:
                return e["secret"]
        raise KeyError("Not found.")

    def update_secret(self, entry_id, secret):
        self._need()
        with self._lock:
            for e in self._data["entries"]:
                if e["id"] == entry_id:
                    e["secret"], e["rotated"] = str(secret)[:4096], _now()
                    self._write()
                    return True
        raise KeyError("Not found.")

    def delete(self, entry_id):
        self._need()
        with self._lock:
            before = len(self._data["entries"])
            self._data["entries"] = [e for e in self._data["entries"] if e["id"] != entry_id]
            if len(self._data["entries"]) == before:
                raise KeyError("Not found.")
            self._write()
        return True

    def key_usage(self, env_names_in_use):
        """Which stored keys an agent appears to use, by environment variable NAME only."""
        self._need()
        out = []
        for e in self._data["entries"]:
            if e["type"] == "api_key" and e.get("env"):
                users = sorted(a for a, names in env_names_in_use.items() if e["env"] in names)
                out.append({"id": e["id"], "name": e["name"], "env": e["env"], "agents": users})
        return out

    def backup_bytes(self):
        """The encrypted file as-is (safe to store elsewhere; useless without the master password)."""
        return open(self.path, "rb").read()


def b64(data):
    return base64.b64encode(data).decode()
