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
    assert wb.sheetnames == ["Summary", "Findings", "AI Software", "Probing Sources", "Network & Router", "Timeline"]
    assert wb["Summary"]["B7"].value == "HAVE A LOOK"
