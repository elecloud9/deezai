import importlib.util, json, os, sys, tempfile
HERE = os.path.dirname(__file__)
spec = importlib.util.spec_from_file_location("ai_watch", os.path.join(HERE, "..", "ai_watch.py"))
aw = importlib.util.module_from_spec(spec); spec.loader.exec_module(aw)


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
    aw.LOG_DIR = str(tmp_path)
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
    spec = importlib.util.spec_from_file_location("vault", os.path.join(HERE, "..", "vault.py"))
    vm = importlib.util.module_from_spec(spec); spec.loader.exec_module(vm)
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
    spec = importlib.util.spec_from_file_location("ss", os.path.join(HERE, "..", "secure_store.py"))
    ss = importlib.util.module_from_spec(spec); spec.loader.exec_module(ss)
    ss.N = 2 ** 14          # faster in tests
    c = ss.DataCipher(str(tmp_path)); c.create("a long passphrase")
    aw.LOG_DIR, aw.CIPHER = str(tmp_path), c
    aw.add("lan", "INFO", "Device 192.168.1.7", "MAC=a4:83:e7:12:34:56")
    aw.hold("remote", "Scanner at 10.0.0.9", "test", "evidence", address="10.0.0.9")
    raw = b"".join(open(os.path.join(tmp_path, n), "rb").read() for n in os.listdir(tmp_path))
    assert b"192.168.1.7" not in raw and b"10.0.0.9" not in raw and b"a4:83" not in raw
    assert not any(n.endswith(".log") for n in os.listdir(tmp_path))
    ev = aw.load_logs(str(tmp_path))
    assert any("192.168.1.7" in e["title"] for e in ev) and aw.load_holding()
    assert "••:••:••" in aw._mask_macs("a4:83:e7:12:34:56")
    aw.CIPHER = None
