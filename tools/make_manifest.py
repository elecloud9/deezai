# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Release integrity for DeezAI.

  python tools/make_manifest.py --check                 self-audit only; exit 1 if any forbidden call is found (CI)
  python tools/make_manifest.py [--version v1.2.0]      write deezai/MANIFEST.json and deezai/AUDIT.json (builds do this)
  python tools/make_manifest.py --sign publisher.pem    also sign MANIFEST.json -> deezai/MANIFEST.sig (Ed25519)
  python tools/make_manifest.py --sums dist             write dist/SHA256SUMS.txt for every release file

The private signing key never goes in the repository. Keep it offline; the public half is deezai/publisher_key.pub.
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from deezai import selfcheck  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--version", default="")
    ap.add_argument("--sign", metavar="PRIVATE_KEY_PEM")
    ap.add_argument("--sums", metavar="FOLDER")
    a = ap.parse_args()
    files = selfcheck._files()
    audit = selfcheck.audit(files)
    if audit["forbidden"]:
        for f in audit["forbidden"]:
            print(f"FORBIDDEN {f['where']}: {f['what']}")
        sys.exit(1)
    print(f"self-audit OK: {audit['python_files']} Python files, no forbidden calls; "
          f"{len(audit['programs'])} programs, {len(audit['network'])} network modules listed")
    if a.check:
        return
    if a.sums:
        out = []
        for name in sorted(os.listdir(a.sums)):
            path = os.path.join(a.sums, name)
            if os.path.isfile(path) and name != "SHA256SUMS.txt":
                with open(path, "rb") as fh:
                    out.append(f"{hashlib.sha256(fh.read()).hexdigest()}  {name}")
        with open(os.path.join(a.sums, "SHA256SUMS.txt"), "w") as fh:
            fh.write("\n".join(out) + "\n")
        print(f"wrote {len(out)} fingerprints to {a.sums}/SHA256SUMS.txt")
        return
    pkg = os.path.join(HERE, "deezai")
    raw = json.dumps(selfcheck.manifest(files, a.version), indent=1, sort_keys=True).encode()
    with open(os.path.join(pkg, "MANIFEST.json"), "wb") as fh:
        fh.write(raw)
    with open(os.path.join(pkg, "AUDIT.json"), "w") as fh:
        json.dump(audit, fh)
    print(f"wrote deezai/MANIFEST.json ({len(files)} files) and deezai/AUDIT.json")
    if a.sign:
        from cryptography.hazmat.primitives.serialization import load_pem_private_key
        with open(a.sign, "rb") as fh:
            key = load_pem_private_key(fh.read(), password=None)
        with open(os.path.join(pkg, "MANIFEST.sig"), "wb") as fh:
            fh.write(key.sign(raw))
        print("signed: deezai/MANIFEST.sig")


if __name__ == "__main__":
    main()
