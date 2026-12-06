<!-- Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE. -->
# DeezAI v2 upgrade: architecture and file plan

Baseline: tag `v1` (commit `fa88c59`). This upgrade keeps DeezAI's shape: a standard-library HTTP server (`deezai/ui.py`)
serving self-contained pages from `deezai/web/`, with shared behaviour injected from `common.js` / `common.css`, and
plain Python modules returning JSON. No new runtime dependencies.

```
ai-watch/
├── CONTRIBUTING.md                 NEW  branching off v1, local + VM testing, PR checklist, signed updates
├── PRIVACY_AND_COMPLIANCE.md       NEW  privacy-by-design / IP / security / accessibility checklist
├── REFERENCES.md                   NEW  every third-party library, feed, service, artwork, standard
├── docs/ARCHITECTURE-v2.md         NEW  this file
├── deezai/
│   ├── netfetch.py                 NEW  the one careful way to fetch: opt-in, HTTPS, public hosts, size/time caps
│   ├── rules_update.py             NEW  self-updating rules: built-in → cached signed → fetched signed manifest
│   ├── rsakeys.py                  NEW  RSA-3072/4096 generate, RSA-PSS sign/verify, key-strength verdicts
│   ├── feeds.py                    NEW  RSS/Atom + CTFtime parsing, Inoreader exports, cache, settings
│   ├── guides.py                   NEW  registry for the reference pages
│   ├── guide_homelab.py            NEW  Software & VM guide data (links only, no binaries)
│   ├── guide_hardware.py           NEW  Hardware lab data (Pi/Pico/Arduino, HATs, Flipper, IoT, ICS/PLC, privacy)
│   ├── guide_credits.py            NEW  Credits, licences & references data
│   ├── aicontent.py                CHG  extend(): signed phrase/tool additions, always regex-escaped
│   ├── cryptocheck.py              CHG  RSA row, live rules and key list in the report
│   ├── cli.py                      CHG  --rsa-gen/--rsa-sign/--rsa-verify/--rsa-check, --update-rules, rules on launch
│   ├── ui.py                       CHG  /feeds /homelab /hardware /credits pages; feeds, guide, rules, RSA APIs
│   ├── place.py                    CHG  airplane mode also blocks feed refresh and rules updates
│   ├── perms.py                    CHG  log RSA key creation and feed-list changes
│   └── web/
│       ├── common.js               CHG  golden-ratio launcher (every page), multi-shaded tabs, page list
│       ├── common.css              CHG  launcher, tab shading, forced-colors / reduced-motion rules
│       ├── feeds.html              NEW  News · Top of the Pops (models) · CTF & TryHackMe · Sources & Inoreader
│       ├── guide.html              NEW  one template for /homelab, /hardware, /credits (+ contributing modal)
│       ├── crypto.html             CHG  RSA keys section: check, make, list, current recommendations
│       └── dashboard.html          CHG  links to new pages; helper opens from the launcher
├── tests/test_v2.py                NEW  RSA, signed rules (incl. roll-back / weakening / ReDoS), feeds, guides, credits
└── tools/check_links.py            NEW  checks every vendor/feed link (needs internet)
```

## Data flow

```
launch ──> rules_update.startup()
             ├─ load_cached(): <data>/rules_manifest.json + .sig  (verify Ed25519, validate, apply)
             └─ if online and a source is set: check_now() in the background (12 h minimum gap)
                   netfetch.fetch(url) + fetch(url + ".sig") → verify → validate (stricter only, no roll-back)
                   → cache → apply: crypto policy (rsakeys), aicontent.extend(), feed list, model list

/feeds page ──GET /api/feeds──> feeds.data()        (cache + sources + model list; never fetches)
            ──POST /api/feeds-refresh──> thread: feeds.refresh() → netfetch → parse_feed / parse_ctftime → cache
            (page polls while busy; "new CTF event" detection happens in the browser against localStorage)

/crypto page ──POST /api/rsa/check──> rsakeys.check_public()   (public PEM only; private PEM refused)
             ──POST /api/rsa/generate──> rsakeys.generate()   (private key stays in <data>/keys, 0600)
```

## Design notes

- **Golden-ratio launcher.** Drawn at runtime from Fibonacci squares 1-1-2-3-5-8-13 (a 21 × 13 golden rectangle) with
  quarter-arcs; rotates by the golden angle (137.5°) when opened; default position is the golden section of the screen
  height. Pointer drag with a 5 px threshold (so a click is never a drag), Shift+arrows to move, Home to reset, menu with
  `role=menu`, roving focus, Escape returns focus. Replaces the dashboard's helper button (the helper is in its menu).
- **Multi-shaded tabs.** Any `nav.tabs`, `[role=tablist]` or the dashboard side menu with ≥ 2 entries gets a per-tab
  gradient stepping along one ramp (light → dark in light mode, dark → light in dark mode). Only backgrounds change, so
  text contrast stays AA; active tab keeps its solid style plus a ring; `forced-colors` falls back to system colours.
- **Feeds are server-side** so the page's CSP can stay `connect-src 'self'` and no publisher sees the reader.
- **Self-updating ≠ remote code.** Manifests carry data only (numbers, phrases, https links), signed, validated and
  never able to loosen security. Offline, the last good signed copy (or built-ins) is used.
