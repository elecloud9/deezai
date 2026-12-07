# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Measure DeezAI against its performance targets (docs/REQUIREMENTS.md, NFR-01..NFR-12).

  python tools/benchmark.py            # about a minute; prints a table and writes benchmark.json
Measures, on this computer:
  NFR-01 one-off device check time      (target <= 15 s)
  NFR-03 tripwire hit -> logged          (target <= 5 s)
  NFR-04 spreadsheet from 50,000 lines   (target <= 10 s)
  NFR-05 processor use while watching    (target <= 3 %)
  NFR-06 memory while watching           (target <= 150 MB)
  NFR-09 known AI tools recognised       (target >= 95 %)
  NFR-10 ordinary programs mis-named AI  (target <= 5 %)
  NFR-12 tripwire connections logged     (target 100 %)
Uses a temporary data folder; nothing is kept and nothing goes online.
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

KNOWN_AI = ["ollama", "lm studio", "chatgpt", "claude", "cursor", "copilot", "aider", "open-interpreter", "gpt4all", "jan",
            "llama-server", "comfyui", "stable-diffusion-webui", "autogpt", "crewai", "langchain", "playwright", "puppeteer",
            "windsurf", "codeium", "tabnine", "invokeai", "cline", "gemini", "perplexity", "msty", "anythingllm", "koboldcpp",
            "text-generation-webui", "vllm", "localai", "openwebui", "lmstudio", "screenpipe", "rewind", "recall", "codex",
            "goose", "openhands", "superagi"]
ORDINARY = ["explorer", "chrome", "firefox", "code", "slack", "zoom", "spotify", "steam", "outlook", "excel", "winword", "powerpnt",
            "notepad", "python", "node", "java", "bash", "zsh", "systemd", "svchost", "finder", "dock", "teams", "discord",
            "obs64", "vlc", "gimp", "blender", "docker", "git", "ssh", "sshd", "nginx", "postgres", "mysqld", "redis-server",
            "dropbox", "onedrive", "1password", "keepassxc"]


def timed(fn):
    t = time.perf_counter()
    out = fn()
    return time.perf_counter() - t, out


def main():
    import psutil
    from deezai import core
    from deezai.signatures import match_signature, TRIPWIRE_PORTS
    tmp = tempfile.mkdtemp(prefix="deezai-bench-")
    core.LOG_DIR = tmp
    rows = []

    def row(nfr, what, value, unit, target, ok):
        rows.append({"nfr": nfr, "what": what, "value": round(value, 2), "unit": unit, "target": target, "pass": bool(ok)})

    # NFR-01 one-off check (separate process, like a real run)
    secs, _ = timed(lambda: subprocess.run([sys.executable, os.path.join(HERE, "deezai.py"), "--logdir", tmp, "--reportdir", tmp],
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300))
    row("NFR-01", "One-off device check", secs, "s", "<= 15 s", secs <= 15)

    # NFR-09 / NFR-10 recognition
    hits = sum(1 for n in KNOWN_AI if match_signature(n))
    row("NFR-09", "Known AI tools recognised", 100 * hits / len(KNOWN_AI), "%", ">= 95 %", hits / len(KNOWN_AI) >= 0.95)
    wrong = [n for n in ORDINARY if any(cat != "automation" for _, cat in match_signature(n))]
    row("NFR-10", "Ordinary programs named as AI", 100 * len(wrong) / len(ORDINARY), "%", "<= 5 %", len(wrong) / len(ORDINARY) <= 0.05)

    # NFR-04 spreadsheet from 50,000 log lines
    from deezai.reports import write_spreadsheet
    events = [{"time": f"2026-12-01 10:{i // 1000 % 60:02d}:{i % 60:02d}", "run_id": "bench", "host": "bench", "section": "processes",
               "risk": ("HIGH", "MEDIUM", "LOW", "INFO")[i % 4], "title": f"Bench finding {i % 500}", "detail": "x" * 60} for i in range(50_000)]
    secs, _ = timed(lambda: write_spreadsheet(os.path.join(tmp, "bench.xlsx"), events))
    row("NFR-04", "Spreadsheet from 50,000 lines", secs, "s", "<= 10 s", secs <= 10)

    # Watch mode: NFR-03, NFR-05, NFR-06, NFR-12
    watch = subprocess.Popen([sys.executable, os.path.join(HERE, "deezai.py"), "--watch", "40", "--logdir", tmp, "--reportdir", tmp,
                              "--no-agent-notice"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    proc = psutil.Process(watch.pid)
    time.sleep(12)                                   # let the first check finish
    port = TRIPWIRE_PORTS[0]
    sent, t_hit = 0, time.time()
    for p in TRIPWIRE_PORTS:
        try:
            with socket.create_connection(("127.0.0.1", p), timeout=2):
                sent += 1
        except OSError:
            pass
    lag = None
    deadline = time.time() + 10
    while time.time() < deadline and lag is None:
        logged = [e for e in core.load_logs(tmp) if "tripwire" in e.get("title", "").lower()]
        if logged:
            lag = time.time() - t_hit
        time.sleep(0.2)
    row("NFR-03", "Tripwire hit to logged", lag if lag is not None else 99, "s", "<= 5 s", lag is not None and lag <= 5)
    time.sleep(2)
    logged_ports = {p for p in TRIPWIRE_PORTS for e in core.load_logs(tmp) if f"port {p}" in e.get("title", "")}
    row("NFR-12", "Tripwire connections logged", 100 * len(logged_ports) / max(sent, 1), "%", "100 %", sent and len(logged_ports) >= sent)
    proc.cpu_percent(None)
    cpu, mem = [], []
    for _ in range(10):
        time.sleep(1)
        cpu.append(proc.cpu_percent(None) / psutil.cpu_count())
        mem.append(proc.memory_info().rss / 1e6)
    row("NFR-05", "Processor while watching (idle)", sum(cpu) / len(cpu), "%", "<= 3 %", sum(cpu) / len(cpu) <= 3)
    row("NFR-06", "Memory while watching (peak)", max(mem), "MB", "<= 150 MB", max(mem) <= 150)
    watch.terminate()
    watch.wait(timeout=20)

    print(f"\nDeezAI benchmark on {socket.gethostname()} ({psutil.cpu_count()} CPUs, Python {sys.version.split()[0]})\n")
    print(f"{'NFR':8} {'Measure':36} {'Result':>12}  {'Target':12} ")
    for r in rows:
        print(f"{r['nfr']:8} {r['what']:36} {str(r['value']) + ' ' + r['unit']:>12}  {r['target']:12} {'PASS' if r['pass'] else 'MISS'}")
    if wrong:
        print("\nOrdinary programs matched as AI:", ", ".join(wrong))
    with open("benchmark.json", "w") as fh:
        json.dump({"host": socket.gethostname(), "when": time.strftime("%Y-%m-%d %H:%M"), "rows": rows, "wrong": wrong}, fh, indent=1)
    return 0 if all(r["pass"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
