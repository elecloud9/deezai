# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Opt-in online lookups: ISP (RDAP), web pages, Hugging Face who's who, CVE watch."""
import html
import ipaddress
import json
import os
import re
import time

from . import core
from .core import add, now


def public_url(url):
    """True only for http(s) addresses on the public internet: never this computer, the home network, the router
    or cloud metadata addresses (so a page or a model's answer can't make DeezAI fetch something private)."""
    import socket
    from urllib.parse import urlparse
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password:
        return False
    try:
        infos = socket.getaddrinfo(u.hostname, u.port or (443 if u.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
    except (OSError, UnicodeError):
        return False
    for *_, addr in infos:
        a = ipaddress.ip_address(addr[0].split("%")[0])
        if not a.is_global or a.is_multicast:
            return False
    return True


def _get(url, limit=200_000, timeout=8):
    import urllib.request

    class _Safe(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if not public_url(newurl):
                raise urllib.error.URLError("redirected to a private or local address; not followed")
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    import urllib.error
    if not public_url(url):
        raise urllib.error.URLError("only public web addresses are allowed")
    req = urllib.request.Request(url, headers={"User-Agent": "DeezAI/1.0 (personal awareness tool)",
                                               "Accept": "application/rdap+json, application/json, text/html;q=0.9, */*;q=0.5"})
    with urllib.request.build_opener(_Safe).open(req, timeout=timeout) as r:
        return r.read(limit).decode(r.headers.get_content_charset() or "utf-8", "replace")


def isp_lookup(ip):
    """Who owns this address: network name, organisation, country, abuse e-mail (RDAP)."""
    if not core.ONLINE:
        return {"error": "Online lookups are off. Turn them on to ask who owns this address."}
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return {"error": "Not an IP address."}
    if addr.is_private or addr.is_loopback:
        return {"owner": "A device on your own network", "network": "private address",
                "advice": "Check your router's list of connected devices to see which one it is."}
    try:
        d = json.loads(_get(f"https://rdap.org/ip/{ip}"))
    except Exception as e:
        return {"error": f"Lookup failed: {e}"}
    out = {"network": d.get("name", ""), "country": d.get("country", ""), "range": f"{d.get('startAddress', '')} - {d.get('endAddress', '')}"}

    def walk(ents):
        for ent in ents or []:
            roles = ent.get("roles", [])
            v = ent.get("vcardArray", [None, []])[1]
            fn = next((x[3] for x in v if x[0] == "fn"), "")
            email = next((x[3] for x in v if x[0] == "email"), "")
            if "registrant" in roles and fn and "owner" not in out:
                out["owner"] = fn
            if "abuse" in roles and email and "abuse" not in out:
                out["abuse"] = email
            walk(ent.get("entities"))
    walk(d.get("entities"))
    out.setdefault("owner", out["network"])
    add("lookup", "LOW", f"Address {ip} belongs to {out['owner']}",
        f"network={out['network']} country={out['country']} abuse={out.get('abuse', '?')}")
    return out


def read_web_page(url):
    """Fetch a page the person asked about; return plain text (untrusted)."""
    if not core.ONLINE:
        return None, "Online lookups are off."
    if not re.match(r"^https?://[^\s/]+\.[^\s]+", url):
        return None, "That doesn't look like a web address."
    try:
        raw = _get(url)
    except Exception as e:
        return None, f"Could not open the page: {e}"
    title = re.search(r"<title[^>]*>(.*?)</title>", raw, re.I | re.S)
    text = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", raw)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", html.unescape(text)).strip()
    return {"title": html.unescape(title.group(1).strip()) if title else url, "text": text[:6000]}, None


def whoiswho_path():
    return os.path.join(core.LOG_DIR or ".", "whoiswho.json")


def load_whoiswho():
    try:
        with open(whoiswho_path(), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def update_whoiswho(limit=200):
    """Opt-in: refresh known models from Hugging Face's free public catalogue."""
    if not core.ONLINE:
        return {"error": "Online lookups are off. Turn them on to update the who's who from Hugging Face."}
    models = {}
    for task in ("text-generation", "image-text-to-text", "automatic-speech-recognition", "text-to-image"):
        try:
            data = json.loads(_get(f"https://huggingface.co/api/models?pipeline_tag={task}&sort=downloads&direction=-1&limit={limit // 4}"))
        except Exception as e:
            return {"error": f"Hugging Face could not be reached: {e}"}
        for m in data:
            mid = m.get("id") or m.get("modelId")
            if mid:
                models[mid] = {"id": mid, "task": task, "downloads": m.get("downloads"), "likes": m.get("likes"),
                               "url": f"https://huggingface.co/{mid}"}
    ww = {"updated": now(), "source": "https://huggingface.co/models", "models": models}
    with core.private_open(whoiswho_path()) as fh:
        json.dump(ww, fh)
    add("whoiswho", "INFO", f"Who's who updated from Hugging Face: {len(models)} models", "top models by downloads, 4 tasks")
    return {"updated": ww["updated"], "count": len(models)}


def cve_watch(products=None, per=8):
    from .agents import installed_agents          # local import avoids a cycle
    """Opt-in: NVD keyword search for each installed AI product + CISA KEV matches."""
    if not core.ONLINE:
        return {"error": "Online lookups are off. Turn them on to check for CVEs."}
    import urllib.parse
    products = products or sorted({a["name"].split(" (")[0].split()[0].lower() for a in installed_agents()}
                                  | {"ollama", "langchain", "llama.cpp", "open-webui", "comfyui", "gradio", "vllm"})
    res = {"checked": now(), "products": {}, "kev": []}
    try:
        kev = json.loads(_get("https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json", limit=8_000_000))
        kev_ids = {v["cveID"]: v for v in kev.get("vulnerabilities", [])}
    except Exception as e:
        kev_ids, res["kev_error"] = {}, str(e)
    for prod in products[:15]:
        try:
            d = json.loads(_get("https://services.nvd.nist.gov/rest/json/cves/2.0?resultsPerPage="
                                f"{per}&keywordSearch={urllib.parse.quote(prod)}", limit=3_000_000, timeout=20))
        except Exception as e:
            res["products"][prod] = {"error": str(e)}
            continue
        items = []
        for v in d.get("vulnerabilities", []):
            c = v.get("cve", {})
            cid = c.get("id", "")
            desc = next((x["value"] for x in c.get("descriptions", []) if x.get("lang") == "en"), "")
            metrics = c.get("metrics", {})
            score = None
            for k in ("cvssMetricV31", "cvssMetricV30", "cvssMetricV40", "cvssMetricV2"):
                if metrics.get(k):
                    score = metrics[k][0].get("cvssData", {}).get("baseScore")
                    break
            items.append({"id": cid, "score": score, "published": c.get("published", "")[:10],
                          "summary": desc[:240], "kev": cid in kev_ids, "url": f"https://nvd.nist.gov/vuln/detail/{cid}"})
            if cid in kev_ids:
                res["kev"].append(cid)
        res["products"][prod] = {"total": d.get("totalResults", 0), "items": sorted(items, key=lambda i: -(i["score"] or 0))}
        time.sleep(0.7)        # NVD asks for gentle use without an API key
    n = sum(len(p.get("items", [])) for p in res["products"].values())
    add("security", "MEDIUM" if res["kev"] else "LOW", f"CVE watch: {n} CVEs listed for installed AI software",
        f"known exploited (CISA KEV): {', '.join(res['kev']) or 'none'}")
    with core.private_open(os.path.join(core.LOG_DIR, "cve_watch.json")) as fh:
        json.dump(res, fh)
    return res


def last_cve_watch():
    try:
        with open(os.path.join(core.LOG_DIR, "cve_watch.json"), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


RELEASES_API = "https://api.github.com/repos/elecloud9/deezai/releases/latest"
RELEASES_PAGE = "https://github.com/elecloud9/deezai/releases/latest"


def _vtuple(v):
    """'v1.2.10' -> (1, 2, 10). Anything that is not a plain version number sorts lowest."""
    m = re.match(r"^v?\.?(\d+)\.(\d+)(?:\.(\d+))?$", str(v or "").strip())    # "v.1.1.1" is a typo seen once
    return tuple(int(x or 0) for x in m.groups()) if m else (0, 0, 0)


def _version_file():
    return os.path.join(core.LOG_DIR, "version_check.json") if core.LOG_DIR else None


def last_version_check():
    """This copy's version and the result of the last check (never goes online)."""
    from . import __version__
    out = {"current": __version__, "page": RELEASES_PAGE, "online": core.ONLINE}
    p = _version_file()
    last = core._jload(p, None) if p else None
    if isinstance(last, dict) and last.get("latest"):
        out.update({k: last.get(k) for k in ("latest", "checked", "notes_url")})
        out["newer"] = _vtuple(last["latest"]) > _vtuple(__version__)
    return out


def check_version():
    """Ask GitHub for the newest release, only when the person presses Check and Online lookups is on.
    Reads the release's name and number only: nothing about this computer is sent, and nothing is downloaded."""
    from . import __version__
    if not core.ONLINE:
        return dict(last_version_check(), error="Online lookups are off. Turn them on to check for a new version.")
    try:
        d = json.loads(_get(RELEASES_API, limit=100_000))
    except Exception as e:
        return dict(last_version_check(), error=f"Could not reach GitHub: {e}")
    tag = str(d.get("tag_name") or "")[:40]
    if not _vtuple(tag) > (0, 0, 0):
        return dict(last_version_check(), error="GitHub did not give a version number.")
    url = str(d.get("html_url") or "")
    rec = {"latest": tag.lstrip("v"), "checked": time.strftime("%Y-%m-%d %H:%M"),
           "notes_url": url if url.startswith("https://github.com/elecloud9/deezai/") else RELEASES_PAGE}
    p = _version_file()
    if p:
        core._jdump(p, rec)
    return last_version_check()
