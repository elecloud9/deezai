# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Buffer-overflow defences: does this computer, and each AI program on it, have the protections that stop
a memory bug (such as a buffer overflow) being turned into an attack? (read-only, like 'checksec')

System:   ASLR (random memory layout), NX/DEP (data cannot run as code), kernel hardening flags.
Programs: for each running AI program's file on disk
          Linux ELF  PIE, NX stack, RELRO (full/partial), stack canary, FORTIFY_SOURCE
          Windows PE ASLR (DYNAMIC_BASE, HIGH_ENTROPY_VA), DEP (NX_COMPAT), Control Flow Guard, SafeSEH/no-SEH
Crashes:  recent kernel/app reports of segfaults or "stack smashing detected" for AI programs (signs of memory bugs).
This reads file headers only; it does not run, attack or change anything.
"""
import os
import platform
import re
import shutil
import struct
import subprocess

from .core import add, psutil

MAX_READ = 64 * 1024 * 1024


def _run(cmd, timeout=20):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, check=False)
        return r.returncode, r.stdout[:2_000_000].decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired):
        return -1, ""


# ---------- system ----------
def system():
    s = platform.system()
    out = []
    if s == "Linux":
        def rd(p):
            try:
                with open(p, encoding="utf-8") as f:
                    return f.read().strip()
            except OSError:
                return None
        aslr = rd("/proc/sys/kernel/randomize_va_space")
        out.append({"name": "ASLR (random memory layout)", "ok": aslr == "2", "value": {"0": "off", "1": "partial", "2": "full"}.get(aslr, "unknown"),
                    "why": "Makes it hard for an attacker to know where code and data are in memory."})
        flags = ""
        cpu = rd("/proc/cpuinfo") or ""
        m = re.search(r"^flags\s*:\s*(.*)$", cpu, re.M)
        flags = m.group(1).split() if m else []
        out.append({"name": "NX (data cannot run as code)", "ok": "nx" in flags if flags else None, "value": "on" if "nx" in flags else "unknown",
                    "why": "Stops code smuggled into a buffer from being run."})
        if flags:
            out.append({"name": "SMEP / SMAP (kernel guards)", "ok": "smep" in flags, "value": ", ".join(f for f in ("smep", "smap") if f in flags) or "not offered",
                        "why": "Stops the kernel being tricked into running or reading user memory."})
        kp = rd("/proc/sys/kernel/kptr_restrict")
        out.append({"name": "Kernel addresses hidden", "ok": kp in ("1", "2"), "value": kp or "unknown",
                    "why": "Hides kernel memory addresses that would help an attacker."})
        dm = rd("/proc/sys/kernel/dmesg_restrict")
        out.append({"name": "Kernel log restricted", "ok": dm == "1", "value": dm or "unknown", "why": "Kernel messages can leak addresses."})
    elif s == "Windows":
        code, txt = _run(["powershell", "-NoProfile", "-Command",
                          "Get-ProcessMitigation -System | ForEach-Object { 'DEP=' + $_.DEP.Enable; 'BottomUp=' + $_.ASLR.BottomUp; "
                          "'HighEntropy=' + $_.ASLR.HighEntropy; 'ForceRelocate=' + $_.ASLR.ForceRelocateImages; 'CFG=' + $_.CFG.Enable; "
                          "'SEHOP=' + $_.SEHOP.Enable }"], 25)
        vals = dict(l.split("=", 1) for l in txt.splitlines() if "=" in l)
        good = lambda v: None if v is None else v in ("ON", "NOTSET")  # NOTSET = Windows default (on)  # noqa: E731
        for k, name, why in (("DEP", "DEP (data cannot run as code)", "Stops code smuggled into a buffer from being run."),
                             ("BottomUp", "ASLR (random memory layout)", "Makes memory addresses hard to guess."),
                             ("HighEntropy", "High-entropy ASLR", "Even more random addresses for 64-bit programs."),
                             ("CFG", "Control Flow Guard", "Stops an attacker jumping into the middle of code."),
                             ("SEHOP", "SEHOP", "Blocks a classic way of abusing error handlers.")):
            v = vals.get(k)
            out.append({"name": name, "ok": good(v), "value": {"ON": "on", "OFF": "off", "NOTSET": "Windows default (on)"}.get(v, "unknown"), "why": why})
        if not vals:
            out.append({"name": "Windows exploit protection", "ok": None, "value": "could not read", "why": "Open Windows Security > App & browser control > Exploit protection."})
    return out


# ---------- ELF (Linux) ----------
def _elf(data):
    if data[:4] != b"\x7fELF":
        return None
    is64, le = data[4] == 2, data[5] == 1
    e = "<" if le else ">"
    try:
        if is64:
            e_type, = struct.unpack_from(e + "H", data, 16)
            e_phoff, = struct.unpack_from(e + "Q", data, 32)
            e_phentsize, e_phnum = struct.unpack_from(e + "HH", data, 54)
        else:
            e_type, = struct.unpack_from(e + "H", data, 16)
            e_phoff, = struct.unpack_from(e + "I", data, 28)
            e_phentsize, e_phnum = struct.unpack_from(e + "HH", data, 42)
        interp = relro = False
        nx = True
        dyn = None
        for i in range(min(e_phnum, 256)):
            off = e_phoff + i * e_phentsize
            p_type, = struct.unpack_from(e + "I", data, off)
            if is64:
                p_flags, = struct.unpack_from(e + "I", data, off + 4)
                p_offset, = struct.unpack_from(e + "Q", data, off + 8)
                p_filesz, = struct.unpack_from(e + "Q", data, off + 32)
            else:
                p_offset, = struct.unpack_from(e + "I", data, off + 4)
                p_filesz, = struct.unpack_from(e + "I", data, off + 16)
                p_flags, = struct.unpack_from(e + "I", data, off + 24)
            if p_type == 3:
                interp = True
            elif p_type == 0x6474E551 and p_flags & 1:     # PT_GNU_STACK executable
                nx = False
            elif p_type == 0x6474E552:                    # PT_GNU_RELRO
                relro = True
            elif p_type == 2:
                dyn = (p_offset, p_filesz)
        bind_now = False
        if dyn:
            step = 16 if is64 else 8
            fmt = e + ("qQ" if is64 else "iI")
            for o in range(dyn[0], min(dyn[0] + dyn[1], len(data) - step), step):
                tag, val = struct.unpack_from(fmt, data, o)
                if tag == 0:
                    break
                if tag == 24 or (tag == 30 and val & 0x8) or (tag == 0x6FFFFFFB and val & 0x1):   # BIND_NOW / DF_BIND_NOW / DF_1_NOW
                    bind_now = True
    except struct.error:
        return None
    pie = e_type == 3 and interp
    fortify = len(set(re.findall(rb"__[a-z_]+_chk\b", data[:MAX_READ])))
    return [{"name": "PIE (random address)", "ok": pie, "value": "yes" if pie else ("shared library" if e_type == 3 else "no")},
            {"name": "NX stack", "ok": nx, "value": "yes" if nx else "executable stack"},
            {"name": "RELRO", "ok": relro and bind_now, "value": "full" if relro and bind_now else ("partial" if relro else "none")},
            {"name": "Stack canary", "ok": b"__stack_chk_fail" in data, "value": "yes" if b"__stack_chk_fail" in data else "not found"},
            {"name": "FORTIFY_SOURCE", "ok": fortify > 0, "value": f"{fortify} checked functions" if fortify else "not found"}]


# ---------- PE (Windows) ----------
def _pe(data):
    if data[:2] != b"MZ":
        return None
    try:
        pe, = struct.unpack_from("<I", data, 0x3C)
        if data[pe:pe + 4] != b"PE\0\0":
            return None
        opt = pe + 24
        magic, = struct.unpack_from("<H", data, opt)
        dllch, = struct.unpack_from("<H", data, opt + 70)
        is64 = magic == 0x20B
    except struct.error:
        return None
    f = lambda bit: bool(dllch & bit)  # noqa: E731
    rows = [{"name": "ASLR (DYNAMIC_BASE)", "ok": f(0x40), "value": "yes" if f(0x40) else "no"},
            {"name": "DEP (NX_COMPAT)", "ok": f(0x100), "value": "yes" if f(0x100) else "no"},
            {"name": "Control Flow Guard", "ok": f(0x4000), "value": "yes" if f(0x4000) else "no"}]
    if is64:
        rows.insert(1, {"name": "High-entropy ASLR", "ok": f(0x20), "value": "yes" if f(0x20) else "no"})
    else:
        rows.append({"name": "SafeSEH / no SEH", "ok": None, "value": "no SEH" if f(0x400) else "not checked"})
    return rows


def check_file(path):
    try:
        if os.path.getsize(path) > 600 * 1024 * 1024:
            return {"path": path, "error": "file too large to read"}
        with open(path, "rb") as f:
            data = f.read(MAX_READ)
    except OSError as e:
        return {"path": path, "error": e.strerror or "cannot read"}
    rows = _elf(data) or _pe(data)
    if rows is None:
        return {"path": path, "error": "not a program file DeezAI can read"}
    scored = [r for r in rows if r["ok"] is not None]
    score = sum(1 for r in scored if r["ok"])
    return {"path": path, "checks": rows, "score": score, "of": len(scored),
            "grade": "good" if score == len(scored) else "fair" if score >= len(scored) - 1 else "weak"}


INTERPRETERS = re.compile(r"^(python[\d.]*|node|bun|deno|java|ruby|perl|php|electron)(\.exe)?$", re.I)


def programs(agents):
    """Check the program file behind each running AI program (deduplicated)."""
    seen, out = set(), []
    for a in agents:
        for pid in (a.get("pids") or [])[:3]:
            try:
                exe = psutil.Process(pid).exe()
            except (psutil.NoSuchProcess, psutil.AccessDenied, OSError, ValueError):
                continue
            if not exe or exe in seen:
                continue
            seen.add(exe)
            r = check_file(exe)
            r["program"] = a["name"]
            if INTERPRETERS.match(os.path.basename(exe)):
                r["note"] = (f"{a['name']} runs inside {os.path.basename(exe)}, so this checks that runtime. "
                             "Code written in Python/JavaScript is protected from buffer overflows by the language itself; native add-ons are not checked.")
            out.append(r)
    return out


def crashes(names, days=7):
    """Recent crash reports that look like memory bugs, for the given program names (best effort)."""
    s, found = platform.system(), []
    pat = re.compile(r"segfault|stack smashing|buffer overflow detected|general protection|double free|heap corruption", re.I)
    if s == "Linux" and shutil.which("journalctl"):
        code, out = _run(["journalctl", "-k", "--no-pager", "-q", "--since", f"-{days}d", "-g", "segfault|general protection"], 20)
        code2, out2 = _run(["journalctl", "--user", "--no-pager", "-q", "--since", f"-{days}d", "-g", "stack smashing|buffer overflow detected|double free"], 20)
        lines = (out + "\n" + out2).splitlines()
    elif s == "Windows":
        code, out = _run(["powershell", "-NoProfile", "-Command",
                          f"Get-WinEvent -FilterHashtable @{{LogName='Application'; Id=1000; StartTime=(Get-Date).AddDays(-{days})}} -MaxEvents 200 "
                          "-ErrorAction SilentlyContinue | ForEach-Object { $_.TimeCreated.ToString('yyyy-MM-dd HH:mm') + ' ' + ($_.Message -split \"`n\")[0] + ' ' + $_.Properties[6].Value }"], 30)
        lines = out.splitlines()
        pat = re.compile(r"c0000005|c0000409|c0000374|Faulting", re.I)   # access violation, stack buffer overrun, heap corruption
    else:
        lines = []
    keys = [n.split(" (")[0].lower() for n in names]
    for l in lines:
        ll = l.lower()
        if pat.search(l) and (not keys or any(k and k.split()[0] in ll for k in keys)):
            found.append(l.strip()[:300])
    return found[-25:]


def report(agents):
    sysrows = system()
    progs = programs(agents)
    cr = crashes([a["name"] for a in agents])
    weak = [p for p in progs if p.get("grade") == "weak"]
    for p in weak:
        add("hardening", "LOW", f"Weak buffer-overflow defences: {p['program']}",
            f"{os.path.basename(p['path'])}: {', '.join(c['name'] for c in p['checks'] if c['ok'] is False)} missing")
    if any(r["ok"] is False and r["name"].startswith(("ASLR", "NX", "DEP")) for r in sysrows):
        add("hardening", "MEDIUM", "A basic memory protection is switched off", "; ".join(f"{r['name']}: {r['value']}" for r in sysrows if r["ok"] is False))
    if cr:
        add("hardening", "INFO", f"{len(cr)} recent crash report(s) that look like memory bugs", cr[-1])
    return {"system": sysrows, "programs": progs, "crashes": cr, "platform": platform.system()}
