<!-- Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE. -->
# Contributing to DeezAI

Thank you for helping. DeezAI is a personal, proprietary project shared for testing and feedback, so the rules are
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

## Change it yourself

For now, **every new function is built on its own branch by an AI coding agent**, and the owner reviews and merges.
This keeps `main` stable while the project is young.

1. Comment on the issue that you would like it, and wait until the owner marks it **Accepted**.
2. An AI coding agent (for example Claude Code) creates a branch from `main`, named
   `feature/<issue-number>-<short-name>` (or `fix/…` for a problem), and does the work there.
3. Open a pull request into `main` using the template. Link the issue (`Closes #12`).
4. Checks must pass (CI runs the tests, the self-audit, `bandit` and `pip-audit`), then the owner reviews.
5. Only the owner merges. Branches are deleted after merging.

Nobody pushes straight to `main`, and one branch carries one function.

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

DeezAI is proprietary (see [LICENSE](LICENSE)). By opening a pull request you agree that the owner may use your
contribution in DeezAI under that licence.
