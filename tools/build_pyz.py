# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Build dist/deezai.pyz: one file you can download and run with  python deezai.pyz --once
Third-party libraries (psutil, openpyxl, cryptography) are not bundled; --once fetches them temporarily."""
import os
import shutil
import tempfile
import zipapp

here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(here, "dist"), exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    shutil.copytree(os.path.join(here, "deezai"), os.path.join(tmp, "deezai"),
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    with open(os.path.join(tmp, "__main__.py"), "w") as fh:
        fh.write("from deezai.cli import main\nmain()\n")
    out = os.path.join(here, "dist", "deezai.pyz")
    zipapp.create_archive(tmp, out, interpreter="/usr/bin/env python3", compressed=True)
print("built", out, os.path.getsize(out), "bytes")
