# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deezai import sitemap  # noqa: E402

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "deezai", "web")


def test_helper_knows_where_things_are():
    assert sitemap.answer("where is the firewall list on deezai").startswith("Firewall lab")
    assert "Hardware lab" in sitemap.answer("where are the firewalls")
    assert sitemap.find("where do I set up ollama", 1)[0]["url"] == "/#brain"
    assert sitemap.find("how do I open the wazuh dashboards", 1)[0]["url"] == "/ctf#soc"
    assert sitemap.answer("what is recall") is None                 # not a 'where' question
    assert "Firewall lab" in sitemap.for_prompt("where is the firewall list")


def test_every_site_address_exists():
    for title, url, *_ in sitemap.SITE:
        page, _, anchor = url.partition("#")
        name = {"/": "dashboard"}.get(page, page.strip("/"))
        html = open(os.path.join(WEB, name + ".html"), encoding="utf-8").read()
        if anchor and anchor not in ("airplane",):            # #airplane opens a dialog from script
            assert re.search(r'id="(p-)?%s"' % re.escape(anchor), html), f"{title}: #{anchor} not on {page}"


def test_helper_can_find_anything_the_app_says():
    from deezai import appindex
    ix = appindex.index()
    pages = {d["url"].split("#")[0] for d in ix["docs"]}
    assert {"/", "/hardware", "/ctf", "/crypto", "/code", "/tutorials", "/security", "/hosting"} <= pages     # every main page is in
    assert appindex.search("opnsense or pfsense", 1)[0]["url"] == "/hardware#fw"           # lab guide data, not just titles
    assert appindex.search("how many proxmox nodes for a cluster", 1)[0]["url"] == "/cloud#proxmox"
    assert appindex.search("add a viewer account", 1)[0]["url"].startswith("/hosting")
    assert "Firewall lab" in appindex.for_prompt("which firewall should I use")
    joined = " ".join(d["text"] for d in ix["docs"])
    assert "__AIW_TOKEN__" not in joined and "<script" not in joined                        # page code is never indexed


def test_security_lab_text_only_when_unlocked():
    from deezai import appindex
    locked = appindex.search("wazuh soc tiers dashboards", 5)
    assert all(h["url"].split("#")[0] not in appindex.LAB for h in locked)
    unlocked = appindex.search("wazuh soc tiers dashboards", 5, lab=True)
    assert any(h["url"].startswith("/ctf") for h in unlocked)


def test_typos_still_find_the_page():
    from deezai import appindex
    assert appindex.search("how do i scripy a user group and users", 1)[0]["url"].startswith("/tutorials")
    assert appindex._fix("firewal", appindex.index()["df"]) == "firewall"


def test_key_steps_are_findable():
    from deezai import appindex, brains
    g = brains.KEY_GUIDES["openai"]
    assert len(g["steps"]) >= 5 and "again" in " ".join(s[1] for s in g["steps"])
    for pid, p in brains.PROVIDERS.items():                                  # every helper has its own guide
        if pid == "builtin":
            continue
        k = brains.KEY_GUIDES[pid]
        assert k["steps"] and k["who"] and k["doc"].startswith("https://") and k["warn"]
        assert all(u.startswith("https://") for _, _, u in k["steps"] if u)
        if p["where"] == "cloud":
            assert "DeezAI" in k["steps"][-1][0]                                # ends with where to paste it
    assert appindex.search("openai api key create new secret key", 1)[0]["url"] == "/#brain"
    assert "Helper's brain" in sitemap.answer("where do I get an api key")


def test_only_plain_identity_questions_skip_the_model():
    from deezai.ui import _identity_only
    for q in ["who are you?", "who are you??", "which model are you", "are you claude?", "what's your name?", "who am I talking to?"]:
        assert _identity_only(q), q
    for q in ["what are you good at mistral", "what are you good at?", "which model should I download",
              "are you able to read pdfs", "which ai programs are on this computer", "what are you doing with my files"]:
        assert not _identity_only(q), q                     # these must reach the AI model
