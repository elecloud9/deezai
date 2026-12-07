# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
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
            "Planned (FR-109): hybrid X25519 + ML-KEM-1024 with HKDF-SHA384, the CNSA 2.0 sizes, instead of SHA-256."},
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

# Key sizes and what they are worth (NIST SP 800-57 strengths; NIST IR 8547 final, October 2026; NSA CNSA 1.0 / 2.0).
# bits = classical security strength. Every RSA and elliptic-curve size is broken by a large quantum computer.
KEYSIZES = [
    {"family": "RSA", "name": "RSA-1024", "bits": 80, "quantum": "broken", "nist": "Disallowed", "cnsa": "No", "verdict": "bad", "note": "Replace now."},
    {"family": "RSA", "name": "RSA-2048", "bits": 112, "quantum": "broken", "nist": "Deprecated after 2030, disallowed after 2035", "cnsa": "No", "verdict": "ok",
     "note": "Today's most common size. Fine for now; plan to move."},
    {"family": "RSA", "name": "RSA-3072", "bits": 128, "quantum": "broken", "nist": "Deprecated after 2030, disallowed after 2035", "cnsa": "CNSA 1.0 minimum", "verdict": "good",
     "note": "The smallest RSA size that matches AES-128."},
    {"family": "RSA", "name": "RSA-4096", "bits": 140, "quantum": "broken", "nist": "Deprecated after 2030, disallowed after 2035", "cnsa": "CNSA 1.0", "verdict": "good",
     "note": "About 140-bit strength (between the 128 and 192 levels). Stronger against today's computers, slower, and no safer against a quantum computer than RSA-2048."},
    {"family": "RSA", "name": "RSA-7680 / 15360", "bits": 192, "quantum": "broken", "nist": "Deprecated after 2030, disallowed after 2035", "cnsa": "-", "verdict": "ok",
     "note": "192 and 256-bit strength on paper, but very slow; nobody uses them."},
    {"family": "Elliptic curve", "name": "P-256 (secp256r1, ECDSA / ECDH)", "bits": 128, "quantum": "broken", "nist": "Deprecated after 2030, disallowed after 2035", "cnsa": "No", "verdict": "good",
     "note": "Same strength as RSA-3072 with much smaller keys."},
    {"family": "Elliptic curve", "name": "P-384 (secp384r1)", "bits": 192, "quantum": "broken", "nist": "Deprecated after 2030, disallowed after 2035", "cnsa": "CNSA 1.0", "verdict": "good",
     "note": "The 256 to 384 upgrade for elliptic curves: what CNSA 1.0 asks for."},
    {"family": "Elliptic curve", "name": "P-521", "bits": 256, "quantum": "broken", "nist": "Deprecated after 2030, disallowed after 2035", "cnsa": "-", "verdict": "good", "note": ""},
    {"family": "Elliptic curve", "name": "Ed25519 / X25519", "bits": 128, "quantum": "broken", "nist": "Deprecated after 2030, disallowed after 2035", "cnsa": "No", "verdict": "good",
     "note": "Modern default for SSH keys and signatures (DeezAI uses Ed25519 for signature updates)."},
    {"family": "Symmetric", "name": "AES-128", "bits": 128, "quantum": "weakened", "nist": "Approved", "cnsa": "No", "verdict": "good", "note": "Grover's algorithm halves it in theory; still approved."},
    {"family": "Symmetric", "name": "AES-256", "bits": 256, "quantum": "safe", "nist": "Approved", "cnsa": "CNSA 1.0 and 2.0", "verdict": "best",
     "note": "The largest AES size. DeezAI's vault and kept data already use AES-256-GCM."},
    {"family": "Hash", "name": "SHA-1", "bits": 63, "quantum": "weakened", "nist": "Disallowed for signatures; gone from validated modules after 2030", "cnsa": "No", "verdict": "bad", "note": "Collisions have been made in practice."},
    {"family": "Hash", "name": "SHA-256", "bits": 128, "quantum": "safe", "nist": "Approved", "cnsa": "No", "verdict": "good",
     "note": "Everywhere: file checksums, certificates, HKDF. DeezAI's release checksums use it."},
    {"family": "Hash", "name": "SHA-384", "bits": 192, "quantum": "safe", "nist": "Approved", "cnsa": "CNSA 1.0 and 2.0", "verdict": "best",
     "note": "The 256 to 384 upgrade for hashes: CNSA asks for SHA-384 (or SHA-512), e.g. TLS_AES_256_GCM_SHA384."},
    {"family": "Hash", "name": "SHA-512", "bits": 256, "quantum": "safe", "nist": "Approved", "cnsa": "CNSA 2.0", "verdict": "best", "note": ""},
    {"family": "Post-quantum", "name": "ML-KEM-768", "bits": 192, "quantum": "safe", "nist": "Approved (FIPS 203), NIST's default", "cnsa": "No", "verdict": "best", "note": "What OpenSSH and browsers use in hybrid key exchange."},
    {"family": "Post-quantum", "name": "ML-KEM-1024", "bits": 256, "quantum": "safe", "nist": "Approved (FIPS 203)", "cnsa": "CNSA 2.0", "verdict": "best", "note": ""},
    {"family": "Post-quantum", "name": "ML-DSA-65 / ML-DSA-87", "bits": 192, "quantum": "safe", "nist": "Approved (FIPS 204)", "cnsa": "CNSA 2.0 (ML-DSA-87)", "verdict": "best",
     "note": "Post-quantum signatures, replacing RSA and ECDSA signatures."},
]
SUITES = [
    {"name": "CNSA 1.0 (NSA, classical)", "items": "AES-256 · SHA-384 · ECDH and ECDSA on P-384 · RSA 3072-bit or larger (so RSA-4096 qualifies) · DH 3072-bit or larger",
     "note": "Still accepted during the move to CNSA 2.0."},
    {"name": "CNSA 2.0 (NSA, quantum-resistant)", "items": "AES-256 · SHA-384 or SHA-512 · ML-KEM-1024 · ML-DSA-87 · LMS and XMSS for firmware signing",
     "note": "New national-security systems must support it; NSA expects the switch to be complete by 2035, with hybrids allowed in between."},
    {"name": "NIST IR 8547 (final, October 2026)", "items": "Every RSA, ECDSA, EdDSA, DH and ECDH size: deprecated after 2030, disallowed after 2035. AES, SHA-2 and SHA-3 stay approved.",
     "note": "The draft had kept RSA-3072, P-256 and Ed25519 until 2035; the final report deprecates them after 2030 too."},
]
STD_LINKS = [
    {"name": "NIST IR 8547: transition to post-quantum standards", "url": "https://csrc.nist.gov/pubs/ir/8547/final"},
    {"name": "NIST SP 800-57 Part 1: key sizes and strengths", "url": "https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final"},
    {"name": "NSA CNSA 2.0 (advisory and FAQ)", "url": "https://media.defense.gov/2022/Sep/07/2003071834/-1/-1/0/CSA_CNSA_2.0_ALGORITHMS_.PDF"},
    {"name": "NCSC: next steps in preparing for post-quantum cryptography", "url": "https://www.ncsc.gov.uk/whitepaper/next-steps-preparing-for-post-quantum-cryptography"},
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
    return {"updated": UPDATED, "deezai": DEEZAI, "system": system(), "standards": STANDARDS, "keysizes": KEYSIZES, "suites": SUITES, "std_links": STD_LINKS,
            "timeline": [{"year": y, "title": t, "text": x} for y, t, x in TIMELINE], "learn": LEARN}


def _strength(fam, size):
    """Classical security bits for a public key (NIST SP 800-57; RSA-4096 is about 140)."""
    if fam == "RSA":
        for limit, bits in ((15360, 256), (7680, 192), (4096, 140), (3072, 128), (2048, 112), (1024, 80)):
            if size >= limit:
                return bits
        return 0
    return {256: 128, 384: 192, 521: 256, 255: 128, 448: 224}.get(size, size // 2)


def keycheck(text):
    """What a pasted PUBLIC key or certificate is and how strong it is. Never accepts private keys; nothing is kept."""
    from cryptography import x509
    from cryptography.exceptions import UnsupportedAlgorithm
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import dsa, ec, ed448, ed25519, rsa
    text = str(text or "")[:20000].strip()
    if not text:
        return {"ok": False, "error": "Paste a public key (.pub, PEM) or a certificate."}
    if "PRIVATE KEY" in text.upper():
        return {"ok": False, "error": "That is a PRIVATE key. Never paste a private key anywhere: it was not read or kept. Paste the public half (the .pub file) instead."}
    cert, pub = None, None
    try:
        if "BEGIN CERTIFICATE" in text:
            cert = x509.load_pem_x509_certificate(text.encode())
            pub = cert.public_key()
        elif "BEGIN" in text:
            pub = serialization.load_pem_public_key(text.encode())
        else:
            pub = serialization.load_ssh_public_key(text.split("\n")[0].strip().encode())
    except (ValueError, TypeError, IndexError, UnsupportedAlgorithm):
        return {"ok": False, "error": "Not a public key or certificate DeezAI can read (OpenSSH .pub line, PEM public key or PEM certificate)."}
    if isinstance(pub, rsa.RSAPublicKey):
        fam, size, name = "RSA", pub.key_size, f"RSA-{pub.key_size}"
    elif isinstance(pub, ec.EllipticCurvePublicKey):
        fam, size, name = "Elliptic curve", pub.curve.key_size, {"secp256r1": "P-256", "secp384r1": "P-384", "secp521r1": "P-521"}.get(pub.curve.name, pub.curve.name)
    elif isinstance(pub, ed25519.Ed25519PublicKey):
        fam, size, name = "Elliptic curve", 255, "Ed25519"
    elif isinstance(pub, ed448.Ed448PublicKey):
        fam, size, name = "Elliptic curve", 448, "Ed448"
    elif isinstance(pub, dsa.DSAPublicKey):
        fam, size, name = "DSA", pub.key_size, f"DSA-{pub.key_size}"
    else:
        return {"ok": False, "error": "A key type DeezAI does not know yet."}
    bits = _strength(fam, size) if fam != "DSA" else 0
    cnsa1 = (fam == "RSA" and size >= 3072) or name in ("P-384",)
    if fam == "DSA" or bits < 112:
        verdict, advice = "bad", "Too weak or retired. Make a new key: ssh-keygen -t ed25519, or RSA-4096 / P-384 where a policy asks for CNSA."
    elif bits == 112:
        verdict, advice = "ok", "Fine today, deprecated after 2030. Next time you rotate, use Ed25519, P-384 or RSA-4096."
    else:
        verdict, advice = "good", "Strong against today's computers."
    out = {"ok": True, "type": name, "family": fam, "size": size, "bits": bits, "quantum": "broken by a large quantum computer (Shor's algorithm)",
           "nist": "Deprecated after 2030, disallowed after 2035 (NIST IR 8547)" if fam in ("RSA", "Elliptic curve") else "Disallowed",
           "cnsa1": cnsa1, "verdict": verdict, "advice": advice + " For the long term, plan for post-quantum signatures (ML-DSA) and key exchange (ML-KEM)."}
    if cert is not None:
        h = cert.signature_hash_algorithm
        out["cert"] = {"subject": cert.subject.rfc4514_string()[:200], "issuer": cert.issuer.rfc4514_string()[:200],
                       "expires": cert.not_valid_after_utc.date().isoformat(), "hash": h.name.upper() if h else "none (EdDSA)",
                       "hash_ok": (h is None) or h.name not in ("md5", "sha1")}
    return out
