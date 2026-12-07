# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Build a one-file DeezAI program for this operating system with PyInstaller.

  pip install pyinstaller -r requirements.txt
  python tools/build_installer.py          # -> dist/DeezAI(.exe)
Run it on each system you want a build for (Windows, Linux); CI builds both.
The program includes the dashboard pages and needs no Python on the target computer.
"""
import os
import platform
import subprocess
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sep = ";" if os.name == "nt" else ":"
name = "DeezAI"
cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--name", name,
       "--add-data", f"{os.path.join(HERE, 'deezai', 'web')}{sep}deezai/web",
       *[x for f in ("MANIFEST.json", "MANIFEST.sig", "AUDIT.json", "publisher_key.pub") if os.path.exists(os.path.join(HERE, "deezai", f))
         for x in ("--add-data", f"{os.path.join(HERE, 'deezai', f)}{sep}deezai")],
       "--collect-submodules", "deezai",
       "--hidden-import", "openpyxl", "--hidden-import", "cryptography",
       "--distpath", os.path.join(HERE, "dist"), "--workpath", os.path.join(HERE, "build"), "--specpath", os.path.join(HERE, "build"),
       os.path.join(HERE, "deezai.py")]
icon = os.path.join(HERE, "docs", "brand", "deezai.ico")
if os.name == "nt" and os.path.exists(icon):
    cmd += ["--icon", icon]
print(" ".join(cmd))
subprocess.run(cmd, check=True)
out = os.path.join(HERE, "dist", name + (".exe" if os.name == "nt" else ""))
print(f"built {out} ({os.path.getsize(out) // 1_000_000} MB) for {platform.system()} {platform.machine()}")
