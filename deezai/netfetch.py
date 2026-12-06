# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""One careful way to fetch from the internet, for feeds and rules updates.

  * Only when the person has turned online lookups on (core.ONLINE; airplane mode turns it off).
  * HTTPS only, public addresses only (never this computer, the home network or cloud metadata),
    re-checked on every redirect.
  * No cookies, no referrer, no identifiers: a fixed User-Agent and nothing else about the person.
  * Size and time limits on every response.
"""
import urllib.error
import urllib.request
from urllib.parse import urlparse

from . import core

UA = "DeezAI/1.2 (personal awareness tool; +local-only)"


class OfflineError(RuntimeError):
    pass


def allowed(url):
    from .online import public_url
    u = urlparse(url)
    return u.scheme == "https" and public_url(url)


class _Safe(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not allowed(newurl):
            raise urllib.error.URLError("redirected to a non-HTTPS, private or local address; not followed")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, limit=1_000_000, timeout=10, accept="*/*"):
    """Raw bytes of `url` (at most `limit`). Raises OfflineError when online lookups are off."""
    if not core.ONLINE:
        raise OfflineError("Online lookups are off.")
    if not allowed(url):
        raise urllib.error.URLError("only public HTTPS addresses are allowed")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    opener = urllib.request.build_opener(_Safe)        # no HTTPCookieProcessor: nothing is remembered between calls
    with opener.open(req, timeout=timeout) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"response larger than {limit} bytes; refused")
    return data
