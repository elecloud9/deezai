# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Household hub: family devices send their DeezAI findings to one computer on the home network.

Pairing (once per device):
  1. On the hub: dashboard > Household > "Pair a device" shows a one-time code (valid 10 minutes, 5 tries).
  2. On the device:  python deezai.py --pair http://<hub address>:8765 <CODE>
  3. Both sides do an X25519 key exchange, proven with the code (HMAC both ways), so a stranger on the
     network can neither pair nor pretend to be the hub. The shared key comes from HKDF-SHA256.
Reports: AES-256-GCM with the device's own key, device id as associated data, a timestamp within 5 minutes
and a never-reused nonce. Only metadata goes: time, section, attention level and title. Never details,
addresses, content or the vault. Reports are accepted only from private (home or office) addresses.
"""
import base64
import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import socket
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from . import core
from .core import _jdump, _jload

PAIR_TTL, PAIR_TRIES = 600, 5
CLOCK_SKEW = 300
MAX_DEVICES, MAX_FINDINGS_PER_REPORT, MAX_HISTORY, MAX_BODY = 50, 200, 100, 65536
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"       # no 0/O or 1/I
_pairing = {}                                       # in memory only: code, expiry, tries, hub key
_seen_nonces = OrderedDict()                        # (device, nonce) -> time; bounded replay guard


def _b64(b):
    return base64.b64encode(b).decode()


def _unb64(s, n=None):
    raw = base64.b64decode(str(s), validate=True)
    if n is not None and len(raw) != n:
        raise ValueError("wrong length")
    return raw


def _pub(priv):
    return priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)


def _derive(priv, peer_pub, code, dev_pub, hub_pub):
    shared = priv.exchange(X25519PublicKey.from_public_bytes(peer_pub))
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=code.encode(), info=b"deezai-hub v1|" + dev_pub + hub_pub).derive(shared)


def _mac(code, *parts):
    return hmac.new(code.encode(), b"|".join(p if isinstance(p, bytes) else str(p).encode() for p in parts), hashlib.sha256).hexdigest()


def _norm(code):
    return "".join(c for c in str(code).upper() if c in ALPHABET)


# ---------------------------------------------------------------- hub side
def hub_path():
    return os.path.join(core.LOG_DIR or ".", "hub.json")


def load_hub():
    h = _jload(hub_path(), {})
    h.setdefault("devices", {})
    return h


def start_pairing():
    code = "".join(secrets.choice(ALPHABET) for _ in range(8))
    _pairing.clear()
    _pairing.update({"code": code, "expires": time.time() + PAIR_TTL, "tries": 0, "key": X25519PrivateKey.generate()})
    return {"code": code[:4] + "-" + code[4:], "expires_in": PAIR_TTL}


def private_source(ip):
    try:
        a = ipaddress.ip_address(ip)
        return a.is_private or a.is_loopback
    except ValueError:
        return False


def handle_pair(body):
    """Hub: a device asks to pair. Returns (status, reply dict)."""
    if not _pairing or time.time() > _pairing["expires"]:
        return 403, {"error": "No pairing is open on the hub. Press 'Pair a device' there first."}
    _pairing["tries"] += 1
    if _pairing["tries"] > PAIR_TRIES:
        _pairing.clear()
        return 403, {"error": "Too many tries. Start pairing again on the hub."}
    try:
        name = str(body.get("name", ""))[:60] or "device"
        dev_pub = _unb64(body.get("dev_pub"), 32)
        if not hmac.compare_digest(_mac(_pairing["code"], "pair", name, dev_pub), str(body.get("mac", ""))):
            return 403, {"error": "Wrong code."}
    except (ValueError, TypeError):
        return 400, {"error": "Bad request."}
    hub = load_hub()
    if len(hub["devices"]) >= MAX_DEVICES:
        return 403, {"error": "The hub already has the most devices it allows."}
    code, priv = _pairing["code"], _pairing["key"]
    hub_pub = _pub(priv)
    device_id = secrets.token_hex(8)
    key = _derive(priv, dev_pub, code, dev_pub, hub_pub)
    hub["devices"][device_id] = {"name": name, "key": _b64(key), "paired": core.now(), "last_seen": None,
                                 "latest": [], "history": []}
    _jdump(hub_path(), hub)
    _pairing.clear()                                  # one device per code
    return 200, {"device_id": device_id, "hub_pub": _b64(hub_pub), "mac": _mac(code, "hubok", device_id, hub_pub)}


def handle_report(body, now=None):
    """Hub: an encrypted report from a paired device. Returns (status, reply dict)."""
    now = time.time() if now is None else now
    hub = load_hub()
    dev = hub["devices"].get(str(body.get("device_id", "")))
    if not dev:
        return 403, {"error": "Unknown device. Pair it again."}
    try:
        nonce = _unb64(body.get("nonce"), 12)
        plain = AESGCM(_unb64(dev["key"], 32)).decrypt(nonce, _unb64(body.get("ct")), str(body["device_id"]).encode())
        report = json.loads(plain)
    except Exception:
        return 403, {"error": "Report could not be verified."}
    if abs(now - float(report.get("ts", 0))) > CLOCK_SKEW:
        return 403, {"error": "Report is too old or the clocks differ by more than 5 minutes."}
    tag = (body["device_id"], body["nonce"])
    if tag in _seen_nonces:
        return 403, {"error": "Report was already received."}
    _seen_nonces[tag] = now
    while len(_seen_nonces) > 4096:
        _seen_nonces.popitem(last=False)
    keep = []
    for f in list(report.get("findings", []))[:MAX_FINDINGS_PER_REPORT]:
        if isinstance(f, dict):
            keep.append({k: str(f.get(k, ""))[:200] for k in ("time", "section", "risk", "title")})
    counts = {r: sum(1 for f in keep if f["risk"] == r) for r in core.RISK_ORDER}
    dev.update({"last_seen": core.now(), "host": str(report.get("host", ""))[:80], "latest": keep})
    dev["history"] = (dev["history"] + [{"time": core.now(), **counts}])[-MAX_HISTORY:]
    _jdump(hub_path(), hub)
    if counts.get("HIGH"):
        core.add("household", "HIGH", f"{dev['name']} has {counts['HIGH']} thing(s) that need a look",
                 "; ".join(f["title"] for f in keep if f["risk"] == "HIGH")[:300])
    return 200, {"ok": True}


def household():
    """For the dashboard: devices without their keys."""
    out = []
    for did, d in load_hub()["devices"].items():
        last = d["history"][-1] if d["history"] else {}
        out.append({"id": did, "name": d["name"], "host": d.get("host", ""), "paired": d["paired"], "last_seen": d["last_seen"],
                    "counts": {k: last.get(k, 0) for k in core.RISK_ORDER},
                    "top": [f for f in d["latest"] if f["risk"] in ("HIGH", "MEDIUM")][:8]})
    return {"devices": out, "pairing_open": bool(_pairing) and time.time() < _pairing.get("expires", 0)}


def remove_device(device_id):
    hub = load_hub()
    hub["devices"].pop(str(device_id), None)
    _jdump(hub_path(), hub)


# ---------------------------------------------------------------- device side
def client_path():
    return os.path.join(core.LOG_DIR or ".", "hub_client.json")


def _post(url, body, timeout=15):
    if not str(url).startswith(("http://", "https://")):
        return 0, {"error": "only http(s) hub addresses are allowed"}
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # nosec B310 - scheme checked above
            return r.status, json.loads(r.read(MAX_BODY) or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read(MAX_BODY) or b"{}")
        except ValueError:
            return e.code, {"error": f"hub said {e.code}"}


def pair(hub_url, code, name=None):
    """Device: pair with a hub using the code it shows. Returns a message."""
    code = _norm(code)
    hub_url = hub_url.rstrip("/")
    host = urllib.parse.urlparse(hub_url).hostname or ""
    try:
        ip = socket.gethostbyname(host)
    except OSError:
        return "Could not find the hub at that address."
    if not private_source(ip):
        return "The hub must be on your home or office network (a private address)."
    name = (name or socket.gethostname())[:60]
    priv = X25519PrivateKey.generate()
    dev_pub = _pub(priv)
    status, reply = _post(hub_url + "/hub/pair", {"name": name, "dev_pub": _b64(dev_pub), "mac": _mac(code, "pair", name, dev_pub)})
    if status != 200:
        return "Pairing refused: " + str(reply.get("error", status))
    hub_pub = _unb64(reply["hub_pub"], 32)
    if not hmac.compare_digest(_mac(code, "hubok", reply["device_id"], hub_pub), str(reply.get("mac", ""))):
        return "The hub could not prove it knows the code; nothing was saved."
    key = _derive(priv, hub_pub, code, dev_pub, hub_pub)
    _jdump(client_path(), {"hub": hub_url, "device_id": reply["device_id"], "key": _b64(key), "name": name})
    return f"Paired with the hub as '{name}'. Findings (titles and levels only) will be sent to it."


def make_report(client, findings, now=None):
    payload = {"ts": time.time() if now is None else now, "host": socket.gethostname(),
               "findings": [{k: f.get(k, "") for k in ("time", "section", "risk", "title")} for f in findings[-MAX_FINDINGS_PER_REPORT:]]}
    nonce = os.urandom(12)
    ct = AESGCM(_unb64(client["key"], 32)).encrypt(nonce, json.dumps(payload).encode(), client["device_id"].encode())
    return {"device_id": client["device_id"], "nonce": _b64(nonce), "ct": _b64(ct)}


def send_report(findings=None):
    client = _jload(client_path(), None)
    if not client:
        return "This device is not paired with a hub."
    findings = list(core.findings) if findings is None else findings
    status, reply = _post(client["hub"] + "/hub/report", make_report(client, findings))
    return "Sent to the hub." if status == 200 else "The hub refused the report: " + str(reply.get("error", status))

