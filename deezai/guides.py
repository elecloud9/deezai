# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Read-only reference pages: Software & VM guide, Hardware lab, Credits. One page template (web/guide.html)
renders all three from this data, so content and layout stay separate and are easy to review."""
from . import guide_credits, guide_hardware, guide_homelab

GUIDES = {g.GUIDE["id"]: g.GUIDE for g in (guide_homelab, guide_hardware, guide_credits)}
PATHS = {"/homelab": "homelab", "/hardware": "hardware", "/credits": "credits"}


def get(gid):
    return GUIDES.get(gid)


def all_links():
    """Every external link on the reference pages (used by tests and tools/check_links.py)."""
    out = []
    for g in GUIDES.values():
        for s in g["sections"]:
            for c in s["cards"]:
                for label, url in c.get("links", []):
                    if url.startswith("http"):
                        out.append((g["id"], c["name"], label, url))
    return out
