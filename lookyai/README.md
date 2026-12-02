# LookyAI: the DeezAI lab

LookyAI is DeezAI's test lab: are we on the right track?

The demo runs a **pretend AI agent** against a machine running DeezAI, then checks that DeezAI noticed it.
The agent is harmless (standard library only, no exploits, no passwords) and only probes the address you give it.
Use it only on machines you own.

What the pretend agent does:

1. Knocks on ports, including DeezAI's tripwire ports.
2. Sends requests that look like an AI client: an agent User-Agent, OpenAI/Anthropic-style SDK headers and an MCP header.
3. Then one of two things:
   - **Polite** (default): reads DeezAI's notice to AI agents, identifies itself as `DemoAgent`, and leaves one message on the board.
   - **Sneaky** (`--sneaky`): ignores the notice and fires fast requests at `/.env`, `/admin` and `/api/v1/models`.

`lookyai/verify.py` then prints PASS or FAIL for each thing DeezAI should have seen. It ends with "ON TRACK" when everything is right.

## 1. One machine (quickest, about 40 seconds)

```sh
sh lookyai/run_demo.sh            # polite agent
sh lookyai/run_demo.sh --sneaky   # agent that ignores the notice
```

## 2. Two containers on a private network (Docker Desktop)

```sh
docker compose -f lookyai/docker-compose.yml up --build --abort-on-container-exit
docker compose -f lookyai/docker-compose.yml --profile check run --rm check
docker compose -f lookyai/docker-compose.yml down -v      # tidy up
```

While the demo runs, the dashboard is at `http://localhost:8765/?k=<key>`; the key is printed in the watcher's log.
For the sneaky version, set `SNEAKY=1` before both commands.

## 3. Two real virtual machines (VirtualBox or Hyper-V, with Vagrant)

On Windows, follow the step-by-step page with copy buttons: [docs/install-lookyai-windows.html](../docs/install-lookyai-windows.html).

```sh
cd demo
vagrant up                                                            # watcher 192.168.56.10, agent 192.168.56.20
vagrant ssh agent -c "python3 ~/deezai/lookyai/fake_agent.py --target 192.168.56.10"
vagrant ssh watcher -c "cd ~/deezai && python3 lookyai/verify.py --logdir ~/deezai_data"
vagrant destroy -f
```

### Any VM you already have (no Vagrant)

1. Copy `dist/deezai.pyz` (or the repository) into the VM.
2. Run `python3 deezai.py --ui --ui-host 0.0.0.0` there.
3. From your own PC, run `python lookyai/fake_agent.py --target <VM address>`.
4. Open the VM's dashboard, or run `verify.py` inside the VM.

## What you should see

![Agent board and holding area after a polite run](demo_holding.png)

| Expectation | Where it shows |
|---|---|
| Tripwire knocks logged, with the agent's address | Who touched my device; Today's findings |
| AI-client fingerprint (User-Agent, SDK, MCP headers) | Holding-area evidence |
| Agent followed the notice and named itself | Agent message board |
| Agent held for review, with Release and "Who owns this address?" | Holding area |
| Sneaky: probe flood from one address | Today's findings ("Probe flood") |

---
Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see [LICENSE](../LICENSE).
