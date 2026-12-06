# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Cryptography page: how DeezAI protects data, how ready this computer is for quantum computers,
and a short history of quantum computing with free places to learn (read-only).

Quantum computers running Shor's algorithm would break today's public-key maths (RSA, elliptic curves:
X25519, Ed25519, ECDSA). Symmetric ciphers and hashes (AES-256, SHA-256) stay safe; Grover's algorithm
only halves their strength. Attackers can record encrypted traffic now and decrypt it later
("harvest now, decrypt later"), which is why key exchange is moving to post-quantum algorithms first.
"""
import platform
import re
import shutil
import subprocess

UPDATED = "December 2026"

# What DeezAI itself uses, and whether a large quantum computer would break it.
DEEZAI = [
    {"what": "Your kept data and the vault", "alg": "AES-256-GCM", "kind": "symmetric", "quantum": "safe",
     "why": "Grover's algorithm only halves the strength: 256-bit stays at about 128-bit, which is still out of reach."},
    {"what": "Turning your passphrase into a key", "alg": "scrypt", "kind": "key derivation", "quantum": "safe",
     "why": "Memory-hard hashing. Quantum computers give no big speed-up; a long passphrase matters most."},
    {"what": "Checking signature updates are genuine", "alg": "Ed25519", "kind": "signature", "quantum": "vulnerable",
     "why": "Elliptic-curve signatures can be forged with Shor's algorithm on a large quantum computer. "
            "Planned: add ML-DSA (FIPS 204) alongside Ed25519."},
    {"what": "Pairing household devices", "alg": "X25519 + HKDF-SHA256, then AES-256-GCM", "kind": "key exchange", "quantum": "vulnerable",
     "why": "The key exchange could be broken later from a recording. It only carries finding titles and levels on your home network. "
            "Planned: hybrid X25519 + ML-KEM-768, as OpenSSH now uses."},
    {"what": "RSA keys you make with DeezAI (--rsa-gen, Cryptography page)", "alg": "RSA-3072 / RSA-4096, RSA-PSS with SHA-256", "kind": "signature", "quantum": "vulnerable",
     "why": "About 128-bit classical security at 3072 bits (NIST SP 800-57). Like all RSA, Shor's algorithm breaks it on a large quantum computer; "
            "key sizes under 2048 bits (for example 348, 512 or 1024) are already broken today and are flagged as insecure."},
    {"what": "Dashboard session tokens", "alg": "Random 256-bit tokens + HMAC compare", "kind": "symmetric", "quantum": "safe",
     "why": "Random secrets and hashes are not weakened in a useful way."},
]

STANDARDS = [
    {"id": "FIPS 203", "name": "ML-KEM (was CRYSTALS-Kyber)", "use": "Key exchange / encryption", "status": "Final, August 2024",
     "url": "https://csrc.nist.gov/pubs/fips/203/final"},
    {"id": "FIPS 204", "name": "ML-DSA (was CRYSTALS-Dilithium)", "use": "Digital signatures", "status": "Final, August 2024",
     "url": "https://csrc.nist.gov/pubs/fips/204/final"},
    {"id": "FIPS 205", "name": "SLH-DSA (was SPHINCS+)", "use": "Hash-based signatures (backup)", "status": "Final, August 2024",
     "url": "https://csrc.nist.gov/pubs/fips/205/final"},
    {"id": "FIPS 206", "name": "FN-DSA (was FALCON)", "use": "Small signatures", "status": "Draft; final expected late 2026 or early 2027",
     "url": "https://csrc.nist.gov/projects/post-quantum-cryptography"},
    {"id": "HQC", "name": "HQC (code-based)", "use": "Backup key exchange for ML-KEM", "status": "Selected March 2025; standard being written",
     "url": "https://csrc.nist.gov/news/2025/hqc-announced-as-a-4th-round-selection"},
]

TIMELINE = [
    ("1982", "The idea", "Richard Feynman argues that only a quantum machine could efficiently simulate nature."),
    ("1985", "Universal quantum computer", "David Deutsch at Oxford describes a quantum computer that can run any quantum program."),
    ("1994", "Shor's algorithm", "Peter Shor shows a quantum computer could factor large numbers fast, which would break RSA and elliptic-curve encryption."),
    ("1996", "Grover's algorithm", "Lov Grover finds a quantum search speed-up; it only halves the strength of keys like AES-256."),
    ("1998", "First quantum computers", "Two-qubit NMR machines run the first quantum algorithms: Jonathan Jones and Michele Mosca at Oxford, "
                                        "and Isaac Chuang's team (IBM, MIT, Berkeley) running Grover's search."),
    ("2001", "Factoring 15", "IBM's 7-qubit NMR computer runs Shor's algorithm and factors 15 = 3 × 5."),
    ("2011", "First commercial machine", "D-Wave sells the first commercial quantum computer (a quantum annealer)."),
    ("2016", "Quantum in the cloud", "IBM puts a real quantum processor online for anyone to use."),
    ("2019", "Quantum supremacy claim", "Google's 53-qubit Sycamore does a sampling task it says would take supercomputers thousands of years."),
    ("2023", "48 logical qubits", "Harvard, MIT and QuEra run algorithms on 48 error-corrected (logical) qubits."),
    ("2024", "Post-quantum standards", "NIST publishes FIPS 203, 204 and 205. Google's Willow chip shows errors falling as it grows."),
    ("2025", "PQ by default", "OpenSSH 10.0 makes hybrid ML-KEM its default key exchange. NIST picks HQC as a backup. "
                              "IBM shows Nighthawk and Loon on its road to fault tolerance by 2029."),
    ("2026", "Latest", "Quantinuum lists on Nasdaq in June. In November IBM announces Nighthawk r3: 520 programmable qubits "
                       "built for 10,000 operations, with two chips to be linked into a 1,040-qubit system in 2027. "
                       "No quantum computer can yet break real-world encryption."),
]

LEARN = [
    {"name": "IBM Quantum Learning", "url": "https://quantum.cloud.ibm.com/learning",
     "what": "Free courses from first steps to university level, plus real quantum hardware to try with Qiskit."},
    {"name": "Understanding quantum information and computation (IBM, John Watrous)", "url": "https://quantum.cloud.ibm.com/learning",
     "what": "Free four-course series with video lectures: basics, algorithms (including Shor), and error correction."},
    {"name": "Practical Introduction to Quantum-Safe Cryptography (IBM)", "url": "https://quantum.cloud.ibm.com/learning",
     "what": "Free course on why today's encryption is at risk and how the new algorithms work."},
    {"name": "NIST: What is post-quantum cryptography?", "url": "https://csrc.nist.gov/Projects/Post-Quantum-Cryptography",
     "what": "Plain-language introduction and the official standards."},
    {"name": "OpenSSH and post-quantum key exchange", "url": "https://www.openssh.com/pq.html",
     "what": "A short, clear explanation of 'harvest now, decrypt later' and why SSH changed its default."},
]


def _run(cmd, timeout=10):
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, check=False)
        return r.returncode, (r.stdout + r.stderr)[:200000].decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired):
        return -1, ""


def _ver(s):
    m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", s or "")
    return tuple(int(x or 0) for x in m.groups()) if m else None


def system():
    rows = []
    # OpenSSL (used by most programs for HTTPS)
    exe = shutil.which("openssl")
    if exe:
        _, out = _run([exe, "version"])
        v = _ver(out)
        _, kems = _run([exe, "list", "-kem-algorithms"])
        has = "ML-KEM" in kems.upper() or (v is not None and v >= (3, 5, 0))
        rows.append({"name": "OpenSSL", "value": out.strip().split("(")[0].strip() or "installed", "ok": has,
                     "why": "Has ML-KEM post-quantum key exchange." if has else "OpenSSL 3.5 or newer adds ML-KEM (post-quantum). Many Linux versions keep an older OpenSSL with security fixes, which is fine for now: web browsers such as Chrome, Edge and Firefox bring their own post-quantum key exchange for HTTPS."})
    else:
        import ssl
        rows.append({"name": "OpenSSL (Python's copy)", "value": ssl.OPENSSL_VERSION, "ok": None,
                     "why": "No openssl command found; this is the version Python uses."})
    # OpenSSH
    ssh = shutil.which("ssh")
    if ssh:
        _, out = _run([ssh, "-V"])
        _, kex = _run([ssh, "-Q", "kex"])
        v = _ver(out.split("OpenSSH_")[-1]) if "OpenSSH_" in out else None
        pq = [k for k in ("mlkem768x25519-sha256", "sntrup761x25519-sha512", "sntrup761x25519-sha512@openssh.com") if k in kex]
        default_pq = v is not None and v >= (9, 0, 0)
        rows.append({"name": "SSH (remote login)", "value": out.strip().split(",")[0] or "installed", "ok": bool(pq) and default_pq,
                     "why": (f"Post-quantum key exchange available ({pq[0]}) and used by default." if pq and default_pq
                             else "Post-quantum key exchange available but not the default in this version." if pq
                             else "No post-quantum key exchange. OpenSSH 9.0+ adds it; 10.0+ uses ML-KEM by default.")})
    # Python cryptography library (what DeezAI uses)
    try:
        import cryptography
        try:
            from cryptography.hazmat.primitives.asymmetric import mlkem  # noqa: F401
            pq = True
        except ImportError:
            pq = False
        rows.append({"name": "DeezAI's crypto library", "value": f"cryptography {cryptography.__version__}", "ok": pq,
                     "why": "Supports ML-KEM, so DeezAI can move household pairing to post-quantum." if pq else "No ML-KEM in this version yet."})
    except ImportError:
        pass
    rows.append(_disk_encryption())
    if platform.system() == "Windows":
        rows.append({"name": "Windows post-quantum support", "value": "check Windows Update", "ok": None,
                     "why": "Recent Windows 11 updates add ML-KEM and ML-DSA to Windows' built-in cryptography. Keep Windows updated."})
    return rows


def _disk_encryption():
    s = platform.system()
    if s == "Linux":
        code, out = _run(["lsblk", "-rno", "NAME,TYPE,FSTYPE,MOUNTPOINT"])
        if code != 0:
            return {"name": "Drive encryption", "value": "unknown", "ok": None, "why": "Could not list drives."}
        crypt = [l.split()[0] for l in out.splitlines() if " crypt" in l or "crypto_LUKS" in l]
        root_enc = any(l.split()[1:2] == ["crypt"] for l in out.splitlines())
        return {"name": "Drive encryption", "value": "LUKS on" if crypt else "not found", "ok": bool(crypt),
                "why": ("Your drive is encrypted with LUKS (AES), which stays safe against quantum computers." if root_enc or crypt
                        else "No encrypted drive found. If this computer is stolen, files can be read. Linux Mint can encrypt the drive at install time.")}
    if s == "Windows":
        code, out = _run(["powershell", "-NoProfile", "-Command", "(Get-BitLockerVolume -MountPoint $env:SystemDrive -ErrorAction Stop).ProtectionStatus"], 15)
        st = out.strip().splitlines()[-1] if out.strip() else ""
        if st in ("On", "1"):
            return {"name": "Drive encryption", "value": "BitLocker on", "ok": True, "why": "BitLocker uses AES, which stays safe against quantum computers."}
        if st in ("Off", "0"):
            return {"name": "Drive encryption", "value": "BitLocker off", "ok": False, "why": "If this computer is stolen, files can be read. Turn on BitLocker or Device encryption in Settings."}
        return {"name": "Drive encryption", "value": "unknown", "ok": None,
                "why": "Reading BitLocker status needs administrator rights. Check Settings > Privacy & security > Device encryption."}
    return {"name": "Drive encryption", "value": "unknown", "ok": None, "why": ""}


def report():
    from . import rsakeys, rules_update
    return {"updated": UPDATED, "deezai": DEEZAI, "system": system(), "standards": STANDARDS,
            "timeline": [{"year": y, "title": t, "text": x} for y, t, x in TIMELINE], "learn": LEARN,
            "rules": {**rules_update.status(), **rules_update.current()["crypto"]}, "rsa": {"policy": rsakeys.policy(), "keys": rsakeys.list_keys()}}
