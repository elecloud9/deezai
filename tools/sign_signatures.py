# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Publisher tool for signed AI-tool list updates.

  python tools/sign_signatures.py --new-key            # once: makes your signing key pair
  python tools/sign_signatures.py update.json          # writes update.json.sig

The PRIVATE key is written to ~/.deezai_signing_key (owner-only). Keep it off GitHub and back it up.
The PUBLIC key goes to deezai/publisher_key.pub, which you commit, so every copy of DeezAI
can check that updates really come from you.
"""
import os
import sys

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIV = os.path.expanduser("~/.deezai_signing_key")
PUB = os.path.join(HERE, "deezai", "publisher_key.pub")


def new_key():
    if os.path.exists(PRIV):
        sys.exit(f"{PRIV} already exists - refusing to overwrite your signing key.")
    k = Ed25519PrivateKey.generate()
    pw = os.environ.get("AIW_SIGNING_PASSPHRASE")
    enc = serialization.BestAvailableEncryption(pw.encode()) if pw else serialization.NoEncryption()
    fd = os.open(PRIV, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, enc))
    with open(PUB, "wb") as fh:
        fh.write(k.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo))
    print(f"Private key: {PRIV} (keep secret)\nPublic key:  {PUB} (commit this)")


def sign(path):
    pw = os.environ.get("AIW_SIGNING_PASSPHRASE")
    with open(PRIV, "rb") as fh:
        k = serialization.load_pem_private_key(fh.read(), password=pw.encode() if pw else None)
    data = open(path, "rb").read()
    with open(path + ".sig", "wb") as fh:
        fh.write(k.sign(data))
    print(f"Signed: {path}.sig")


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--new-key":
        new_key()
    elif len(sys.argv) == 2:
        sign(sys.argv[1])
    else:
        print(__doc__)
