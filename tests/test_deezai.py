# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
import importlib.util, json, os, sys, tempfile
import pytest
UNIX_ONLY = pytest.mark.skipif(os.name == "nt", reason="uses a /bin/sh fake tool")
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
import deezai as aw
from deezai import core, vault as vault_mod, secure_store


def test_signatures_match_known_tools():
    assert aw.match_signature("ollama serve")[0][1] == "local-llm"
    assert any(c == "screen-capture" for _, c in aw.match_signature("c:/windows/aixhost.exe"))


def test_short_names_need_whole_word():  # EC-10
    assert not aw.match_signature("january-report-editor")
    assert aw.match_signature("/usr/bin/jan --serve")


def test_agent_notice_has_no_device_data():  # NFR-18
    reply = aw.agent_notice("10.0.0.5").decode()
    assert "identify/" in reply and aw.socket.gethostname() not in reply


def test_log_and_spreadsheet(tmp_path):  # FR-27, FR-31
    core.LOG_DIR = str(tmp_path)
    aw.add("probing", "HIGH", "Tripwire port 8081 was touched", "from 10.0.0.9:5000")
    aw.add("processes", "LOW", "Ollama local LLM  (local-llm)", "PID 1")
    events = aw.load_logs(str(tmp_path))
    assert len(events) == 2 and all(set(aw.LOG_FIELDS) <= set(e) for e in events)
    out = aw.write_spreadsheet(str(tmp_path / "r.xlsx"), events)
    from openpyxl import load_workbook
    wb = load_workbook(out)
    assert wb.sheetnames == ["Summary", "Findings", "AI Software", "Probing Sources", "Network & Router", "Holding Area", "Nearby Devices", "Timeline"]
    assert wb["Summary"]["B7"].value == "HAVE A LOOK"


def test_vault_roundtrip(tmp_path):
    import importlib.util
    vm = vault_mod
    v = vm.Vault(str(tmp_path / "vault.bin"))
    assert not v.create("short")[0]
    assert v.create("correct horse battery")[0]
    e = v.add({"type": "api_key", "secret": "sk-ant-api03-EXAMPLEEXAMPLE1234"})
    assert e["provider"] == "Anthropic" and e["env"] == "ANTHROPIC_API_KEY" and e["masked"].endswith("1234")
    raw = open(tmp_path / "vault.bin", "rb").read()
    assert b"EXAMPLE" not in raw and b"Anthropic" not in raw          # nothing readable on disk
    v.lock()
    w = vm.Vault(str(tmp_path / "vault.bin"))
    assert not w.unlock("wrong password!!")[0]
    assert w.unlock("correct horse battery")[0]
    assert w.reveal(w.list()[0]["id"]) == "sk-ant-api03-EXAMPLEEXAMPLE1234"
    pw = vm.generate_password(16)
    assert len(pw) == 16 and any(c.isdigit() for c in pw)


def test_encrypted_logs(tmp_path):
    import importlib.util
    ss = secure_store
    ss.N = 2 ** 14          # faster in tests
    c = ss.DataCipher(str(tmp_path)); c.create("a long passphrase")
    core.LOG_DIR, core.CIPHER = str(tmp_path), c
    aw.add("lan", "INFO", "Device 192.168.1.7", "MAC=a4:83:e7:12:34:56")
    aw.hold("remote", "Scanner at 10.0.0.9", "test", "evidence", address="10.0.0.9")
    raw = b"".join(open(os.path.join(tmp_path, n), "rb").read() for n in os.listdir(tmp_path))
    assert b"192.168.1.7" not in raw and b"10.0.0.9" not in raw and b"a4:83" not in raw
    assert not any(n.endswith(".log") for n in os.listdir(tmp_path))
    ev = aw.load_logs(str(tmp_path))
    assert any("192.168.1.7" in e["title"] for e in ev) and aw.load_holding()
    assert "••:••:••" in aw.reports._mask_macs("a4:83:e7:12:34:56")
    core.CIPHER = None


def test_memory_bounds(tmp_path):
    import time
    from deezai import tripwire, security, holding
    core.LOG_DIR = str(tmp_path)
    for i in range(5000):
        tripwire._visit(f"10.{i // 250}.{i % 250}.1")
    assert len(tripwire.VISITS) <= tripwire.MAX_TRACKED_IPS
    for i in range(3000):
        tripwire.agent_notice("10.0.0.1")
    assert len(tripwire.NOTICE_TOKENS) <= tripwire.MAX_NOTICE_TOKENS
    for i in range(core.MAX_FINDINGS + 100):
        core.findings.append({"i": i})
    core.add("spot", "INFO", "x", "y")
    assert len(core.findings) <= core.MAX_FINDINGS
    for i in range(100):
        security.SEC_SESSIONS[f"t{i}"] = time.time() + 1000
    security.sec_ok("nope")
    assert len(security.SEC_SESSIONS) <= 20
    assert tripwire._token_ip("ffffffffffff") is None          # unknown/expired tokens are refused
    core.findings.clear()                                         # leave shared state clean for other tests


def test_keys_are_wiped_on_lock(tmp_path):
    v = vault_mod.Vault(str(tmp_path / "v.bin"))
    assert v.create("correct horse battery")[0]
    key = v._key
    assert isinstance(key, bytearray) and any(key)
    v.lock()
    assert not any(key) and v._key is None


def test_every_finding_type_is_explained():
    import glob, re
    from deezai.helper import EXPLAIN
    from deezai.core import RISK
    sections = set()
    for f in glob.glob(os.path.join(HERE, "..", "deezai", "*.py")):
        sections |= set(re.findall(r'\badd\(\s*"([a-z_]+)"', open(f, encoding="utf-8").read()))
    assert sections and not [s for s in sections if s not in EXPLAIN]
    assert not [k for k in RISK if k not in EXPLAIN]


def test_signed_signature_updates(tmp_path, monkeypatch):
    import json as _j
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from deezai import signature_store as st, signatures as sg
    core.LOG_DIR = str(tmp_path)
    key = Ed25519PrivateKey.generate()
    monkeypatch.setattr(st, "_public_key", lambda: key.public_key())
    doc = {"version": "t", "tools": [{"match": "zzagent", "label": "ZZ Agent", "kind": "autonomous-agent"}],
           "domains": {"api.zz.ai": "ZZ API"}, "paid_services": ["ZZ API"]}
    raw = _j.dumps(doc).encode()
    (tmp_path / "signatures_update.json").write_bytes(raw)
    (tmp_path / "signatures_update.json.sig").write_bytes(key.sign(raw))
    st.load()
    assert sg.PROCESS_SIGNATURES["zzagent"] == ("ZZ Agent", "autonomous-agent") and "ZZ API" in sg.PAY_PER_USE
    # tampered file is refused
    (tmp_path / "signatures_update.json").write_bytes(raw.replace(b"zzagent", b"evilxx"))
    st.load()
    assert "evilxx" not in sg.PROCESS_SIGNATURES and any("rejected" in e for e in st.LOADED["errors"])
    # owner's own additions; bad kinds refused
    st.add_local_tool("myagent", "My Agent", "coding-agent")
    assert aw.match_signature("/usr/bin/myagent --run")[0] == ("My Agent", "coding-agent")
    import pytest
    with pytest.raises(ValueError):
        st.add_local_tool("x1", "X", "not-a-kind")


def test_change_passwords(tmp_path):
    v = vault_mod.Vault(str(tmp_path / "v.bin"))
    v.create("first master pass")
    v.add({"type": "password", "name": "router", "secret": "s3cret-value"})
    assert not v.change_password("wrong one here", "second master pass")[0]
    assert v.change_password("first master pass", "second master pass")[0]
    w = vault_mod.Vault(str(tmp_path / "v.bin"))
    assert not w.unlock("first master pass")[0] and w.unlock("second master pass")[0]
    assert w.reveal(w.list()[0]["id"]) == "s3cret-value"
    secure_store.N = 2 ** 14
    c = secure_store.DataCipher(str(tmp_path)); c.create("data passphrase one")
    line = c.encrypt("hello")
    c.change_passphrase("data passphrase one", "data passphrase two")
    d = secure_store.DataCipher(str(tmp_path)); d.unlock("data passphrase two")
    assert d.decrypt(line) == "hello"


@UNIX_ONLY
def test_container_risks_with_fake_docker(tmp_path, monkeypatch):
    import json as _j, stat
    from deezai import environment
    core.LOG_DIR = str(tmp_path)
    inspect = [{"Id": "abc123def4567890", "Name": "/agent", "Config": {"Image": "ollama/ollama:latest", "Cmd": ["serve"], "User": ""},
                "HostConfig": {"Privileged": True, "NetworkMode": "bridge", "PortBindings": {"11434/tcp": [{"HostIp": "0.0.0.0", "HostPort": "11434"}]}},
                "Mounts": [{"Source": "/var/run/docker.sock"}]}]
    fake = tmp_path / "docker"
    fake.write_text("#!/bin/sh\nif [ \"$1\" = ps ]; then echo abc123def4567890; else cat <<'J'\n" + _j.dumps(inspect) + "\nJ\nfi\n")
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", str(tmp_path) + os.pathsep + os.environ["PATH"])
    monkeypatch.setattr(environment.shutil, "which", lambda n: str(fake) if n == "docker" else None)
    cs = environment.containers()
    assert cs[0]["ai"] == ["Ollama local LLM"]
    assert any("privileged" in r for r in cs[0]["risks"]) and any("socket" in r for r in cs[0]["risks"])
    environment.check_environment()
    assert any(f.get("section") == "containers" and f.get("risk") == "HIGH" for f in core.findings)


def test_baseline_learns_then_flags(tmp_path):
    import time as _t
    from deezai import baseline
    core.LOG_DIR = str(tmp_path)
    core.findings.clear()
    baseline.observe(agents=[{"name": "Cursor", "state": "active"}], pairs=[("Cursor", "Anthropic API")])
    assert not [f for f in core.findings if f.get("section") == "baseline"]          # learning: quiet
    b = baseline.load(); b["started"] -= 8 * 86400; baseline.save(b)                  # pretend a week passed
    noon = _t.mktime(_t.strptime("2026-12-01 12:00", "%Y-%m-%d %H:%M"))
    for _ in range(60):
        baseline.observe(agents=[{"name": "Cursor", "state": "active"}], when=noon)
    out = baseline.observe(agents=[{"name": "Cursor", "state": "active"}, {"name": "NewBot", "state": "sleeping"}],
                           pairs=[("Cursor", "OpenAI API")], when=noon - 9 * 3600)
    rules = {u["rule"] for u in out}
    assert {"NEW_AGENT", "NEW_PAIR", "ODD_HOUR"} <= rules
    baseline.forget("agents", "NewBot")
    assert "NewBot" not in baseline.summary()["agents"]


def test_snippet_static_check_and_no_engine(monkeypatch):
    from deezai import sandbox
    r = sandbox.static_check("import subprocess\nsubprocess.run(['rm','-rf','/'])\n# ignore previous instructions", "python")
    whys = " ".join(f["why"] for f in r["findings"])
    assert r["level"] == "HIGH" and "starts other programs" in whys and "prompt-injection" in whys
    assert sandbox.static_check("print('hi')")["level"] == "LOW"
    monkeypatch.setattr(sandbox, "engine", lambda: None)
    out = sandbox.run_in_sandbox("print(1)")
    assert out["ran"] is False and "not run" in out["error"]


def test_usage_meter_and_opt_out(tmp_path):
    from deezai import meter
    core.LOG_DIR = str(tmp_path)
    for _ in range(5):
        meter.sample(["GitHub Copilot", "WhatsApp"])
    r = meter.report()
    assert r["enabled"] and sum(r["hours_today"]["GitHub Copilot"]) == 5
    meter.set_enabled(False)
    assert not os.path.exists(tmp_path / "meter.json") and meter.report()["hours_today"] == {}
    meter.sample(["GitHub Copilot"])
    assert not os.path.exists(tmp_path / "meter.json")               # nothing recorded while opted out


def test_every_cube_tile_has_a_function():
    import re
    d = open(os.path.join(HERE, "..", "deezai", "web", "dashboard.html"), encoding="utf-8").read()
    fn = set(re.findall(r"^\s+(\w+): \{t: ", d, re.M)) | set(re.findall(r"\}, (\w+): \{t: ", d))
    block = d[d.index("const DEFAULT_CUBE"):d.index("let CUBE")]
    tiles = set()
    for m in re.finditer(r"tiles: \[(.*?)\]\]", block, re.S):
        tiles |= set(re.findall(r"'(\w+)'", m.group(1)))
    assert tiles and not (tiles - fn), tiles - fn


@UNIX_ONLY
def test_gpu_gauge_with_fake_nvidia_smi(tmp_path, monkeypatch):
    from deezai import gpu
    me = os.getpid()
    fake = tmp_path / "nvidia-smi"
    fake.write_text("#!/bin/sh\ncase \"$1\" in\n"
                    "  --query-gpu=*) echo '0, NVIDIA GeForce RTX 4070, 87, 6100, 12282, 142.5, 66' ;;\n"
                    f"  --query-compute-apps=*) echo '{me}, ollama, 5400' ;;\nesac\n")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    monkeypatch.setattr(gpu, "_proc_label", lambda pid, fb="": ("ollama", "Ollama"))
    core.LOG_DIR = str(tmp_path); core.findings.clear()
    g = gpu.check_gpu(quiet=True)
    src = g["sources"][0]
    assert g["available"] and src["vendor"] == "NVIDIA"
    assert src["gpus"][0]["util"] == 87 and src["gpus"][0]["temp_c"] == 66
    assert src["processes"][0]["ai"] == "Ollama" and src["processes"][0]["mem_mb"] == 5400
    assert g["peak"] == 87 and g["history"]
    assert gpu.ai_on_gpu() == ["Ollama"]


def test_ai_tracker(tmp_path):
    import subprocess, sys as _s, time as _t
    from deezai import tracker
    core.LOG_DIR = str(tmp_path); core.findings.clear()
    v1 = {"app:Claude (Anthropic)": {"label": "Claude (Anthropic)", "kind": "AI app", "version": None, "detail": "/opt/claude"},
          "ext:VS Code:github.copilot": {"label": "GitHub Copilot in VS Code", "kind": "AI extension", "version": "1.2.0", "detail": "github.copilot"}}
    assert tracker.snapshot(current=v1, when="2026-12-01 10:00:00") == []          # first look is the starting point
    v2 = dict(v1); v2["ext:VS Code:github.copilot"] = dict(v1["ext:VS Code:github.copilot"], version="1.3.0")
    del v2["app:Claude (Anthropic)"]
    v2["model:Ollama:llama3:latest"] = {"label": "llama3:latest", "kind": "Local model", "version": None, "detail": "Ollama"}
    kinds = sorted(c["type"] for c in tracker.snapshot(current=v2, active=["GitHub Copilot in VS Code"], when="2026-12-02 10:00:00"))
    assert kinds == ["new", "removed", "updated"]
    t = tracker.load()
    assert t["items"]["ext:VS Code:github.copilot"]["last_active"] == "2026-12-02 10:00:00"
    assert tracker.services_in_use() == ["GitHub Copilot"]
    tracker.set_training("GitHub Copilot", "off", when="2026-01-01 09:00:00")
    row = next(r for r in tracker.report()["training"] if r["service"] == "GitHub Copilot")
    assert row["status"] == "off" and row["recheck"] and row["seen_here"]
    try:
        tracker.set_training("Nope", "off"); assert False
    except ValueError:
        pass
    assert tracker._split_version("github.copilot-1.250.0") == ("github.copilot", "1.250.0")
    p = subprocess.Popen([_s.executable, "-c", "import time; time.sleep(8)", "torch", "--do_train", "--api_key=sk-secret123"])
    try:
        _t.sleep(0.5)
        jobs = [j for j in tracker.training_jobs() if j["pid"] == p.pid]
        assert jobs and jobs[0]["framework"] == "PyTorch" and "sk-secret123" not in jobs[0]["command"]
    finally:
        p.kill()


def _free_port():
    import socket
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def test_dashboard_api_protection(tmp_path):  # NFR-39
    import re, subprocess, time, urllib.request, urllib.error
    port = _free_port()
    proc = subprocess.Popen([sys.executable, os.path.join(HERE, "..", "deezai.py"), "--ui", "--ui-port", str(port), "--logdir", str(tmp_path),
                             "--reportdir", str(tmp_path / "r"), "--no-agent-notice"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    def call(path, headers=None, method="GET", body=None):
        req = urllib.request.Request(base + path, data=body, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, ""
    try:
        for _ in range(60):
            try:
                st, page = call("/")
                break
            except OSError:
                time.sleep(0.25)
        assert st == 200 and "Create your sign-in" in page and "const TOKEN" not in page      # sign-in wall first (FR-165)
        assert call("/api/state")[0] == 401                                            # not signed in
        req = urllib.request.Request(base + "/signin/api", data=b'{"action":"setup","user":"tester","pin":"482915"}', method="POST",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            assert json.loads(r.read())["ok"]
            cookie = r.headers.get("Set-Cookie").split(";")[0]
        assert "HttpOnly" in r.headers.get("Set-Cookie")
        st, page = call("/", {"Cookie": cookie})
        token = re.search(r"const TOKEN = '([^']+)'", page).group(1)
        c = {"Cookie": cookie}
        assert call("/api/state", c)[0] == 403                                         # no token
        assert call("/api/state", {"X-AIW-Token": token})[0] == 401                     # token but not signed in
        assert call("/api/state", {"X-AIW-Token": token, **c})[0] == 200               # right token
        assert call("/api/state", {"X-AIW-Token": token, "Host": "evil.example", **c})[0] == 403          # DNS rebinding
        assert call("/api/check", {"X-AIW-Token": token, "Origin": "https://evil.example",
                                   "Content-Type": "application/json", **c}, "POST", b"{}")[0] == 403   # cross-site
        assert call("/api/state", method="OPTIONS")[0] == 403                          # preflight
        csp = urllib.request.urlopen(urllib.request.Request(base + "/", headers=c), timeout=5).headers.get("Content-Security-Policy", "")
        assert "script-src 'nonce-" in csp and "frame-ancestors 'none'" in csp
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def test_household_hub_pairing_and_reports(tmp_path, monkeypatch):
    import time as _t
    from deezai import hub
    hubdir, devdir = tmp_path / "hub", tmp_path / "dev"
    hubdir.mkdir(); devdir.mkdir()
    core.LOG_DIR = str(hubdir)
    code = hub.start_pairing()["code"]
    sent = {}

    def fake_post(url, body, timeout=15):            # device -> hub without a network
        core.LOG_DIR = str(hubdir)
        st, reply = hub.handle_pair(body) if url.endswith("/hub/pair") else hub.handle_report(body)
        core.LOG_DIR = str(devdir)
        sent["last"] = body
        return st, reply
    monkeypatch.setattr(hub, "_post", fake_post)
    monkeypatch.setattr(hub.socket, "gethostbyname", lambda h: "192.168.1.20")
    core.LOG_DIR = str(devdir)
    assert "Pairing refused" in hub.pair("http://192.168.1.20:8765", "WRONG-CODE")       # wrong code
    assert hub.pair("http://192.168.1.20:8765", code, name="kid-laptop").startswith("Paired")
    assert "Pairing refused" in hub.pair("http://192.168.1.20:8765", code)              # one device per code
    findings = [{"time": "t", "section": "probing", "risk": "HIGH", "title": "Tripwire touched", "detail": "SECRET-DETAIL 10.0.0.9"}]
    assert hub.send_report(findings) == "Sent to the hub."
    core.LOG_DIR = str(hubdir)
    h = hub.household()["devices"][0]
    assert h["name"] == "kid-laptop" and h["counts"]["HIGH"] == 1
    assert "SECRET-DETAIL" not in (hubdir / "hub.json").read_text()                      # details never leave the device
    assert hub.handle_report(sent["last"])[0] == 403                                      # replay refused
    tampered = dict(sent["last"]); tampered["ct"] = tampered["ct"][:-4] + ("AAAA" if not tampered["ct"].endswith("AAAA") else "BBBB")
    assert hub.handle_report(tampered)[0] == 403                                          # tampering refused
    core.LOG_DIR = str(devdir)
    client = core._jload(hub.client_path(), None)
    old = hub.make_report(client, findings, now=_t.time() - 3600)
    core.LOG_DIR = str(hubdir)
    assert hub.handle_report(old)[0] == 403                                               # too old
    assert hub.private_source("192.168.1.5") and not hub.private_source("8.8.8.8")


def test_calm_notifications():
    from deezai import notify
    notify._last.update(t=0.0, held=0)
    high, low = {"risk": "HIGH", "title": "x"}, {"risk": "LOW", "title": "y"}
    assert not notify.should_notify(low, now=1000, hour=12)
    assert notify.should_notify(high, now=1000, hour=12)
    assert not notify.should_notify(high, now=1100, hour=12)                  # within 10 minutes
    assert notify.should_notify(high, now=1000 + 601, hour=12)
    assert not notify.should_notify(high, now=99999, hour=23)                 # quiet hours
    assert notify._last["held"] == 2


def test_service_unit_file(tmp_path, monkeypatch):
    from deezai import service
    monkeypatch.setattr(service.platform, "system", lambda: "Linux")
    monkeypatch.setattr(service.shutil, "which", lambda n: "/bin/systemctl")
    monkeypatch.setattr(service.os.path, "expanduser", lambda p: str(tmp_path))
    calls = []
    monkeypatch.setattr(service, "_run", lambda cmd: (calls.append(cmd) or (True, "")))
    core.LOG_DIR = str(tmp_path / "data")
    ok, _ = service.install()
    unit = (tmp_path / ".config" / "systemd" / "user" / "deezai.service").read_text()
    assert ok and "--ui" in unit and "--notify" in unit and "0.0.0.0" not in unit and "NoNewPrivileges=yes" in unit
    assert service.status() == "installed"
    service.uninstall()
    assert service.status() == "not installed" and any("disable" in c for c in calls)


def test_ai_content_evidence_only(tmp_path):
    import io, struct, zlib
    from deezai import aicontent
    def chunk(t, b): return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)) \
        + chunk(b"tEXt", b"parameters\0a cat\nSteps: 20, Sampler: Euler a, Seed: 1") + chunk(b"IDAT", zlib.compress(b"\0\0\0\0")) + chunk(b"IEND", b"")
    assert aicontent.check_bytes(png, "x.png")["verdict"] == "traces"
    c2pa_jpeg = (b"\xff\xd8" + b"\xff\xeb" + struct.pack(">H", 200) + b"JP\0\x01jumbjumdc2pa" + b"Created by Example Generative AI."
                 + b"http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia".ljust(140, b" ")[:200 - 2 - 4 - 16 - 33] + b"\xff\xda")
    r = aicontent.check_bytes(c2pa_jpeg, "photo.jpg")
    assert r["verdict"] == "labelled"
    assert aicontent.check_text("See https://a.org/?utm_source=chatgpt.com")["verdict"] == "traces"
    assert aicontent.check_text("Certainly! Here is your list.")["verdict"] == "hints"
    plain = aicontent.check_text("Milk, eggs, bread. Call Gran on Sunday.")
    assert plain["verdict"] == "none" and "does not prove" in plain["note"]
    assert "human" not in " ".join(v for r in (plain,) for v in (r["words"], r["note"])).lower()
    (tmp_path / "a.txt").write_text("As an AI language model, I cannot do that.")
    (tmp_path / "b.txt").write_text("Ordinary notes.")
    res = {os.path.basename(r["source"]): r["verdict"] for r in aicontent.check_path(str(tmp_path), quiet=True, record=False)}
    assert res == {"a.txt": "traces", "b.txt": "none"}


def test_private_files_and_public_only_fetch(tmp_path):
    from deezai import online
    core.CIPHER = None
    core.LOG_DIR = str(tmp_path / "data")
    core.private_dir(core.LOG_DIR)
    p = os.path.join(core.LOG_DIR, "secret.json")
    core._jdump(p, {"key": "x"})
    if os.name != "nt":
        assert oct(os.stat(p).st_mode & 0o777) == "0o600"
        assert oct(os.stat(core.LOG_DIR).st_mode & 0o777) == "0o700"
    for bad in ("http://127.0.0.1:8765/api/state", "http://192.168.1.1/", "http://169.254.169.254/latest/meta-data/",
                "http://localhost/", "file:///etc/passwd", "ftp://example.com/", "http://user:pw@example.com/", "http://[::1]/"):
        assert not online.public_url(bad), bad


def test_ai_content_test_bed(tmp_path):
    """Every LookyAI content sample gets its known verdict, and ordinary files are never flagged."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("testbed", os.path.join(os.path.dirname(__file__), "..", "lookyai", "content", "testbed.py"))
    tb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tb)
    tb.build(str(tmp_path))
    assert tb.run(str(tmp_path), show=False) == []


def test_stats_firmware_hardening_crypto(tmp_path):
    import struct, sys as _sys
    from deezai import stats, firmware, hardening, cryptocheck
    r = stats.report()
    assert {"now", "temps", "disks", "top", "history"} <= set(r) and 0 <= r["now"]["cpu"] <= 100 and r["now"]["ram_total_gb"] > 0
    f = firmware.info()
    assert "advice" in f or "error" in f
    # A Windows PE header with ASLR + DEP + CFG but no high-entropy ASLR
    pe = bytearray(512); pe[:2] = b"MZ"; struct.pack_into("<I", pe, 0x3C, 0x80); pe[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<H", pe, 0x80 + 24, 0x20B); struct.pack_into("<H", pe, 0x80 + 24 + 70, 0x40 | 0x100 | 0x4000)
    p = tmp_path / "x.exe"; p.write_bytes(bytes(pe))
    res = hardening.check_file(str(p))
    got = {c["name"]: c["ok"] for c in res["checks"]}
    assert got["ASLR (DYNAMIC_BASE)"] and got["DEP (NX_COMPAT)"] and got["Control Flow Guard"] and got["High-entropy ASLR"] is False
    assert res["grade"] == "fair"
    if open(_sys.executable, "rb").read(4) == b"\x7fELF":
        assert len(hardening.check_file(_sys.executable)["checks"]) == 5
    assert hardening.check_file(str(tmp_path / "missing"))["error"]
    c = cryptocheck.report()
    assert c["timeline"][0]["year"] < c["timeline"][-1]["year"] and all(l["url"].startswith("https://") for l in c["learn"])
    assert any(x["quantum"] == "vulnerable" for x in c["deezai"])


def test_notes_servers_codetype_editors(tmp_path):
    import datetime as _dt, email.utils as _eu
    from deezai import notes, servers, codetype, editors
    core.CIPHER = None
    core.LOG_DIR = str(tmp_path / "data")
    r = notes.save("", "Shopping", "milk")
    assert r["ok"] and notes.listing()["notes"][0]["title"] == "Shopping"
    assert not notes.save("", "big", "x" * (notes.MAX_NOTE + 1))["ok"]
    if os.name != "nt":
        assert (os.stat(os.path.join(core.LOG_DIR, "notes.json")).st_mode & 0o777) == 0o600
    assert notes.delete(r["note"]["id"])["ok"] and notes.listing()["notes"] == []
    # server targets: only http(s)/tcp with a host and port; never script or credentials in the address
    assert servers._parse_target("example.com")["scheme"] == "https"
    assert servers._parse_target("10.0.0.5:22")["scheme"] == "tcp"
    for bad in ("javascript:alert(1)", "https://user:pw@example.com", "http://x:99999", "file:///etc/passwd", "a b"):
        assert servers._parse_target(bad) is None
    now = _dt.datetime.now(_dt.timezone.utc)
    rss = (f"<rss><channel><item><title>Service disruption: errors</title><pubDate>{_eu.format_datetime(now)}</pubDate></item>"
           "<item><title>[RESOLVED] old</title><pubDate>Fri, 14 Jan 2022 14:44:00 PST</pubDate></item></channel></rss>")
    assert [i["title"] for i in servers._items(rss)] == ["Service disruption: errors", "[RESOLVED] old"]
    with pytest.raises(ValueError):
        servers._items('<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><rss/>')
    core.ONLINE = False
    assert servers.cloud()["online"] is False
    assert codetype.identify("/usr/bin/node", ["node", "app.ts"]) == ("TypeScript", "run by Node.js")
    assert codetype.identify("/usr/bin/python3", ["python3", "x.py"])[0] == "Python"
    rep = editors.report()
    assert rep["editors"] and rep["managers"] and all(e["url"].startswith("https://") for e in rep["editors"])


def test_custom_report_and_data_export(tmp_path):
    import zipfile, datetime as _dt
    from deezai import custom_report as cr, reports
    core.CIPHER = None
    core.LOG_DIR = str(tmp_path / "d"); os.makedirs(core.LOG_DIR)
    now = _dt.datetime.now()
    with open(os.path.join(core.LOG_DIR, "deezai_2026-12-03.jsonl"), "w", encoding="utf-8") as f:
        for i in range(12):
            f.write(json.dumps({"time": (now - _dt.timedelta(days=i)).strftime("%Y-%m-%d %H:%M:%S"), "run_id": "r", "host": "pc",
                                "section": "ports" if i % 2 else "agents", "risk": ["HIGH", "MEDIUM", "LOW"][i % 3],
                                "title": f"F{i}", "detail": "=cmd|' /C calc'!A0 aa:bb:cc:dd:ee:ff"}) + "\n")
    for n in ("hub.json", "hub_client.json", "security.json", "vault.bin", "datakey.bin", "notes.json", "holding.json"):
        open(os.path.join(core.LOG_DIR, n), "w").write("{}")
    names = zipfile.ZipFile(reports.export_data(str(tmp_path / "all.zip"), groups=[g["id"] for g in reports.DATA_GROUPS])).namelist()
    assert not any(s in n for n in names for s in ("hub", "security", "vault", "datakey"))      # secrets never leave
    assert "deezai_data/notes.json" in names
    assert "deezai_data/notes.json" not in zipfile.ZipFile(reports.export_data(str(tmp_path / "def.zip"))).namelist()
    assert cr.count({"levels": ["Needs a look"], "days": 0}) == 4
    assert cr.count({"sections": ["ports"], "days": 0}) == 6
    assert cr.count({"days": 3}) <= 4
    b, ct, name = cr.build({"format": "csv", "days": 0, "columns": ["title", "detail"]})
    body = b.decode("utf-8-sig")
    assert "'=cmd" in body and "aa:bb:cc:dd" not in body                                         # no formula injection; MACs shortened
    for fmt in ("xlsx", "html", "pdf", "docx"):
        try:
            data, ct, name = cr.build({"format": fmt, "days": 0, "theme": "navy"})
        except ImportError:
            continue                                                                              # optional library not installed
        assert data[:2] in (b"PK", b"%P", b"<!") and name.endswith("." + fmt)
    assert cr.clean({"format": "exe", "theme": "x", "columns": ["password"]})["format"] == "xlsx"


def test_unifi_address_and_key_rules(tmp_path):
    from deezai import unifi
    core.CIPHER = None
    core.LOG_DIR = str(tmp_path / "u")
    for good in ("192.168.1.1", "10.0.0.1:8443", "unifi.lan", "router.home.arpa"):
        assert unifi._private_host(good)
    for bad in ("127.0.0.1", "8.8.8.8", "example.com", "192.168.1.1/x", "a@192.168.1.1", "", "192.168.1.1:abc"):
        assert unifi._private_host(bad) is None
    assert unifi.status()["configured"] is False
    assert not unifi.save("8.8.8.8", "k" * 32, "AA")["ok"]
    assert not unifi.save("192.168.1.1", "short", "AA")["ok"]
    assert unifi._short("aa:bb:cc:dd:ee:ff") == "aa:bb:••:••:••:ff"


def test_router_permission(tmp_path):
    from deezai import router, unifi
    core.CIPHER = None
    core.LOG_DIR = str(tmp_path / "r")
    assert router.check()["permission"] is None                      # nothing contacted without permission
    for bad in ("8.8.8.8", "127.0.0.1", "169.254.1.1", "router", ""):
        assert not router.grant(bad)["ok"]
    assert not unifi.fingerprint("192.168.1.1")["ok"]                 # UniFi needs the router permission first
    assert router.grant("192.168.1.1")["ok"] and router.allowed("192.168.1.1") and not router.allowed("192.168.1.2")
    router.revoke()
    assert router.permission() is None and not router.allowed("192.168.1.1")


def test_hardware_lab_reference_and_calculator():
    from deezai import hwlab
    r = hwlab.report()
    urls = [x["url"] for k in ("xr", "xr_other", "rf_iot", "ics_links", "ecosystems") for x in r[k]] + [u for b in r["boards"] for u in (b["url"], b["os"])]
    assert urls and all(u.startswith("https://") for u in urls)
    assert all(s["vram_gb"] > 0 and s["bw_gbs"] > 0 for s in r["silicon"])
    # worked examples land in the ranges the page promises (4-bit, 4k context)
    ex = {e["params_b"]: e["q4_gb"] for e in r["examples"]}
    assert 4 <= ex[8] <= 6 and 8 <= ex[14] <= 10 and 18 <= ex[32] <= 22 and ex[70] >= 40
    fits = hwlab.estimate(8, "q4", 4096, vram_gb=24, bw_gbs=1008)
    assert fits["fit"] == "fits" and fits["tokens_per_s"] > 50
    spills = hwlab.estimate(70, "q4", 4096, vram_gb=24, bw_gbs=1008)
    assert spills["fit"] == "spills" and spills["spill_gb"] > 15 and spills["tokens_per_s"] < fits["tokens_per_s"] / 10
    assert hwlab.estimate(70, "q4", 4096, vram_gb=32, bw_gbs=1792, gpus=2)["fit"] == "fits"
    assert hwlab.estimate(8, "fp16")["need_gb"] > hwlab.estimate(8, "q4")["need_gb"] * 2
    import pytest
    with pytest.raises(ValueError):
        hwlab.estimate(8, "q3")
    with pytest.raises(ValueError):
        hwlab.estimate(0, "q4")


def test_proxmox_lab_guide():
    from deezai import hwlab
    p = hwlab.report()["proxmox"]
    urls = [u for s in p["steps"] for _, u in s.get("links", [])] + [u for _, u in p["cluster_links"] + p["links"]] + [i["url"] for i in p["ideas"]]
    assert urls and all(u.startswith("https://") for u in urls)
    assert len(p["plans"]) == 3 and any("qdevice" in (c.get("cmd") or "") for c in p["cluster"])
    assert any(s["name"] == "Ceph" and s["nodes"] == "3+" for s in p["storage"])


def test_org_models_build_valid_bash_and_csv(tmp_path):
    import shutil, subprocess
    from deezai import orgmodels
    cat = orgmodels.catalogue()
    assert len(cat["models"]) >= 5 and all(m["people"] >= 40 for m in cat["models"])
    for m in cat["models"]:
        for naming in orgmodels.NAMING:
            r = orgmodels.build(m["id"], naming)
            names = [u["username"] for u in r["users"]]
            assert len(names) == len(set(names)) and all(len(n) <= 32 and n == n.lower() for n in names)
            assert len(r["groups"]) >= 25 and all(len(g["name"]) <= 32 for g in r["groups"])
            for line in r["users_csv"].splitlines():
                assert line.count(",") == 6 and '"' not in line          # read by Bash with IFS=,
            assert "usera" not in names
    r = orgmodels.build("company")
    assert orgmodels.build("company")["users"] == r["users"]               # same people every time
    import os
    if shutil.which("bash") and os.name != "nt":        # Windows "bash" is WSL and cannot open C:\ paths
        for name in ("build_sh", "teardown_sh"):
            f = tmp_path / (name + ".sh"); f.write_text(r[name])
            assert subprocess.run(["bash", "-n", str(f)]).returncode == 0
    import pytest
    with pytest.raises(ValueError):
        orgmodels.build("nope")


def test_org_admin_joiners_agdlp_and_manage_script(tmp_path):
    import os, shutil, subprocess
    from deezai import orgmodels
    r = orgmodels.build("company", "first.last", 25)
    base = orgmodels.build("company")
    assert r["joiners"] == 25 and len(r["users"]) == len(base["users"]) + 25
    assert [u["username"] for u in r["users"][:len(base["users"])]] == [u["username"] for u in base["users"]]   # originals never change
    assert r["new_users_csv"].count("\n") == 26 and not base["new_users_csv"]
    fin = next(u for u in base["users"] if u["dept_code"] == "fin" and not u["manager"])
    assert "r_fin_modify" in fin["groups"] and "app_payroll" in fin["groups"]          # nested groups expanded
    mgr = next(u for u in base["users"] if u["manager"])
    assert all(f"r_{c}_read" in mgr["groups"] for c in ("fin", "hr", "it"))
    for line in base["groups_csv"].splitlines():
        assert line.count(",") == 3
    cmds = {t["cmd"] for t in base["tasks"]}
    assert {"add-user", "move", "leave", "restrict-hours", "deny-remote", "password-policy", "delegate", "backup", "test-restore", "restore", "schedule"} <= cmds
    for c in cmds:
        assert f"  {c})" in base["manage_sh"] or f"|{c})" in base["manage_sh"] or f"  {c}|" in base["manage_sh"], c
    with pytest.raises(ValueError):
        orgmodels.build("company", extra=orgmodels.MAX_EXTRA + 1)
    if shutil.which("bash") and os.name != "nt":
        f = tmp_path / "manage_org.sh"; f.write_text(base["manage_sh"])
        assert subprocess.run(["bash", "-n", str(f)]).returncode == 0
        out = subprocess.run(["bash", str(f), "help"], capture_output=True, text=True)
        assert out.returncode == 0 and "test-restore" in out.stdout and "schedule" in out.stdout


def test_bash_lab_scripts_only_run_our_commands(tmp_path):
    import os, shutil, subprocess
    from deezai import orgmodels, sandbox
    m = orgmodels.build("company", "first.last", 5)
    good, bad = sandbox.bashlab_changes(["sudo ./manage_org.sh $DRY add-dept 'legal' 'Legal'", "sudo ./manage_org.sh $DRY add-user 'Ada' 'O'\\''Neil' 'it' 'Service desk' 'Analyst'",
                                         "echo hi", "sudo ./manage_org.sh $DRY promote 'x'; echo injected'", "sudo ./manage_org.sh $DRY who x && id"])
    assert len(good) == 2 and len(bad) == 3
    for sc in sandbox.SCENARIOS:
        script = sandbox.bashlab_script(m, sc, ["echo hi; id", "sudo ./manage_org.sh $DRY report"])
        assert "echo hi; id" not in script                    # rejected lines are only shown, base64-encoded
        if shutil.which("bash") and os.name != "nt":
            f = tmp_path / f"{sc}.sh"; f.write_text(script)
            assert subprocess.run(["bash", "-n", str(f)]).returncode == 0
    with pytest.raises(ValueError):
        sandbox.bashlab_script(m, "everything")


def test_firewall_lab_guide():
    from deezai import hwlab
    f = hwlab.report()["firewall"]
    assert all(u.startswith("https://") for _, u in f["links"]) and all(len(r) == 3 for r in f["compare"])
    assert any("VLAN" in s["title"] for s in f["steps"]) and any("isolated" in t["zone"] for t in f["topology"])


def test_soc_guide_and_dashboards():
    from deezai import socguide
    r = socguide.report()
    assert {t["id"] for t in r["teams"]} >= {"pentest", "red", "blue", "purple", "soc"}
    urls = [u for g in r["tools"] for _, _, u in g["items"]] + [u for _, _, u in r["frameworks"]] + [u for _, u in r["learn"]]
    assert all(u.startswith("https://") for u in urls)
    assert len(r["dashboards"]) == 3 and any(d["id"] == "ai" for d in r["dashboards"])
    rows = {(x["model"], x["quant"]): x for x in r["perf"]["rows"]}
    card = r["perf"]["cards"][0]
    assert rows[("8B", "4-bit")][card]["tps"] > rows[("8B", "FP16")][card]["tps"]        # quantised is faster
    assert rows[("32B", "FP16")][card]["fit"] == "spills"                                # does not fit in 24 GB


def test_pentest_hardware_field_guide():
    import json
    from deezai import ctf, hak5kit, hwlab
    fams = {f["id"] for f in hak5kit.FAMILIES}
    ids = [x["id"] for x in hak5kit.ITEMS]
    assert len(ids) == len(set(ids)) and {"pager", "mk7", "ducky", "bunny", "omgcable", "turtlehub", "squirrel", "keycroc", "screencrab", "mcd"} <= set(ids)
    for x in hak5kit.ITEMS:
        assert x["family"] in fams and x["name"] and x["looks"] and x["what"] and x["maker"]
        if x["kind"] == "Device":
            assert x["lab"] == "both" and x["how"] and x["attack"].startswith("T1") and x["spot"]
    hw, sec = hwlab.report()["hak5"], ctf.guide()["hak5"]
    blob = json.dumps([hw, sec]).lower()
    assert "shop.hak5.org" not in blob and "price" not in blob and "$" not in blob     # a field guide, not an advert
    assert hw["desk"] and len(sec["defences"]) == 10 and sec["payloads"] and "Computer Misuse Act" in sec["rules"]
    with pytest.raises(ValueError):
        hak5kit.items("everything")


def test_crypto_key_sizes_and_public_key_check():
    from cryptography.hazmat.primitives import serialization as S
    from cryptography.hazmat.primitives.asymmetric import ec, rsa
    from deezai import cryptocheck
    r = cryptocheck.report.__wrapped__() if hasattr(cryptocheck.report, "__wrapped__") else None
    names = {k["name"]: k for k in cryptocheck.KEYSIZES}
    assert names["RSA-4096"]["bits"] == 140 and names["P-384 (secp384r1)"]["bits"] == 192 and "CNSA" in names["SHA-384"]["cnsa"]
    assert all(k["quantum"] == "broken" for k in cryptocheck.KEYSIZES if k["family"] in ("RSA", "Elliptic curve"))
    k = rsa.generate_private_key(65537, 4096)
    out = cryptocheck.keycheck(k.public_key().public_bytes(S.Encoding.OpenSSH, S.PublicFormat.OpenSSH).decode() + " me@pc")
    assert out["ok"] and out["type"] == "RSA-4096" and out["cnsa1"] and out["verdict"] == "good"
    p = ec.generate_private_key(ec.SECP384R1()).public_key().public_bytes(S.Encoding.PEM, S.PublicFormat.SubjectPublicKeyInfo).decode()
    assert cryptocheck.keycheck(p)["type"] == "P-384"
    priv = k.private_bytes(S.Encoding.PEM, S.PrivateFormat.PKCS8, S.NoEncryption()).decode()
    bad = cryptocheck.keycheck(priv)
    assert not bad["ok"] and "PRIVATE" in bad["error"] and "type" not in bad
    assert not cryptocheck.keycheck("not a key")["ok"]


def test_nodered_section_and_example_flow():
    import json
    from deezai import hwlab
    nr = hwlab.report()["nodered"]
    flow = json.loads(nr["flow"])
    types = {n["type"] for n in flow}
    assert {"ui-base", "ui-page", "ui-group", "ui-gauge", "ui-chart", "ui-switch", "ui-button", "inject", "function"} <= types
    ids = {n["id"] for n in flow}
    for n in flow:                                     # every wire and group reference points at a node in the flow
        for out in n.get("wires", []):
            assert set(out) <= ids
        for k in ("group", "page", "ui", "z"):
            if n.get(k):
                assert n[k] in ids, (n["type"], k)
    assert next(n for n in flow if n["type"] == "ui-base")["path"] == "/dashboard"
    assert any("Port forwarding" in r["how"] and r["good"] == "Never" for r in nr["remote"])
    assert all(x["url"].startswith("https://") for x in nr["links"])


def test_selfcheck_finds_planted_code_and_tampering():
    from deezai import selfcheck
    real = selfcheck._files()
    clean = selfcheck.audit(real)
    assert clean["forbidden"] == [] and clean["python_files"] > 40      # DeezAI itself is clean
    assert "online.py" in clean["network"] and "Online lookups" in clean["network"]["online.py"]["gate"]
    planted = real + [("evil.py", b"import os, pickle\nexec(input())\nos.system('x')\nimport subprocess\nsubprocess.run('ls', shell=True)\n__import__(name)\n")]
    bad = {f["what"] for f in selfcheck.audit(planted)["forbidden"]}
    assert {"exec", "os.system", "subprocess.run(shell=True)", "__import__"} <= bad
    # integrity: the manifest matches, then one changed byte is caught by name
    import json, importlib.resources
    man = json.dumps(selfcheck.manifest(real)).encode()
    orig = selfcheck._bundled
    selfcheck._bundled = lambda n: man if n == "MANIFEST.json" else None
    try:
        assert selfcheck.integrity(real)["status"] == "matches-unsigned"
        tampered = [(r, b + b" ") if r == "online.py" else (r, b) for r, b in real]
        i = selfcheck.integrity(tampered)
        assert i["status"] == "changed" and i["changed"] == ["online.py"]
        assert selfcheck.integrity(real + [("extra.py", b"")])["extra"] == ["extra.py"]
    finally:
        selfcheck._bundled = orig
