<!-- Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE. -->
# Contributing to DeezAI

Thank you for helping. DeezAI is a personal project, free for personal, study and research use, so the rules are
simple and deliberately careful.

## Suggest an idea or report a problem

Open an issue: **Issues → New issue**, then pick a form.

| Form | Use it for |
| --- | --- |
| **Suggestion** | A new feature, a lab topic, a better explanation, a change to how something works |
| **Problem** | Something broken, wrong or confusing |

New issues land on the **DeezAI suggestions** board (GitHub Projects) in the **New** column. The owner moves them
through **Accepted → In progress (branch) → In review → Done**, or closes them with a reason.

Security problems in DeezAI itself: please do not open a public issue; contact the owner directly.

## Change it yourself (with an AI agent)

DeezAI is changed by **AI coding agents**, not by hand: people suggest and review, agents edit. The agent must read
[AGENTS.md](AGENTS.md) (the agent notes) in full first. Claude Code reads it automatically through `CLAUDE.md`; for
other agents, point them at AGENTS.md.

1. Comment on the issue that you would like it, and wait until the owner marks it **Accepted**.
2. Give the issue to your AI agent. It creates a branch from `main`, named `feature/<issue-number>-<short-name>`
   (or `fix/…`), and does the work there following AGENTS.md.
3. The agent opens a pull request into `main` using the template, ticks that it read the agent notes, and names itself
   and the notes version. The **Agent notes read** check fails otherwise.
4. Checks must pass (tests, self-audit, `bandit`, `pip-audit`), then the owner reviews.
5. Only the owner merges. AGENTS.md, CLAUDE.md, LICENSE and `.github/` can only change with the owner's review.

## What every change must keep

- **Awareness, not control.** No new actions beyond Freeze/Unfreeze on the user's own computer.
- **Metadata, never content.** No reading messages, pages, files or keystrokes.
- **Local by default.** Nothing leaves the computer unless online lookups are switched on.
- **Ask first, home only** for anything that touches a network.
- **Learning, not attacking.** No exploit or payload code, no instructions to attack real systems, no shopping or
  affiliate links, no vendor promotion.
- **No secrets or personal data** in code, tests, issues or screenshots: no real passwords, keys, tokens, names or
  assessment data.
- Plain English in the interface (UK spelling).
- Tests for new behaviour: `python -m pytest tests` and `python deezai.py --self-check` both pass.
- New requirements are added to `docs/catalogue.py`, then `python docs/catalogue.py` regenerates
  `docs/REQUIREMENTS.md`.

## Licence of contributions

DeezAI is licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE). By opening a pull request you agree that
your contribution is shared under that licence, and that the owner may also use it in DeezAI under other terms (for
example, to give a company permission to use DeezAI).
