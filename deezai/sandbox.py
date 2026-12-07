# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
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
            "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=16m",  # nosec B108 - /tmp inside the locked-down container
            "--memory", "256m", "--memory-swap", "256m",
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


# ---------------------------------------------------------------- Bash lab: the Active Directory tutorial, in a throwaway container
# The scripts need root (useradd, groupadd, chown, setgid folders), so this profile is root INSIDE the container only:
# no network, a handful of file and user capabilities, no-new-privileges, 512 MB, 90 s, deleted afterwards.
# Only DeezAI's own generated scripts run, plus change lines that must be plain manage_org.sh calls.
BASHLAB_IMAGE = "deezai-bashlab:latest"
BASHLAB_TIMEOUT = 90
BASHLAB_CAPS = ["CHOWN", "DAC_OVERRIDE", "FOWNER", "FSETID", "SETUID", "SETGID", "KILL", "AUDIT_WRITE"]
_CHANGE = re.compile(r"^sudo \./manage_org\.sh \$DRY [a-z][a-z-]{1,30}((?: '(?:[^'\\]|'\\'')*')*)$")
SCENARIOS = {
    "build": "Build the organisation (dry run first), then show groups, folders and the log",
    "joiners": "Build, add the new starters, move one, make one leave, report",
    "lockdown": "Build, install, password policy, logon hours, no remote login, delegation, audit",
    "backup": "Build, back up, test restore, delete a person and a department, restore, check",
    "changes": "Build, add the new starters, then run your list of changes",
}


def bashlab_changes(lines):
    """Keep only change lines that are plain manage_org.sh calls built by the page. Returns (good, rejected)."""
    good, bad = [], []
    for ln in (lines or [])[:60]:
        ln = str(ln).strip()[:600]
        (good if _CHANGE.match(ln) else bad).append(ln)
    return good, bad


def bashlab_script(model, scenario, changes=()):
    """The bash script the container runs: writes the files, then runs the scenario."""
    import base64
    if scenario not in SCENARIOS:
        raise ValueError("unknown scenario")
    files = {"users.csv": model["users_csv"], "groups.csv": model["groups_csv"], "build_org.sh": model["build_sh"],
             "manage_org.sh": model["manage_sh"], "teardown_org.sh": model["teardown_sh"]}
    if model.get("new_users_csv"):
        files["new_users.csv"] = model["new_users_csv"]
    out = ["set -u", "mkdir -p /lab && cd /lab", "step() { echo; echo \"### $*\"; }"]
    for name, text in files.items():
        out.append(f"echo '{base64.b64encode(text.encode()).decode()}' | base64 -d > {name}")
    out += ["chmod +x *.sh", "M=./manage_org.sh"]
    staff = next((u for u in model["users"] if not u["manager"] and u["title"] != "Student"), model["users"][0])
    dept = model["chart"][0]["code"]
    it_team = next((t["group"] for d in model["chart"] if d["code"] == "it" for t in d["teams"]), None)
    out += ["step 'bash -n: syntax check'", "for f in *.sh; do bash -n \"$f\" && echo \"$f ok\"; done",
            "step 'Dry run (nothing changes)'", "./build_org.sh users.csv groups.csv --dry-run | tail -n 6",
            "step 'Build for real'", "./build_org.sh users.csv groups.csv < /dev/null | tail -n 4"]
    if scenario == "build":
        out += ["step 'Managers group'", "getent group g_managers",
                "step 'Folder tree'", "tree -d -L 2 /org 2> /dev/null || find /org -maxdepth 2 -type d",
                f"step 'Permissions on /org/{dept}'", f"ls -ld /org/{dept}; getfacl -p /org/{dept} 2> /dev/null | tail -n +2",
                f"step 'One person: {staff['username']}'", f"id {staff['username']}",
                "step 'The log'", "tail -n 5 /var/log/build_org.log"]
    if scenario in ("joiners", "changes"):
        out += ["step 'New starters'", "[ -f new_users.csv ] && $M add-users new_users.csv < /dev/null | tail -n 3 || echo 'No new starters: use the Grow buttons first.'"]
    if scenario == "joiners":
        mover = staff["username"]
        other = next((d for d in model["chart"] if d["code"] != staff["dept_code"]), model["chart"][0])
        out += [f"step 'Mover: {mover} to {other['dept']}'", f"$M move {mover} {other['code']} '{other['teams'][0]['team']}' < /dev/null | tail -n 1", f"id {mover}",
                f"step 'Leaver: {mover}'", f"$M leave {mover} < /dev/null | tail -n 1", f"passwd -S {mover}",
                "step 'Report'", "$M report < /dev/null"]
    if scenario == "lockdown":
        out += ["step 'Install'", "$M install < /dev/null | tail -n 1", "M=manage_org.sh",
                "step 'Password policy'", "$M password-policy < /dev/null | tail -n 3",
                f"step 'Logon hours for g_{dept}'", f"$M restrict-hours g_{dept} Wk0800-1800 < /dev/null | tail -n 1", "grep -c ';Wk0800-1800' /etc/security/time.conf",
                f"step 'No remote login for g_{dept}'", f"$M deny-remote g_{dept} < /dev/null | tail -n 1"]
        if it_team:
            out += [f"step 'Delegate password resets to {it_team}'", f"$M delegate {it_team} < /dev/null | tail -n 1"]
        out += ["step 'Schedule (cron file)'", "$M schedule < /dev/null | tail -n 1; cat /etc/cron.d/deezai-org",
                "step 'Restrictions in force'", "$M restrictions < /dev/null", "step 'Audit'", "$M audit < /dev/null"]
    if scenario == "backup":
        out += ["step 'Install and back up'", "$M install < /dev/null | tail -n 1", "M=manage_org.sh", "$M backup < /dev/null | tail -n 1",
                "step 'Test restore'", "$M test-restore < /dev/null",
                f"step 'Disaster: delete {staff['username']} and /org/{dept}'", f"userdel -r {staff['username']} 2> /dev/null; rm -rf /org/{dept}",
                f"id {staff['username']} 2>&1; ls -d /org/{dept} 2>&1",
                "step 'Restore'", "$M restore --yes < /dev/null | tail -n 2",
                f"step 'Back again?'", f"id {staff['username']}; ls -ld /org/{dept}", "step 'Test restore again'", "$M test-restore < /dev/null | tail -n 2"]
    if scenario == "changes":
        good, bad = bashlab_changes(changes)
        out += ["step 'Your changes'", "DRY="]
        for b in bad:     # shown, never run: passed as base64 so no quote in it can break out
            msg = base64.b64encode(("Skipped (not a manage_org.sh line): " + b[:120] + "\n").encode()).decode()
            out.append(f"echo '{msg}' | base64 -d")
        out += [ln.replace("sudo ./manage_org.sh $DRY", "./manage_org.sh") + " < /dev/null" for ln in good] or ["echo 'No changes in your list yet.'"]
        out += ["step 'Report after your changes'", "$M report < /dev/null"]
    out += ["echo", "echo '### Done. The container and everything in it are deleted now.'"]
    return "\n".join(out) + "\n"


def run_bashlab(script):
    exe = engine()
    if not exe:
        return {"ran": False, "error": "No container engine (Docker or Podman) found, so nothing was run. Install Docker Desktop or Podman, "
                                       "then build the lab image once (see below), or run the downloaded scripts on a practice VM."}
    name = "deezai-bashlab-" + secrets.token_hex(4)
    args = [exe, "run", "--rm", "-i", "--name", name, "--pull=never", "--network", "none",
            "--memory", "512m", "--memory-swap", "512m", "--cpus", "1", "--pids-limit", "256",
            "--cap-drop", "ALL", *[x for c in BASHLAB_CAPS for x in ("--cap-add", c)],
            "--security-opt", "no-new-privileges", "--ipc", "none", "--user", "0:0",
            "--tmpfs", "/tmp:rw,nosuid,nodev,size=64m",  # nosec B108 - /tmp inside the throwaway container
            BASHLAB_IMAGE, "bash", "-s"]
    try:
        r = subprocess.run(args, input=script.encode(), capture_output=True, timeout=BASHLAB_TIMEOUT)
    except subprocess.TimeoutExpired:
        subprocess.run([exe, "kill", name], capture_output=True, timeout=10)
        return {"ran": True, "timed_out": True, "exit": None, "stdout": "", "stderr": f"Stopped after {BASHLAB_TIMEOUT} seconds."}
    except OSError as e:
        return {"ran": False, "error": f"Could not start the container: {e}"}
    err = r.stderr[:MAX_OUT].decode("utf-8", "replace")
    if r.returncode == 125 or "No such image" in err or "image not known" in err:
        return {"ran": False, "error": "The Bash lab image is not on this computer. Build it once (the only step that uses the internet):  "
                                       "docker build -t deezai-bashlab -f docs/ctf/Dockerfile.bashlab docs/ctf"}
    return {"ran": True, "timed_out": False, "exit": r.returncode, "stdout": r.stdout[:4 * MAX_OUT].decode("utf-8", "replace"), "stderr": err}
