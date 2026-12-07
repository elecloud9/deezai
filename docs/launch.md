<!-- Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE. -->
# Launching DeezAI 1.0 in public: the owner's checklist

Everything in the repository is ready: the licence (PolyForm Noncommercial 1.0.0), the new name `deezai` in every link,
version 1.0.0, the [changelog](../CHANGELOG.md) and the [release notes](release-notes/v1.0.0.md). These steps need you,
on GitHub, in this order. About 20 minutes.

Checked before launch (7 Dec 2026): the full history of every branch has no real keys, passwords, private keys,
personal email addresses, assessment data or data files. The key-shaped strings are made-up test values.

## 1. Tidy the branches (2 minutes)
On your computer, in the DeezAI folder:
```
git push origin --delete feature/v2-upgrade hardware-lab
```
`archive/v2-upgrade` keeps the old v2 work. Delete it too if you would rather not publish it:
`git push origin --delete archive/v2-upgrade`.

## 2. Rename the repository (1 minute)
GitHub → `ai-watch` → **Settings → General → Repository name** → `deezai` → **Rename**.
GitHub redirects the old address. On each computer with a copy:
```
git remote set-url origin https://github.com/elecloud9/deezai.git
```

## 3. Make it public (2 minutes)
**Settings → General → Danger zone → Change visibility → Public.** Read GitHub's warning, then confirm.

## 4. Switch on the free safety features (3 minutes)
**Settings → Code security** (all free for public repositories):
- **Private vulnerability reporting**: on. People can report a security problem privately.
- **Dependabot alerts** and **Dependabot security updates**: on.
- **Secret scanning** and **Push protection**: on. GitHub blocks a push that contains a key.

## 5. Protect `main` (3 minutes)
**Settings → Rules → Rulesets → New branch ruleset** → target the default branch →
**Restrict deletions**, **Block force pushes**, **Require a pull request before merging** with **Require review from Code
Owners**, and **Require status checks to pass** (choose `test` and `Agent notes read`). Add yourself under **Bypass list** so you
can still push directly. Code Owners (`.github/CODEOWNERS`) means only you can approve changes to AGENTS.md, CLAUDE.md,
LICENSE and `.github/`.

## 6. Turn on Issues and the suggestions board (5 minutes)
- **Settings → General → Features**: tick **Issues** (and **Discussions** if you want a place for questions).
- **Projects → New project → Board**, name it *DeezAI suggestions*, columns New, Accepted, In progress, In review, Done.
  Under **Workflows**, turn on *Item added to project → New*. Link it to the repository.

## 7. Describe the repository (2 minutes)
On the repository page, the ⚙ next to **About**:
- Description: *AI awareness for your own devices, plus open labs on AI hardware, security and networks.*
- Topics: `ai`, `privacy`, `security-awareness`, `ollama`, `raspberry-pi`, `education`, `python`.
- Tick **Releases**.

## 8. Publish the release (3 minutes)
**Releases → Draft a new release** → **Choose a tag** → type `v1.0.0` → **Create new tag on publish** → target `main`.
Title: *DeezAI 1.0: first public release*. Paste the text of [release-notes/v1.0.0.md](release-notes/v1.0.0.md),
then **Publish release**. About 15 minutes later the Windows and Linux builds and their checksums appear on the release
by themselves (Actions tab shows progress).

Only the newest 5 releases are kept: when a release is published, the build deletes any older ones and their tags
(drafts are left alone, and the code for every version stays in the git history). For later versions, use the
next number (`v1.1.0`, `v1.2.0`, ...) and add `docs/release-notes/<tag>.md` first.

## 9. Check it as a stranger
Open the repository in a private browser window (signed out). Check the README reads well, the licence shows as
*Other* with the PolyForm text, and **Code → Download ZIP** works. Try the install guide on a spare computer if you can.

## Afterwards
- Send the link, with [using-deezai.md](using-deezai.md), to colleagues.
- Never publish assessment, student or personal data; keep using test data in screenshots.
- New features: AI agents on their own branch, reviewed by you ([CONTRIBUTING.md](../CONTRIBUTING.md)).
