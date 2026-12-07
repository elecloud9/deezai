# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""What kind of code an AI program is: the language or runtime behind it (read-only).

Looks at the program's command line first (python, node, java, a .py/.ts script ...), then at the start
of the program file for build markers (Go, Rust, .NET, Electron, Bun/Deno/Node single-file apps).
Results are cached per file, so each file is read at most once per run.
"""
import os
import re

from .core import psutil

READ = 24 * 1024 * 1024
_cache = {}

RUNTIMES = [  # (regex on the program's own file name, label)
    (r"^python(\d+(\.\d+)*)?w?(\.exe)?$|^pythonw?\d*\.exe$|^py(\.exe)?$", "Python"),
    (r"^node(\.exe)?$|^nodejs$", "Node.js"),
    (r"^bun(\.exe)?$", "Bun (JavaScript/TypeScript)"),
    (r"^deno(\.exe)?$", "Deno (JavaScript/TypeScript)"),
    (r"^javaw?(\.exe)?$", "Java"),
    (r"^dotnet(\.exe)?$", ".NET"),
    (r"^ruby(\.exe)?$", "Ruby"),
    (r"^php(\d[\d.]*)?(\.exe)?$", "PHP"),
    (r"^perl(\.exe)?$", "Perl"),
    (r"^(ba|z|fi|da)?sh$|^pwsh(\.exe)?$|^powershell(\.exe)?$|^cmd\.exe$", "Shell script"),
    (r"^Rscript(\.exe)?$|^R$", "R"),
    (r"^julia(\.exe)?$", "Julia"),
]
SCRIPTS = {".py": "Python", ".pyw": "Python", ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
           ".ts": "TypeScript", ".mts": "TypeScript", ".tsx": "TypeScript", ".rb": "Ruby", ".php": "PHP", ".pl": "Perl",
           ".sh": "Shell script", ".ps1": "PowerShell", ".jar": "Java", ".r": "R", ".jl": "Julia", ".lua": "Lua"}
TS_RUNNERS = ("tsx", "ts-node", "tsnode")


def _binary(path):
    """Language of a compiled program from markers its compiler leaves in the file."""
    if path in _cache:
        return _cache[path]
    lab = None
    try:
        with open(path, "rb") as f:
            data = f.read(READ)
    except OSError:
        _cache[path] = None
        return None
    base = os.path.dirname(path)
    if b"/$bunfs/" in data or b"bun:main" in data or b"oven-sh/bun" in data:
        lab = "Bun (JavaScript/TypeScript single-file app)"
    elif os.path.exists(os.path.join(base, "resources", "app.asar")) or b"electron.asar" in data:
        lab = "Electron (JavaScript app with Chromium)"
    elif b"NODE_SEA_BLOB" in data:
        lab = "Node.js (single-file app)"
    elif b"deno_runtime" in data or b"denort" in data:
        lab = "Deno (JavaScript/TypeScript single-file app)"
    elif b"Go buildinf:" in data or b"runtime.gopanic" in data or b".gopclntab" in data:
        lab = "Go"
    elif b"/rustc/" in data or b"rust_panic" in data or b"RUST_BACKTRACE" in data:
        lab = "Rust"
    elif data[:2] == b"MZ" and (b"mscoree.dll" in data[:200000] or b"_CorExeMain" in data[:400000]):
        lab = ".NET"
    elif b"PyInstaller" in data or b"_MEIPASS" in data:
        lab = "Python (packed with PyInstaller)"
    elif b"libstdc++" in data[:2_000_000] or b"MSVCP" in data[:2_000_000] or b"__cxa_throw" in data:
        lab = "C++"
    elif data[:4] == b"\x7fELF" or data[:2] == b"MZ" or data[:4] in (b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe"):
        lab = "Native program (C/C++ or similar)"
    _cache[path] = lab
    return lab


def identify(exe, cmdline):
    """Return (label, detail) for a process, e.g. ("TypeScript", "run by Node.js")."""
    name = os.path.basename(exe or (cmdline[0] if cmdline else "")) or ""
    runtime = next((lab for rx, lab in RUNTIMES if re.match(rx, name, re.I)), None)
    script = None
    for a in (cmdline or [])[1:8]:
        if a.startswith("-"):
            continue
        ext = os.path.splitext(a.lower())[1]
        if ext in SCRIPTS:
            script = SCRIPTS[ext]
            break
        if os.path.basename(a).lower() in TS_RUNNERS:
            script = "TypeScript"
    if runtime == "Python" and any(a in ("-m",) for a in (cmdline or [])[1:3]):
        script = script or "Python"
    if runtime == "Shell script" and script in (None, "Shell script"):
        return "Shell script", ""
    if runtime and runtime != "Shell script":
        lang = script if script and script != runtime and not (runtime == "Node.js" and script == "JavaScript") else None
        return (lang or runtime.split(" (")[0]), (f"run by {runtime}" if lang else "")
    if script:
        return script, (f"run by {runtime}" if runtime else "")
    if runtime:
        return runtime, ""
    if exe:
        b = _binary(exe)
        if b:
            return b, ""
    return "Unknown", ""


def for_pid(pid):
    try:
        p = psutil.Process(pid)
        return identify(p.exe(), p.cmdline())
    except (psutil.NoSuchProcess, psutil.AccessDenied, OSError, ValueError):
        return "Unknown", "no permission to look"
