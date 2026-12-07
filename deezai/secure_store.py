# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Encryption at rest for DeezAI data (logs, holding area, board, choices).

- A random 256-bit data key encrypts every record with AES-256-GCM (authenticated, tamper-evident).
- The data key is wrapped by a key derived from your passphrase with scrypt at a high cost
  (n=2^17, r=8, p=1: ~128 MB memory per derivation) - deliberately slow to make guessing very expensive.
- Nothing readable is written to disk while encrypted mode is on.
Requires:  pip install cryptography
"""
import base64
import json
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC = b"AIWK1"
PREFIX = "enc1:"
N, R, P = 2 ** 17, 8, 1


class DataCipher:
    def __init__(self, data_dir):
        self.keyfile = os.path.join(data_dir, "datakey.bin")
        self._key = None

    def exists(self):
        return os.path.exists(self.keyfile)

    @staticmethod
    def _kek(passphrase, salt):
        return Scrypt(salt=salt, length=32, n=N, r=R, p=P).derive(passphrase.encode("utf-8"))

    def create(self, passphrase):
        if len(passphrase) < 12:
            raise ValueError("Use a passphrase of at least 12 characters.")
        if self.exists():
            raise ValueError("Encrypted data mode is already set up.")
        salt, nonce, key = os.urandom(16), os.urandom(12), AESGCM.generate_key(bit_length=256)
        wrapped = AESGCM(self._kek(passphrase, salt)).encrypt(nonce, key, MAGIC)
        with open(self.keyfile, "wb") as fh:
            fh.write(MAGIC + salt + nonce + wrapped)
        try:
            os.chmod(self.keyfile, 0o600)
        except OSError:
            pass
        self._key = bytearray(key)

    def lock(self):
        if isinstance(self._key, bytearray):
            for i in range(len(self._key)):
                self._key[i] = 0
        self._key = None

    def unlock(self, passphrase):
        raw = open(self.keyfile, "rb").read()
        if not raw.startswith(MAGIC):
            raise ValueError("The key file is damaged.")
        salt, nonce, wrapped = raw[5:21], raw[21:33], raw[33:]
        try:
            self._key = bytearray(AESGCM(self._kek(passphrase, salt)).decrypt(nonce, wrapped, MAGIC))
        except Exception:
            raise ValueError("Wrong passphrase.")

    def change_passphrase(self, old, new):
        """Re-wrap the data key under a new passphrase; the records themselves are unchanged."""
        if len(new) < 12:
            raise ValueError("Use a passphrase of at least 12 characters.")
        raw = open(self.keyfile, "rb").read()
        salt, nonce, wrapped = raw[5:21], raw[21:33], raw[33:]
        try:
            key = AESGCM(self._kek(old, salt)).decrypt(nonce, wrapped, MAGIC)
        except Exception:
            raise ValueError("The current passphrase is wrong.")
        salt, nonce = os.urandom(16), os.urandom(12)
        wrapped = AESGCM(self._kek(new, salt)).encrypt(nonce, key, MAGIC)
        tmp = self.keyfile + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(MAGIC + salt + nonce + wrapped)
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, self.keyfile)

    @property
    def ready(self):
        return self._key is not None

    def encrypt(self, text, context=b"aiw"):
        nonce = os.urandom(12)
        return PREFIX + base64.b64encode(nonce + AESGCM(bytes(self._key)).encrypt(nonce, text.encode("utf-8"), context)).decode()

    def decrypt(self, line, context=b"aiw"):
        raw = base64.b64decode(line[len(PREFIX):])
        return AESGCM(bytes(self._key)).decrypt(raw[:12], raw[12:], context).decode("utf-8")

    # JSON files
    def dump(self, path, obj):
        from .core import private_open
        tmp = path + ".tmp"
        with private_open(tmp) as fh:
            fh.write(self.encrypt(json.dumps(obj), context=os.path.basename(path).encode()))
        os.replace(tmp, path)

    def load(self, path):
        text = open(path, encoding="utf-8").read()
        if text.startswith(PREFIX):
            return json.loads(self.decrypt(text, context=os.path.basename(path).encode()))
        return json.loads(text)
