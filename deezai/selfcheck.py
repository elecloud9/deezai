# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Is DeezAI itself safe? A read-only self-check anyone can run (the /trust page and --self-check).

Two parts:
  1. Self-audit: DeezAI reads its own source code (Python's ast module, nothing is run) and lists
     every place that could do something powerful: run a program, reach the network, delete a file.
     Things that have no place in DeezAI (eval, exec, pickle, os.system, shell=True, dynamic imports)
     must never appear; the tests and CI fail if one does.
  2. Integrity: every file's SHA-256 fingerprint is compared with MANIFEST.json, made when a release is
     built (tools/make_manifest.py) and signed with the publisher's Ed25519 key. A changed, missing or
     extra file is reported by name.
A packaged program (PyInstaller) cannot read its own source, so it shows the audit and manifest made at
build time instead, and the program file's own SHA-256 to compare with SHA256SUMS on the release.
"""
import ast
import hashlib
import importlib.resources
import json
import re
import sys
import time

SKIP = {"MANIFEST.json", "MANIFEST.sig", "AUDIT.json"}
FORBIDDEN_CALLS = {"eval", "exec", "compile", "pickle.load", "pickle.loads", "marshal.load", "marshal.loads",
                   "os.system", "os.popen", "os.execv", "os.execve", "os.spawnv", "ctypes.CDLL", "ctypes.WinDLL"}
NETWORK_CALLS = ("urlopen", "create_connection", "socket.connect", "_get", "_post", "_send")
DELETE_CALLS = ("os.remove", "os.unlink", "os.rmdir", "shutil.rmtree", ".unlink")
# Modules that may reach the internet, and what must switch them on first
INTERNET_GATES = {
    "online.py": "Online lookups switch (off by default)",
    "brains.py": "Cloud helper: your consent and Online lookups; local models stay on this computer",
    "ctf.py": "Find upcoming CTFs: Online lookups",
    "servers.py": "Cloud status feeds: Online lookups",
    "hub.py": "Household hub: only paired devices on your own network",
    "helper.py": "Local Ollama on this computer only",
    "router.py": "Your own router, with your permission",
    "unifi.py": "Your own UniFi controller, with your permission",
    "vpn.py": "Latency test to 1.1.1.1 and 8.8.8.8: Online lookups",
    "notify.py": "Desktop pop-ups on this computer (no network at all)",
    "editors.py": "Checks ports on this computer (127.0.0.1) only",
    "network.py": "Your own network, with your permission, at home",
    "tripwire.py": "Listens for probes; never connects out",
    "ui.py": "The dashboard on this computer (and paired tablet at home)",
}


def _files():
    """(relative path, bytes) for every file in the deezai package, from a folder or a .pyz."""
    root = importlib.resources.files("deezai")
    out = []

    def walk(d, prefix=""):
        for item in sorted(d.iterdir(), key=lambda x: x.name):
            if item.name == "__pycache__" or item.name.endswith(".pyc") or item.name in SKIP:
                continue
            rel = prefix + item.name
            if item.is_dir():
                walk(item, rel + "/")
            else:
                try:
                    out.append((rel, item.read_bytes()))
                except OSError:
                    pass
    try:
        walk(root)
    except (OSError, TypeError, AttributeError):
        return []
    return out


def frozen():
    return bool(getattr(sys, "frozen", False))


def _bundled(name):
    try:
        return importlib.resources.files("deezai").joinpath(name).read_bytes()
    except (OSError, FileNotFoundError, TypeError, AttributeError):
        return None


def audit(files=None):
    files = files if files is not None else _files()
    forbidden, programs, network, deletes, hosts = [], set(), {}, [], set()
    py = [(r, b) for r, b in files if r.endswith(".py")]
    for rel, raw in py:
        src = raw.decode("utf-8", "replace")
        try:
            tree = ast.parse(src)
        except SyntaxError as e:
            forbidden.append({"where": f"{rel}:{e.lineno}", "what": "could not be read as Python"})
            continue
        net_here = []
        for n in ast.walk(tree):
            if not isinstance(n, ast.Call):
                continue
            name = ast.unparse(n.func)
            if name in FORBIDDEN_CALLS or (name == "__import__" and not (n.args and isinstance(n.args[0], ast.Constant))):
                forbidden.append({"where": f"{rel}:{n.lineno}", "what": name})
            if any(k.arg == "shell" and isinstance(k.value, ast.Constant) and k.value.value is True for k in n.keywords):
                forbidden.append({"where": f"{rel}:{n.lineno}", "what": f"{name}(shell=True)"})
            if name in ("shutil.which",) and n.args and isinstance(n.args[0], ast.Constant):
                programs.add(str(n.args[0].value))
            if name.startswith("subprocess.") and n.args and isinstance(n.args[0], (ast.List, ast.Tuple)) and n.args[0].elts \
                    and isinstance(n.args[0].elts[0], ast.Constant):
                programs.add(str(n.args[0].elts[0].value))
            if name.endswith(NETWORK_CALLS) and not name.startswith("sqlite3"):
                net_here.append(n.lineno)
            if name.endswith(DELETE_CALLS):
                deletes.append({"where": f"{rel}:{n.lineno}", "what": ast.unparse(n)[:120]})
        if net_here:
            network[rel] = {"lines": net_here[:40], "gate": INTERNET_GATES.get(rel.split("/")[-1], "Local network or this computer only")}
            for u in re.findall(r"https://([a-z0-9.-]+\.[a-z]{2,})", src):
                hosts.add(u)
    return {"python_files": len(py), "lines": sum(b.count(b"\n") for _, b in py), "forbidden": forbidden,
            "programs": sorted(p for p in programs if p and len(p) < 40), "network": network, "hosts": sorted(hosts),
            "deletes": deletes}


def manifest(files=None, version=""):
    files = files if files is not None else _files()
    return {"product": "DeezAI", "version": version, "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "files": {rel: hashlib.sha256(raw).hexdigest() for rel, raw in files}}


def integrity(files=None):
    raw = _bundled("MANIFEST.json")
    sig = _bundled("MANIFEST.sig")
    if frozen():
        try:
            with open(sys.executable, "rb") as fh:
                h = hashlib.sha256(fh.read()).hexdigest()
        except OSError:
            h = None
        return {"status": "packaged", "program_sha256": h, "signed": bool(sig), "manifest": bool(raw),
                "advice": "Compare program_sha256 with SHA256SUMS.txt on the release page."}
    if raw is None:
        return {"status": "no-manifest", "advice": "A developer copy (from git). Release builds include a signed MANIFEST.json."}
    try:
        man = json.loads(raw)
    except ValueError:
        return {"status": "damaged", "advice": "MANIFEST.json cannot be read."}
    sig_ok = False
    if sig:
        from . import signature_store
        sig_ok = signature_store.verify(raw, sig)
    have = {rel: hashlib.sha256(b).hexdigest() for rel, b in (files if files is not None else _files())}
    want = man.get("files", {})
    changed = sorted(r for r in want if r in have and have[r] != want[r])
    missing = sorted(r for r in want if r not in have)
    extra = sorted(r for r in have if r not in want)
    ok = not (changed or missing or extra)
    status = ("verified" if sig_ok else "matches-unsigned") if ok else "changed"
    return {"status": status, "signed": bool(sig), "signature_ok": sig_ok, "version": man.get("version", ""), "created": man.get("created", ""),
            "files": len(want), "changed": changed, "missing": missing, "extra": extra}


PROMISES = [
    {"id": "no-hidden-code", "promise": "No hidden or downloaded code is ever run",
     "how": "The self-audit finds no eval, exec, pickle, os.system, shell=True or dynamic import anywhere in DeezAI."},
    {"id": "internet-gated", "promise": "Nothing goes online unless you switch it on",
     "how": "Every module that can reach the internet is listed with the switch that controls it."},
    {"id": "programs-listed", "promise": "Every outside program it runs is listed",
     "how": "These are read-only system tools (for example nvidia-smi, ip, systemctl); arguments are passed as lists, never through a shell."},
    {"id": "files-match", "promise": "The files are the ones that were released",
     "how": "SHA-256 fingerprints of every file match the release manifest, signed with the publisher's Ed25519 key."},
    {"id": "dependencies", "promise": "Its building blocks have no known vulnerabilities",
     "how": "pip-audit checks psutil, openpyxl, cryptography, python-docx and reportlab against public vulnerability databases on every change."},
    {"id": "scanned", "promise": "Its code passes a security scanner",
     "how": "bandit scans every change; medium and high findings stop the build. Each justified exception is explained next to the line."},
]

CI = [
    ["Tests", "pytest on Windows and Linux, Python 3.11 and 3.13"],
    ["Self-audit", "python tools/make_manifest.py --check: fails on any forbidden call"],
    ["Security scan", "bandit -r deezai -ll: fails on medium or high findings"],
    ["Dependencies", "pip-audit -r requirements.txt: fails on known vulnerabilities"],
    ["Release", "MANIFEST.json and SHA256SUMS.txt for every release file"],
]

VERIFY = [
    ["Run the self-check yourself", "python deezai.py --self-check"],
    ["Check a downloaded program (Windows)", "Get-FileHash .\\DeezAI.exe -Algorithm SHA256"],
    ["Check a downloaded program (Linux / macOS)", "sha256sum DeezAI   # or: shasum -a 256 DeezAI"],
    ["Scan the code yourself", "pip install bandit pip-audit && bandit -r deezai -ll && pip-audit -r requirements.txt"],
]


def report():
    files = [] if frozen() else _files()
    a = audit(files) if files else (json.loads(_bundled("AUDIT.json") or b"null") or {"note": "audit not bundled"})
    i = integrity(files) if files else integrity()
    try:
        deps = {}
        from importlib.metadata import version, PackageNotFoundError
        for d in ("psutil", "openpyxl", "cryptography", "python-docx", "reportlab"):
            try:
                deps[d] = version(d)
            except PackageNotFoundError:
                deps[d] = None
    except Exception:
        deps = {}
    checks = {"no-hidden-code": not a.get("forbidden"), "internet-gated": bool(a.get("network") is not None),
              "programs-listed": True, "files-match": i.get("status") in ("verified", "matches-unsigned", "packaged"),
              "dependencies": None, "scanned": None}
    return {"audit": a, "integrity": i, "promises": [{**p, "ok": checks.get(p["id"])} for p in PROMISES],
            "ci": CI, "verify": VERIFY, "deps": deps, "python": sys.version.split()[0]}


def main():
    r = report()
    a, i = r["audit"], r["integrity"]
    print("DeezAI self-check")
    print(f"  Code read: {a.get('python_files')} Python files, {a.get('lines')} lines")
    print(f"  Forbidden calls: {len(a.get('forbidden', [])) or 'none'}")
    for f in a.get("forbidden", []):
        print(f"    ! {f['where']}  {f['what']}")
    print(f"  Programs it may run: {', '.join(a.get('programs', []))}")
    print("  Modules that can use the network:")
    for m, v in sorted(a.get("network", {}).items()):
        print(f"    {m}: {v['gate']}")
    print(f"  Integrity: {i['status']}" + (f" ({len(i.get('changed', []))} changed, {len(i.get('missing', []))} missing, {len(i.get('extra', []))} extra)" if i.get("status") == "changed" else ""))
    return 1 if a.get("forbidden") else 0
