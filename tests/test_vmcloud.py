# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""The VMs, containers & cloud page: one place for VM programs and ISOs, and two hands-on tutorials."""
import ipaddress
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from deezai import appindex, vmcloud  # noqa: E402

R = vmcloud.report()


def _urls(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from _urls(v)
    elif isinstance(x, list):
        for v in x:
            yield from _urls(v)
    elif isinstance(x, str) and re.match(r"^[a-z]+://\S+$", x):          # link fields, not sentences that mention an address
        yield x


def test_every_link_is_https_to_a_real_site():
    urls = list(_urls(R))
    assert len(urls) > 40
    assert all(u.startswith("https://") for u in urls), [u for u in urls if not u.startswith("https://")]


def test_downloads_are_all_in_one_place():
    names = " ".join(x["name"] for x in R["isos"])
    for want in ("Kali", "Ubuntu Server", "Proxmox VE", "Windows 11", "Debian"):
        assert want in names
    progs = " ".join(i["name"] for g in R["hypervisors"] for i in g["items"])
    for want in ("VMware Workstation", "VirtualBox", "Hyper-V", "UTM", "Vagrant", "Proxmox VE", "Packet Tracer"):
        assert want in progs
    assert R["proxmox"]["steps"] and R["proxmox"]["cluster"]


def test_tutorial_tasks_are_complete_and_unique():
    tasks = R["containers"]["tasks"] + R["cloud"]["tasks"] + R["containers"]["agent"]["tasks"]
    ids = [t["id"] for t in tasks]
    assert len(ids) == len(set(ids)) and len(R["containers"]["tasks"]) >= 8 and len(R["cloud"]["tasks"]) >= 6
    for t in tasks:
        assert t["title"] and t["steps"] and all(s["text"] for s in t["steps"])


def test_examples_use_made_up_lab_addresses_only():
    text = repr(R)
    for ip in re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", text):
        a = ipaddress.ip_address(ip)
        assert a in ipaddress.ip_network("192.168.56.0/24") or ip in ("127.0.0.1", "1.1.1.1", "8.8.8.8"), ip


def test_page_is_served_and_searchable():
    with open(os.path.join(ROOT, "deezai", "ui.py"), encoding="utf-8") as fh:
        ui = fh.read()
    assert '("/cloud", "cloud.html")' in ui and 'path == "/api/vmcloud"' in ui
    assert appindex.search("docker compose volume", 1)[0]["url"].startswith("/cloud")
    assert appindex.search("cloud-init template clone", 1)[0]["url"].startswith("/cloud")


def test_api_routes_are_not_shadowed():
    # Two branches for the same path means the second never runs (this happened with /api/cloud).
    with open(os.path.join(ROOT, "deezai", "ui.py"), encoding="utf-8") as f:
        ui = f.read()
    for method in re.split(r"def do_(?:GET|POST)\b", ui)[1:]:
        paths = re.findall(r'elif path == "(/api/[^"]+)":$', method, re.M)
        dupes = {p for p in paths if paths.count(p) > 1}
        assert not dupes, dupes


def test_openclaw_is_boxed_and_kept_local():
    a = R["containers"]["agent"]
    text = repr(a)
    assert "OpenClaw" in a["name"] and len(a["tasks"]) >= 5
    assert "practice VM" in " ".join(a["before"]) and "snapshot" in " ".join(a["before"])
    assert "127.0.0.1:18789" in text and "ssh -L" in text            # control page on loopback, reached by a tunnel
    assert "security audit" in text and "0.0.0.0" not in text
    assert all(u.startswith(("https://openclaw.ai", "https://docs.openclaw.ai", "https://github.com/openclaw/")) for u in _urls(a))
    from deezai import sitemap
    assert any(e[1] == "/cloud#c-agent" for e in sitemap.SITE)
