# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Credits, licences and references (data for the /credits page and REFERENCES.md).

Rule: anything DeezAI uses that someone else made is listed here, with its licence or terms,
so no outside work is ever presented as DeezAI's own. tests/test_guides.py fails if a package in
requirements.txt is missing from LIBRARIES. Add an entry here in the same pull request that adds a
dependency, feed, icon or data source.
"""

UPDATED = "6 December 2026"

LIBRARIES = [
    {"name": "Python and its standard library", "licence": "PSF License 2.0", "url": "https://docs.python.org/3/license.html",
     "use": "Everything; the dashboard server, XML/JSON parsing, hashing."},
    {"name": "psutil", "licence": "BSD-3-Clause", "url": "https://github.com/giampaolo/psutil", "use": "Programs, connections, CPU and memory."},
    {"name": "openpyxl", "licence": "MIT", "url": "https://foss.heptapod.net/openpyxl/openpyxl", "use": "Excel spreadsheets."},
    {"name": "cryptography", "licence": "Apache-2.0 OR BSD-3-Clause", "url": "https://github.com/pyca/cryptography",
     "use": "AES-256-GCM, scrypt, Ed25519, X25519, RSA-3072/4096 (uses OpenSSL, Apache-2.0)."},
    {"name": "python-docx", "licence": "MIT", "url": "https://github.com/python-openxml/python-docx", "use": "Word reports."},
    {"name": "reportlab", "licence": "BSD-3-Clause (open-source toolkit)", "url": "https://www.reportlab.com/opensource/", "use": "PDF reports."},
    {"name": "pyserial (optional)", "licence": "BSD-3-Clause", "url": "https://github.com/pyserial/pyserial", "use": "USB/serial devices."},
    {"name": "bleak (optional)", "licence": "MIT", "url": "https://github.com/hbldh/bleak", "use": "Bluetooth listening."},
    {"name": "pytest (development only)", "licence": "MIT", "url": "https://github.com/pytest-dev/pytest", "use": "Tests; not shipped."},
    {"name": "PyInstaller (build only)", "licence": "GPL-2.0 with bootloader exception", "url": "https://pyinstaller.org",
     "use": "Builds the installers; the exception allows shipping non-GPL apps."},
]

FEEDS = [
    {"name": "OpenAI News RSS", "url": "https://openai.com/news/rss.xml", "terms": "https://openai.com/policies/terms-of-use/"},
    {"name": "Google DeepMind blog RSS", "url": "https://deepmind.google/blog/rss.xml", "terms": "https://policies.google.com/terms"},
    {"name": "Hugging Face blog feed", "url": "https://huggingface.co/blog/feed.xml", "terms": "https://huggingface.co/terms-of-service"},
    {"name": "Google News RSS search (xAI / Grok)", "url": "https://news.google.com", "terms": "https://policies.google.com/terms"},
    {"name": "The Verge AI RSS", "url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml", "terms": "https://www.voxmedia.com/legal/terms-of-use"},
    {"name": "TechCrunch AI feed", "url": "https://techcrunch.com/category/artificial-intelligence/feed/", "terms": "https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html"},
    {"name": "CTFtime API (events)", "url": "https://ctftime.org/api/", "terms": "https://ctftime.org/api/",
     "note": "Used for personal display only, with links back to CTFtime, as its API terms ask (no clones)."},
    {"name": "Your Inoreader exports", "url": "https://www.inoreader.com", "terms": "https://www.inoreader.com/terms_of_service",
     "note": "Only feeds you add yourself, through Inoreader's own public RSS export."},
]
FEEDS_NOTE = ("Feeds are shown as headline, date, a short plain-text extract and a link to the publisher. "
              "Articles stay the publishers' copyright; DeezAI never stores or republishes full articles.")

SERVICES = [
    {"name": "rdap.org", "url": "https://rdap.org", "use": "Who owns an IP address (on request)."},
    {"name": "NVD CVE API (NIST)", "url": "https://nvd.nist.gov/developers", "use": "CVE watch. This product uses the NVD API but is not endorsed or certified by the NVD."},
    {"name": "CISA Known Exploited Vulnerabilities", "url": "https://www.cisa.gov/known-exploited-vulnerabilities-catalog", "use": "CVE watch priorities."},
    {"name": "Hugging Face Hub API", "url": "https://huggingface.co/docs/hub/api", "use": "Who's who of AI models."},
    {"name": "ipify", "url": "https://www.ipify.org", "use": "Your public IP address (on request)."},
    {"name": "Service status feeds", "url": "https://status.claude.com",
     "use": "Cloud status from Anthropic, OpenAI, Google Cloud, AWS, Azure, Cloudflare and GitHub public status pages."},
    {"name": "AI provider APIs (only with your own key)", "url": "https://docs.claude.com",
     "use": "The optional cloud helper talks to the provider you choose (Anthropic, OpenAI, Google, xAI, Mistral) or a local Ollama."},
]

ARTWORK = [
    {"name": "Golden-ratio launcher (Fibonacci spiral)", "by": "Drawn for DeezAI in code (deezai/web/common.js) from the golden ratio φ = (1+√5)/2",
     "licence": "Part of DeezAI (see LICENSE)."},
    {"name": "DeezAI orb, mark, helper and mascot artwork (docs/brand, dashboard)", "by": "elecloud9", "licence": "Part of DeezAI (see LICENSE)."},
    {"name": "Line icons (home, grip, arrows) in the pages", "by": "Hand-written SVG paths in DeezAI's pages", "licence": "Part of DeezAI (see LICENSE)."},
    {"name": "Emoji", "by": "Drawn by your operating system's emoji font (Apple, Google Noto, Microsoft Segoe)", "licence": "Not bundled; each font's own licence."},
    {"name": "Fonts", "by": "Your system fonts (Inter if installed, else system-ui)", "licence": "Not bundled."},
]

STANDARDS = [
    {"name": "NIST SP 800-57 Part 1 Rev. 5 (key sizes)", "url": "https://csrc.nist.gov/pubs/sp/800/57/pt1/r5/final"},
    {"name": "NIST SP 800-131A Rev. 2 (algorithm transitions)", "url": "https://csrc.nist.gov/pubs/sp/800/131/a/r2/final"},
    {"name": "RFC 8017 (PKCS #1 v2.2: RSA, RSA-PSS)", "url": "https://www.rfc-editor.org/rfc/rfc8017"},
    {"name": "FIPS 203 / 204 / 205 (post-quantum)", "url": "https://csrc.nist.gov/projects/post-quantum-cryptography"},
    {"name": "NIST SP 800-82 Rev. 3 (OT security)", "url": "https://csrc.nist.gov/pubs/sp/800/82/r3/final"},
    {"name": "ISA/IEC 62443 series", "url": "https://www.isa.org/standards-and-publications/isa-standards/isa-iec-62443-series-of-standards"},
    {"name": "OWASP Top 10 for LLM Applications", "url": "https://genai.owasp.org"},
    {"name": "C2PA Content Credentials", "url": "https://c2pa.org"},
    {"name": "IPTC Digital Source Type vocabulary", "url": "https://cv.iptc.org/newscodes/digitalsourcetype/"},
    {"name": "WCAG 2.2 (accessibility)", "url": "https://www.w3.org/TR/WCAG22/"},
    {"name": "WAI-ARIA Authoring Practices: Tabs pattern", "url": "https://www.w3.org/WAI/ARIA/apg/patterns/tabs/"},
]

TRADEMARKS = ("Product names such as Raspberry Pi, Flipper Zero, Cisco Packet Tracer, VMware, VirtualBox, Proxmox, Ubuntu, Linux Mint, "
              "Kali Linux, TryHackMe, Inoreader, Claude, GPT, Gemini and Grok are trademarks of their owners. They are named only to "
              "describe and link to those products; no endorsement is implied, and DeezAI bundles none of their software.")


def _cards(rows, kind):
    out = []
    for r in rows:
        links = [[l, u] for l, u in (("Website", r.get("url")), ("Terms", r.get("terms"))) if u]
        tag = r.get("licence") or ""
        what = r.get("use") or r.get("note") or r.get("by") or ""
        out.append({"name": r["name"], "tag": tag, "what": what, "links": links})
    return out


GUIDE = {
    "id": "credits",
    "title": "Credits, licences & references",
    "kicker": "Credits",
    "updated": UPDATED,
    "intro": "Everything in DeezAI that someone else made: libraries, feeds, online services, artwork and the standards we follow. "
             "Nothing here is presented as DeezAI's own work.",
    "notice": TRADEMARKS,
    "contribute": True,
    "sections": [
        {"id": "libraries", "title": "Software libraries", "intro": "Installed from PyPI by requirements.txt; none is modified.", "cards": _cards(LIBRARIES, "lib")},
        {"id": "feeds", "title": "News and CTF feeds", "intro": FEEDS_NOTE, "cards": _cards(FEEDS, "feed")},
        {"id": "services", "title": "Online services (only when online lookups are on)", "intro": "Called only when you switch online lookups on or press a button that needs them.",
         "cards": _cards(SERVICES, "svc")},
        {"id": "artwork", "title": "Artwork, icons and fonts", "intro": "", "cards": [
            {"name": a["name"], "tag": a["licence"], "what": a["by"]} for a in ARTWORK]},
        {"id": "standards", "title": "Standards and references", "intro": "Documents DeezAI's advice is based on.",
         "cards": [{"name": s["name"], "links": [["Read", s["url"]]]} for s in STANDARDS]},
        {"id": "guides", "title": "Reference pages", "intro": "The Software & VM guide and the Hardware lab link to each vendor's own pages; every link is listed on those pages.",
         "cards": [{"name": "Software & VM setup guide", "links": [["Open", "/homelab"]]}, {"name": "Hardware lab", "links": [["Open", "/hardware"]]}]},
    ],
}
