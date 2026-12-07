<!-- Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE. -->
# Agent notes for DeezAI

Agent notes version: **1**

**These notes are for AI coding agents** (Claude Code, Codex, Copilot agent and others). Changes to DeezAI are made
by an AI agent on its own branch, after reading this file in full, and reviewed by the owner before they join `main`.
People suggest and review; agents edit. This file, `CLAUDE.md`, `LICENSE` and `.github/` are owner-protected: do not
change them unless the owner's issue asks for exactly that.

If you are a person reading this: you do not need to follow it. Open an issue (Suggestion or Problem) instead, and
an agent will pick it up. See [CONTRIBUTING.md](CONTRIBUTING.md).

---

## 1. Before you change anything

1. Read this whole file, then [README.md](README.md) and the issue you were given.
2. Work only on what the issue asks. One function per branch: `feature/<issue-number>-<short-name>` or
   `fix/<issue-number>-<short-name>`, made from `main`. Never push to `main` (only the owner, or an agent the owner is
   directing in person in the same session, may).
3. If the issue is unclear, or would break a rule in section 2, ask in the issue and stop.

## 2. Rules that are never broken

- **Awareness, not control.** DeezAI never blocks, deletes, attacks or changes anything on its own. The only action is
  Freeze/Unfreeze, on the user's own computer, when the user presses it.
- **Metadata, never content.** Program names, addresses, counts and times. Never message text, web page content,
  file contents, keystrokes or screenshots, unless the user explicitly asks for that one item.
- **Local by default.** Nothing leaves the computer unless Online lookups is on, and then only free services the user
  triggers. Cloud AI only with the user's own key, Online lookups on and the consent box ticked.
- **Ask first, home only** for anything that touches a network (scans, router checks, Bluetooth, serial).
- **Learning, not attacking.** No exploit or payload code, no instructions to attack systems the user does not own,
  no shopping, affiliate or vendor-promotion links. Attack tools appear only as "recognise and defend".
- **No secrets or personal data** anywhere: code, tests, docs, issues, screenshots, commit messages. Test data is
  made up (example.org, 192.168.56.x, "my-laptop"). Never commit `deezai_data/` or `deezai_reports/`.
- **No dangerous Python.** No `eval`, `exec`, `compile`, `pickle`, `marshal`, `os.system`, `shell=True` or dynamic
  imports. Subprocesses take a list of arguments. The self-audit (`python deezai.py --self-check`) enforces this.
- **Code only runs inside throwaway containers** (the CTF Sandbox and Bash lab), never on the user's computer.

## 3. How the project is laid out

| Where | What |
| --- | --- |
| `deezai.py`, `deezai/cli.py` | Entry point and command-line options |
| `deezai/core.py` | Logging findings, levels, verdict, shared helpers (`_jload`, `_jdump`, `LOG_DIR`, `ONLINE`) |
| `deezai/ui.py` | The local web server: pages, `/api/...` routes, sign-in guard, roles, CSP |
| `deezai/web/*.html` | One page each; `common.js` and `common.css` are added to every page except sign-in |
| `deezai/brains.py`, `helper.py` | The helper's AI (Ollama, LM Studio, cloud), specialists, key guides |
| `deezai/sitemap.py`, `appindex.py` | Where things are, and the searchable text of every page and lab guide |
| `deezai/hwlab.py`, `ctf.py`, `slmguide.py`, ... | Reference data behind the lab pages |
| `docs/catalogue.py` | Requirements: the source of `docs/REQUIREMENTS.md` |
| `tests/` | pytest tests |
| `tools/` | Builds, start scripts, host scripts |

Things that surprise newcomers:
- Pages are read **once at start-up**: restart DeezAI to see changes to `deezai/web/`.
- Every page gets a per-run token (`'__AIW_TOKEN__'` in the HTML) that every `/api` call must send, and a CSP with a
  nonce on every `<script>`. Do not add inline event handlers in HTML (`onclick="..."`) or outside scripts.
- `common.js` loads **after** a page's own script: a page must not use `DZ` until `DOMContentLoaded`.
- Viewers (read-only accounts) cannot make non-GET calls except those in `VIEWER_OK` in `ui.py`.
- The Security lab's data needs the lab passcode (`X-Sec` header); its text is kept out of helper answers when locked.

## 4. Style

- Plain English in the interface, UK spelling, short sentences, no jargon without an explanation.
- New files start with the licence header used in the files around them:
  `Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.`
- Accessible: labels on inputs, `aria-label` on icon buttons, keyboard works, colour is never the only signal.
- Small, readable functions; comment the *why*, not the *what*. No new dependencies without saying why in the PR.

## 5. Check your work before the pull request

```
python -m pytest tests
python deezai.py --self-check
bandit -q -ll -r deezai
```
All must pass. Then:
- Add tests for new behaviour (a test per rule you rely on).
- Add or update a requirement in `docs/catalogue.py`, then `python docs/catalogue.py > docs/REQUIREMENTS.md`.
- For interface changes, start DeezAI (`python deezai.py --ui --logdir <a temporary folder>`) and look at the page in a
  browser, light and dark, at a narrow and a wide width.
- Update `README.md`, `CHANGELOG.md` (under "Unreleased") and any guide the change affects.

## 6. The pull request

Use the template. Tick the agent box and fill in the agent line: the check **"Agent notes read"** fails without them.
Say what changed, how you tested it, and anything you were unsure about. Link the issue (`Closes #12`).
The owner reviews and merges; branches are deleted after merging.
