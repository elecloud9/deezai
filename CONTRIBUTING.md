<!-- Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE. -->
# Contributing to DeezAI

DeezAI is **proprietary** (see [LICENSE](LICENSE)). Contributions are welcome **by invitation**: collaborators work in
branches of this repository. Public forks or copies are not permitted unless the copyright holder gives written permission.
The same rules are shown in the app (Credits page → *Read the contributing rules*).

## The golden rule: never overwrite `v1`

- The tag **`v1`** marks the first release baseline. It is never moved, deleted or force-pushed.
- Nobody pushes directly to `main`. Every change arrives through a pull request from a feature branch.
- No force-pushes or history rewrites on `main` or on any tag.

Owners: protect this in GitHub under *Settings → Branches* (require pull requests and passing CI on `main`, block force
pushes and deletion) and *Settings → Tags / Rulesets* (protect `v*` tags).

## Branching

```bash
git clone https://github.com/elecloud9/ai-watch && cd ai-watch
git switch main && git pull
git switch -c feature/short-description        # new work
# or, to fix the v1 baseline itself:
git switch -c fix/v1-short-description v1
```

| Branch | Use |
| --- | --- |
| `feature/…` | New features, from `main` |
| `fix/…` | Bug fixes, from `main` (or from `v1` for a baseline patch release `v1.0.x`) |
| `docs/…` | Documentation only |

Keep each pull request to one topic. Write commit messages in the imperative ("Add Inoreader export support").

## Test before you open a pull request

### 1. Locally

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt pytest
python -m pytest -q tests
python deezai.py --ui                                   # dashboard at http://127.0.0.1:8765/
```

CI runs the same tests on Windows and Linux with Python 3.11 and 3.13, plus the LookyAI end-to-end demo.

### 2. In a throwaway VM

Anything that touches processes, the network, Bluetooth, tripwires or the CTF sandbox should also be tried in a VM
so a mistake cannot affect your real computer or network:

- Follow the in-app **Software & VM setup guide** (`/homelab`) to make an Ubuntu 26.04 LTS or Kali VM in VirtualBox,
  VMware Workstation Pro or Proxmox VE.
- Or use the ready-made lab: `cd lookyai && vagrant up` (two VMs: a watcher and a fake AI agent), or
  `docker compose up` in `lookyai/`.
- Use a NAT or host-only network, take a snapshot first, and roll back afterwards.

## Checklist for every pull request

- [ ] Tests pass (`python -m pytest -q tests`) and new code has tests.
- [ ] Nothing leaves the computer unless online lookups are on, and nothing personal is ever sent
      (see [PRIVACY_AND_COMPLIANCE.md](PRIVACY_AND_COMPLIANCE.md)).
- [ ] Every new library, feed, icon, font or data source is added to `deezai/guide_credits.py` **and** `REFERENCES.md`.
- [ ] No ISOs, installers, firmware, binaries, licence keys or other people's code are committed; link to the vendor instead.
- [ ] No secrets: API keys, passwords, private keys (`~/.deezai_signing_key` stays on the publisher's machine).
- [ ] New pages: keyboard reachable, visible focus, labels/ARIA on controls, readable in light, dark and high-contrast modes.
- [ ] Every file starts with the copyright header used elsewhere in the project.

## Signed updates (publisher only)

AI-tool lists (`signatures_update.json`) and rules manifests (`rules_manifest.json`) are signed with the publisher's
Ed25519 key:

```bash
python tools/sign_signatures.py --new-key            # once; commit deezai/publisher_key.pub
python tools/sign_signatures.py rules_manifest.json  # writes rules_manifest.json.sig
```

Host both files at the same HTTPS address and point DeezAI at it with `DEEZAI_RULES_URL` or `<data>/rules_source.json`.
A manifest can only tighten crypto rules, never roll back to an older version, and adds plain phrases (never regular
expressions) to the AI-content checks.
