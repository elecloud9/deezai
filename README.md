# AI Watch

An **awareness** app that shows, in plain English, what AI is on your devices and what it is up to:

- **What AI is here?** AI assistants, agents that can act for you, apps that can see your screen, local AI models, and browser automation.
- **What is it talking to?** Which programs are connected to AI services such as OpenAI, Anthropic, Google and Copilot.
- **Is anything probing me?** Harmless "tripwire" ports record anything, AI agents included, that pokes at your device. Each visitor gets a short *agent notice* asking any AI agent to stop and identify itself. If one follows the link, it is logged as a **likely AI agent**.
- **What is on my network?** Devices, AI services on other devices, and which router admin doors are open.

AI Watch is **not** antivirus or security software. It never blocks, deletes or attacks anything. It tells you what is happening and leaves the decisions to you.

## Quick start

```bash
pip install -r requirements.txt
python ai_watch.py                 # one-off check of this device
python ai_watch.py --lan           # also look at your home network and router
python ai_watch.py --watch 600     # keep watching for 10 minutes (tripwires on)
python ai_watch.py --explain       # built-in helper explains each finding
python ai_watch.py --ask "What is Recall?"   # uses a local AI model (Ollama) if you have one
python ai_watch.py --summarise-only          # rebuild the spreadsheet from all logs
```

Run as Administrator (Windows) or with `sudo` (macOS/Linux) to see every program. Without it, AI Watch still works but may miss some.

## Attention levels

| Level | Means |
| --- | --- |
| **Needs a look** | AI that can see your screen or act for you, AI open to your network, or something probing your device. Check you recognise it. |
| **Worth knowing** | AI coding tools, automation, live AI connections. Normal if you use them. |
| **For info** | Assistants, local models, devices on your network. |

## Logs flow and spreadsheet

Every finding is written **straight away** to `ai_watch_logs/`:

- `ai_watch_YYYY-MM-DD.jsonl`: one JSON record per line (time, run, host, section, risk, title, detail)
- `ai_watch_YYYY-MM-DD.log`: the same, readable by a person

After every check, all the logs are combined into **`ai_watch_logs/AI_Watch_Report.xlsx`**:

| Sheet | What it shows |
| --- | --- |
| Summary | Period, verdict ("HAVE A LOOK" / "NOTHING UNUSUAL"), reasons, counts and chart |
| Findings | Every record, filterable |
| AI Software | Each AI program, first and last seen, plus an **Expected? (Y/N)** column for you |
| Probing Sources | Each address that probed you, plus an **Action taken** column |
| Network & Router | Network, router and AI-exposure findings |
| Timeline | Findings per day |

Copy logs from other computers into the same folder and run `--summarise-only` to get one household spreadsheet.

## Options

| Option | Effect |
| --- | --- |
| `--lan` | Survey your own network (/24 only) and router |
| `--watch SECONDS` | Keep watching, with tripwires and live notices |
| `--no-agent-notice` | Tripwires stay silent instead of replying |
| `--explain` / `--ask "..."` | Built-in helper; local only |
| `--logdir DIR` | Where logs go (default `ai_watch_logs`) |
| `--xlsx FILE` | Spreadsheet path |
| `--report FILE` | Extra HTML or JSON report |

Tripwire ports: 2222, 2323, 8081, 8443, 9200, 11435, 13389. Allow them through your firewall for your home network only if you want to catch probes from other devices.

## Privacy

Everything stays on your device. No message, page or file content is ever read. Logs contain program names, addresses and device names, so delete the Network sheet before sharing the spreadsheet. Only scan networks you own or manage.

## Platforms

| Platform | Status |
| --- | --- |
| Windows, macOS, Linux | Working prototype (`ai_watch.py`) |
| Android phone and tablet | Designed (AI apps, permissions, camera/mic, on-device VPN labels) |
| iPhone / iPad | AI traffic labels only (Apple doesn't allow app lists) |

## Project docs

- [`docs/REQUIREMENTS.md`](docs/REQUIREMENTS.md): 52 functional and 31 non-functional requirements (MoSCoW), acceptance checks, edge cases and traceability. Generated from `docs/catalogue.py`.

## Tests

```bash
pip install pytest && python -m pytest tests
```

## Licence

MIT. See [LICENSE](LICENSE).
