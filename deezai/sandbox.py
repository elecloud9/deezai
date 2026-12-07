# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Code snippets: static check, and running ONLY inside a locked-down throwaway container.

Static check never runs the code. Sandbox run needs Docker or Podman and uses:
  no network, read-only filesystem, small noexec /tmp, non-root user, all capabilities dropped,
  no-new-privileges, 256 MB memory, half a CPU, 64 processes, 15 s limit, 64 KB of output.
If no container engine is available the code is NOT run (a plain subprocess is not a sandbox).
Images are never pulled automatically (--pull=never): prepare them once with `docker pull`.
"""
import ast
import re
import secrets
import shutil
import subprocess

IMAGES = {"python": ("python:3.12-alpine", ["python3", "-I", "-"]),
          "javascript": ("node:22-alpine", ["node", "-"]),
          "shell": ("alpine:3.20", ["sh", "-s"]),
          # CTF: a local Kali image the person builds once from docs/ctf/Dockerfile.kali (never pulled automatically)
          "kali": ("deezai-ctf-kali:latest", ["bash", "-s"])}
MAX_FILES = 20 * 1024 * 1024
MAX_CODE = 100_000
MAX_OUT = 64 * 1024
TIMEOUT = 15

PY_RISKY = {
    "os.system": "runs a shell command", "subprocess": "starts other programs", "eval": "runs text as code",
    "exec": "runs text as code", "compile": "builds code at run time", "__import__": "imports by name at run time",
    "socket": "opens network connections", "requests": "talks to websites", "urllib": "talks to websites",
    "http.client": "talks to websites", "ctypes": "calls native code directly", "pickle.loads": "can run code while loading data",
    "marshal": "loads compiled code", "base64.b64decode": "decodes hidden content (often used to hide code)",
    "shutil.rmtree": "deletes folders", "os.remove": "deletes files", "open": "reads or writes files",
    "getpass": "asks for passwords", "keyring": "reads stored passwords", "smtplib": "sends e-mail",
}
TEXT_RISKY = [
    (r"curl[^\n|]*\|\s*(ba)?sh|wget[^\n|]*\|\s*(ba)?sh", "downloads something and runs it straight away"),
    (r"/dev/tcp/", "opens a network connection from the shell"), (r"\bnc\b|\bncat\b|\bnetcat\b", "network tool (often for reverse shells)"),
    (r"rm\s+-rf\s+(/|~|\$HOME)", "deletes everything it can"), (r"chmod\s+\+x", "makes a file executable"),
    (r"base64\s+(-d|--decode)", "decodes hidden content"), (r"crontab|schtasks|launchctl", "sets up something to run on a schedule"),
    (r"\.ssh/|id_rsa|authorized_keys", "touches SSH keys"), (r"child_process|require\(['\"]child_process", "starts other programs (Node)"),
    (r"\beval\s*\(", "runs text as code"), (r"powershell.*-enc", "runs hidden PowerShell"),
    (r"ignore (all )?previous instructions|you are now|system prompt", "contains a prompt-injection phrase aimed at AI"),
]


def static_check(code, language="python"):
    """Read the code (never run it) and list what it could do, in plain words."""
    code = (code or "")[:MAX_CODE]
    found = []
    if language == "python":
        def dotted(n):
            if isinstance(n, ast.Name):
                return n.id
            if isinstance(n, ast.Attribute):
                left = dotted(n.value)
                return f"{left}.{n.attr}" if left else n.attr
            return ""

        def match(name, line):
            for k, why in PY_RISKY.items():
                if name == k or name.startswith(k + ".") or (("." in k) and name.endswith(k.split(".", 1)[1]) and k.split(".")[0] in name):
                    found.append({"line": line, "what": name, "why": why})
                    return
        try:
            for node in ast.walk(ast.parse(code)):
                if isinstance(node, ast.Call):
                    match(dotted(node.func), node.lineno)
                elif isinstance(node, ast.Import):
                    for a in node.names:
                        match(a.name, node.lineno)
                elif isinstance(node, ast.ImportFrom):
                    for a in node.names:
                        match(f"{node.module or ''}.{a.name}".strip("."), node.lineno)
                        match(node.module or "", node.lineno)
        except SyntaxError as e:
            found.append({"line": e.lineno or 0, "what": "syntax", "why": "the code does not parse as Python"})
    for rx, why in TEXT_RISKY:
        for m in re.finditer(rx, code, re.I):
            found.append({"line": code.count("\n", 0, m.start()) + 1, "what": m.group(0)[:60], "why": why})
    seen, out = set(), []
    for f in sorted(found, key=lambda f: f["line"]):
        k = (f["line"], f["why"])
        if k not in seen:
            seen.add(k)
            out.append(f)
    level = "HIGH" if any(w in f["why"] for f in out for w in ("runs", "deletes", "reverse", "downloads", "hidden", "injection")) \
        else "MEDIUM" if out else "LOW"
    return {"language": language, "findings": out[:100], "level": level, "lines": code.count("\n") + 1}


def engine():
    """A container engine that is installed AND answering, else None."""
    for e in ("docker", "podman"):
        p = shutil.which(e)
        if p:
            try:
                if subprocess.run([p, "info"], capture_output=True, timeout=8).returncode == 0:
                    return p
            except (OSError, subprocess.TimeoutExpired):
                pass
    return None


def _stage(files):
    """Write challenge files to a private temp folder that is mounted read-only at /chal."""
    import os
    import tempfile
    d = tempfile.mkdtemp(prefix="deezai-chal-")
    total = 0
    for name, data in (files or {}).items():
        name = os.path.basename(str(name)).lstrip(".")[:120] or "file"
        total += len(data)
        if total > MAX_FILES:
            break
        with open(os.path.join(d, name), "wb") as fh:
            fh.write(data)
        os.chmod(os.path.join(d, name), 0o444)
    os.chmod(d, 0o555)  # nosec B103 - deliberately read-only challenge folder
    return d


def _unstage(d):
    """Delete a staged challenge folder (files were made read-only, which Windows refuses to delete as they are)."""
    import os
    import stat
    try:
        os.chmod(d, 0o700)
        for n in os.listdir(d):
            os.chmod(os.path.join(d, n), stat.S_IWRITE | stat.S_IREAD)
    except OSError:
        pass
    shutil.rmtree(d, ignore_errors=True)


def run_in_sandbox(code, language="python", files=None):
    if language not in IMAGES:
        return {"ran": False, "error": f"Language must be one of: {', '.join(IMAGES)}"}
    exe = engine()
    if not exe:
        return {"ran": False, "error": "No container engine (Docker or Podman) found, so the code was not run. "
                                       "DeezAI only runs code inside a locked-down container; the static check above still applies."}
    image, cmd = IMAGES[language]
    name = "deezai-sbx-" + secrets.token_hex(4)
    args = [exe, "run", "--rm", "-i", "--name", name, "--pull=never", "--network", "none", "--read-only",
            "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=16m",  # nosec B108 - /tmp inside the locked-down container "--memory", "256m", "--memory-swap", "256m",
            "--cpus", "0.5", "--pids-limit", "64", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--user", "65534:65534", "--ipc", "none", "-e", "HOME=/tmp", "-w", "/tmp"]
    chal = _stage(files) if files else None
    if chal:
        args += ["-v", f"{chal}:/chal:ro"]
    args += [image, *cmd]
    try:
        return _go(exe, name, args, code, image)
    finally:
        if chal:
            _unstage(chal)


def _go(exe, name, args, code, image):
    try:
        r = subprocess.run(args, input=code[:MAX_CODE].encode(), capture_output=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        subprocess.run([exe, "kill", name], capture_output=True, timeout=10)
        return {"ran": True, "timed_out": True, "exit": None, "stdout": "", "stderr": f"Stopped after {TIMEOUT} seconds."}
    except OSError as e:
        return {"ran": False, "error": f"Could not start the container: {e}"}
    err = r.stderr[:MAX_OUT].decode("utf-8", "replace")
    if r.returncode == 125 or "No such image" in err or "image not known" in err:
        how = ("docker build -t deezai-ctf-kali -f docs/ctf/Dockerfile.kali ." if image.startswith("deezai-ctf-kali")
               else f"docker pull {image}")
        return {"ran": False, "error": f"The sandbox image is not on this computer. Prepare it once with:  {how}"}
    return {"ran": True, "timed_out": False, "exit": r.returncode, "image": image,
            "stdout": r.stdout[:MAX_OUT].decode("utf-8", "replace"), "stderr": err}


def ready():
    """Which sandbox images are already on this computer (nothing is downloaded)."""
    exe = engine()
    if not exe:
        return {"engine": None, "images": {}}
    out = {}
    for lang, (image, _) in IMAGES.items():
        try:
            out[lang] = subprocess.run([exe, "image", "inspect", image], capture_output=True, timeout=8).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            out[lang] = False
    return {"engine": shutil.os.path.basename(exe), "images": out}
