# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Check that every external link on the reference pages, feeds and model tracker still answers.

  python tools/check_links.py            # needs internet; prints only problems, exit code 1 if any

Uses HEAD (falling back to GET) with a short timeout. Some vendor sites refuse automated requests (403/429);
those are listed as 'check by hand', not failures.
"""
import os
import sys
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deezai import guides, rules_update  # noqa: E402


def urls():
    seen = {}
    for gid, card, label, url in guides.all_links():
        seen.setdefault(url, f"{gid}: {card} / {label}")
    r = rules_update.DEFAULTS
    for f in r["feeds"]["news"] + r["feeds"]["ctf"]:
        seen.setdefault(f["url"], f"feed: {f['name']}")
    for p in r["models"]["providers"]:
        for k in ("chat", "api", "docs", "news"):
            if p.get(k):
                seen.setdefault(p[k], f"model tracker: {p['name']} {k}")
    return seen


def status(url):
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers={"User-Agent": "DeezAI link check"})
        try:
            with urllib.request.urlopen(req, timeout=12) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (403, 405, 400):
                continue
            return e.code
        except Exception as e:                     # DNS, TLS, timeout
            return str(e)[:60]
    return "?"


if __name__ == "__main__":
    bad = 0
    for url, where in sorted(urls().items()):
        s = status(url)
        if s in (403, 429):
            print(f"check by hand ({s}): {url}  [{where}]")
        elif not (isinstance(s, int) and s < 400):
            bad += 1
            print(f"BROKEN ({s}): {url}  [{where}]")
    print(f"{len(urls())} links checked, {bad} broken.")
    sys.exit(1 if bad else 0)
