<!-- Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE. -->
# References and third-party attribution

Everything DeezAI uses that someone else made is listed here and on the in-app **Credits, licences & references** page
(`/credits`, data in [`deezai/guide_credits.py`](deezai/guide_credits.py)). Nothing below is presented as DeezAI's own work.
`tests/test_v2.py` fails if a package in `requirements.txt`, or a library or feed in `guide_credits.py`, is missing from this file.

Checked: 6 December 2026.

## Software libraries

| Library | Licence | Used for |
| --- | --- | --- |
| Python and its standard library ([licence](https://docs.python.org/3/license.html)) | PSF License 2.0 | Everything: dashboard server, XML/JSON, hashing |
| [psutil](https://github.com/giampaolo/psutil) | BSD-3-Clause | Programs, connections, CPU, memory |
| [openpyxl](https://foss.heptapod.net/openpyxl/openpyxl) | MIT | Excel spreadsheets |
| [cryptography](https://github.com/pyca/cryptography) | Apache-2.0 OR BSD-3-Clause (bundles OpenSSL, Apache-2.0) | AES-256-GCM, scrypt, Ed25519, X25519, RSA-3072/4096 |
| [python-docx](https://github.com/python-openxml/python-docx) | MIT | Word reports |
| [reportlab](https://www.reportlab.com/opensource/) | BSD-3-Clause (open-source toolkit) | PDF reports |
| [pyserial](https://github.com/pyserial/pyserial) (optional) | BSD-3-Clause | USB / serial devices |
| [bleak](https://github.com/hbldh/bleak) (optional) | MIT | Bluetooth listening |
| [pytest](https://github.com/pytest-dev/pytest) (development only) | MIT | Tests (not shipped) |
| [PyInstaller](https://pyinstaller.org) (build only) | GPL-2.0 with bootloader exception | Building installers |

No library is modified or vendored; all come from PyPI through `requirements.txt`.

## Feeds (only fetched when online lookups are on)

Feeds are shown as headline, date, a short plain-text extract and a link back. Articles remain the publishers' copyright;
DeezAI never stores or republishes full articles.

| Feed | Address | Terms |
| --- | --- | --- |
| OpenAI News RSS | https://openai.com/news/rss.xml | https://openai.com/policies/terms-of-use/ |
| Google DeepMind blog RSS | https://deepmind.google/blog/rss.xml | https://policies.google.com/terms |
| Hugging Face blog feed | https://huggingface.co/blog/feed.xml | https://huggingface.co/terms-of-service |
| Google News RSS search (xAI / Grok) | https://news.google.com/rss/search?q=xAI+OR+Grok… | https://policies.google.com/terms |
| The Verge AI RSS | https://www.theverge.com/rss/ai-artificial-intelligence/index.xml | https://www.voxmedia.com/legal/terms-of-use |
| TechCrunch AI feed | https://techcrunch.com/category/artificial-intelligence/feed/ | https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html |
| CTFtime API (events) | https://ctftime.org/api/v1/events/ | https://ctftime.org/api/ — personal display with links back; no clone |
| Your Inoreader exports | the public RSS link you create in Inoreader | https://www.inoreader.com/terms_of_service |

TryHackMe publishes no public feed of new rooms, so DeezAI links to its pages instead of scraping them.
The signed rules update (see `deezai/rules_update.py`) may replace this list; changes must be added here too.

## Online services (only when online lookups are on, or when you press a button that needs them)

- [rdap.org](https://rdap.org): who owns an IP address.
- [NVD CVE API](https://nvd.nist.gov/developers) (NIST): CVE watch. *This product uses the NVD API but is not endorsed or certified by the NVD.*
- [CISA Known Exploited Vulnerabilities](https://www.cisa.gov/known-exploited-vulnerabilities-catalog): CVE watch priorities.
- [Hugging Face Hub API](https://huggingface.co/docs/hub/api): who's who of AI models.
- [ipify](https://www.ipify.org): your public IP address.
- Public status feeds of Anthropic, OpenAI, Google Cloud, AWS, Azure, Cloudflare and GitHub: cloud status.
- AI provider APIs (Anthropic, OpenAI, Google, xAI, Mistral) or a local Ollama: the optional helper, only with your own key.

## Artwork, icons and fonts

| Item | Made by | Licence |
| --- | --- | --- |
| Golden-ratio launcher (Fibonacci spiral) | Drawn for DeezAI in code (`deezai/web/common.js`) from φ = (1+√5)/2 | Part of DeezAI (LICENSE) |
| DeezAI orb, mark, helper and mascot (`docs/brand`, dashboard) | elecloud9 | Part of DeezAI (LICENSE) |
| Line icons (home, grip, arrows) | Hand-written SVG paths in DeezAI's pages | Part of DeezAI (LICENSE) |
| Emoji | Your operating system's emoji font | Not bundled |
| Fonts | System fonts (Inter if installed, else system-ui) | Not bundled |

## Standards and references

- NIST SP 800-57 Part 1 Rev. 5 — key sizes: https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final
- NIST SP 800-131A Rev. 2 — algorithm transitions: https://csrc.nist.gov/pubs/sp/800/131/a/r2/final
- RFC 8017 — PKCS #1 v2.2 (RSA, RSA-PSS): https://www.rfc-editor.org/rfc/rfc8017
- FIPS 203 / 204 / 205 — post-quantum: https://csrc.nist.gov/projects/post-quantum-cryptography
- NIST SP 800-82 Rev. 3 — OT security: https://csrc.nist.gov/pubs/sp/800/82/r3/final
- ISA/IEC 62443 series: https://www.isa.org/standards-and-publications/isa-standards/isa-iec-62443-series-of-standards
- OWASP Top 10 for LLM Applications: https://genai.owasp.org
- C2PA Content Credentials: https://c2pa.org · IPTC Digital Source Type: https://cv.iptc.org/newscodes/digitalsourcetype/
- WCAG 2.2: https://www.w3.org/TR/WCAG22/ · WAI-ARIA tabs pattern: https://www.w3.org/WAI/ARIA/apg/patterns/tabs/

## Vendor pages linked from the Software & VM guide and the Hardware lab

Every vendor link is listed on those pages and in `deezai/guide_homelab.py` / `deezai/guide_hardware.py`.
Run `python tools/check_links.py` (needs internet) to confirm they still resolve.

## Trademarks

Raspberry Pi, Flipper Zero, Cisco Packet Tracer, VMware, VirtualBox, Proxmox, Ubuntu, Linux Mint, Kali Linux, TryHackMe,
Inoreader, Claude, GPT, Gemini and Grok are trademarks of their owners. They are named only to describe and link to those
products; no endorsement is implied, and DeezAI bundles none of their software, ISOs or installers.
