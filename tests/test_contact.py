# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The maker's email address is on the trust page and the dashboard links to it (FR-238)."""
import pathlib

WEB = pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web"


def test_contact_is_shown_and_linked():
    trust = (WEB / "trust.html").read_text(encoding="utf-8")
    assert 'id="contact"' in trust and 'href="mailto:elecloud09@gmail.com' in trust
    assert 'href="/trust#contact"' in (WEB / "dashboard.html").read_text(encoding="utf-8")
