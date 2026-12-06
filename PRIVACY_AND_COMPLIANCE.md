<!-- Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE. -->
# Privacy and compliance checklist

DeezAI is distributed free of charge under a **proprietary licence** ([LICENSE](LICENSE)); it is not open source.
This checklist is reviewed for every release and every pull request. Tick-boxes describe the state of this branch
(December 2026).

## 1. Privacy by design

- [x] **Local only by default.** Findings, settings, feeds cache, keys and logs live in the DeezAI data folder
      (`deezai_data/`, owner-only permissions, optional AES-256-GCM encryption with `--encrypt-data`).
- [x] **No telemetry, analytics, crash reporting or tracking** of any kind. DeezAI has no server of its own.
- [x] **Online is opt-in.** Every internet request goes through the *online lookups* switch (`core.ONLINE`), off by default;
      airplane mode switches it off. Feeds and rules updates use `deezai/netfetch.py`: HTTPS only, public addresses only
      (re-checked on redirects), no cookies, a fixed User-Agent, size and time limits.
- [x] **Nothing personal is sent.** Feed and rules requests carry no identifiers, accounts or device data.
- [x] **Dashboard pages never contact outside sites.** Content Security Policy `connect-src 'self'`; feeds are fetched by
      DeezAI and shown as plain text, so publishers cannot see what you read.
- [x] **No credentials for feeds.** Inoreader is used only through public RSS export links you create; no password or token.
- [x] **Private keys stay put.** RSA private keys are written owner-only (0600) to `<data>/keys/`, optionally passphrase-encrypted;
      the dashboard only ever receives public keys and fingerprints.
- [x] **Browser storage** (launcher position, seen CTF events, theme) stays in your own browser's localStorage.
- [x] **Permissions log.** Turning online lookups on, changing feeds and making keys are recorded in the local permissions log.
- [ ] **Owner action:** publish a short privacy notice with any public download page (can reuse this section).

## 2. Intellectual property

- [x] **No bundled third-party software.** No ISOs, installers, firmware, VM images or vendor binaries are in the repository;
      the Software & VM guide and Hardware lab only **link** to vendors' own download pages. `tests/test_v2.py` fails if an
      `.iso/.img/.exe/.msi/.dmg/.deb/.rpm/.vmdk/.ova/.qcow2/.pkt/.bin/.tgz` file is committed.
- [x] **Every third-party library, feed, service, icon and standard is credited** in the app (`/credits`) and
      [REFERENCES.md](REFERENCES.md); tests fail if a requirement is missing.
- [x] **Feeds**: headline, date, short plain-text extract and a link only; full articles are never stored or republished.
- [x] **CTFtime API** used as its terms allow (personal display with links back; not a clone).
- [x] **Trademarks** named only to describe and link; no logos of other companies are bundled.
- [x] **Licences of dependencies** (MIT, BSD, Apache-2.0, PSF) are compatible with distributing DeezAI under its own licence;
      PyInstaller is used only to build, under its bootloader exception.
- [ ] **Owner action:** if DeezAI is ever made open source, choose a licence, update LICENSE and file headers, and re-check this list.

## 3. Security

- [x] Untrusted feeds: XML with DOCTYPE/ENTITY refused, sizes capped, markup stripped, only http(s) links kept.
- [x] Signed rules updates (Ed25519 publisher key), roll-back refused, crypto rules can only get stricter, phrases escaped.
- [x] RSA: 3072/4096-bit keys only, RSA-PSS/SHA-256, keys under 2048 bits (e.g. 348, 512, 1024) flagged insecure and never used to sign.
- [x] Dashboard: per-run API token, sign-in, Host allow-list, Origin check, strict CSP with nonces, `X-Frame-Options: DENY`.
- [x] Reference pages are awareness and defence only; radio/Wi-Fi attack content is limited to legal warnings and hardening.

## 4. Accessibility

- [x] Launcher, tabs and menus work with the keyboard (Enter/Space, arrows, Home/End, Escape) and have ARIA roles and labels.
- [x] Visible focus rings; skip links on new pages; `prefers-reduced-motion`, `prefers-contrast` and Windows high-contrast
      (`forced-colors`) respected.
- [x] Tab shading never changes text colour, so text contrast stays at WCAG AA in light and dark modes.

## 5. Branching and releases

- [x] `v1` tag marks the baseline; work happens on feature branches with pull requests ([CONTRIBUTING.md](CONTRIBUTING.md)).
- [ ] **Owner action:** turn on branch protection for `main` and tag protection for `v*` in GitHub settings.

## 6. Legal pointers (not legal advice)

UK GDPR / Data Protection Act 2018 (local-only processing means DeezAI itself collects no personal data);
Product Security and Telecommunications Infrastructure Act 2022 (referenced in the IoT guidance);
Wireless Telegraphy Act 2006 and Computer Misuse Act 1990 (why the Hardware lab only covers your own devices).
