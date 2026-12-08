# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
import os
import shutil
import sqlite3
import sys
import json
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deezai import readinglist as rl  # noqa: E402

URL = "https://example.org/news/one"


@pytest.fixture(autouse=True)
def own_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEZAI_READING_DIR", str(tmp_path / "userdata"))
    yield tmp_path


def slat(o, name):
    return next(s for s in o["slats"] if s["name"] == name)


def test_starts_with_eight_slats_and_unsorted_is_the_default():
    o = rl.overview("Alex")
    assert [s["name"] for s in o["slats"]] == [n for n, _ in rl.DEFAULT_SLATS]
    r = rl.add("alex", URL, "One")
    item = rl.overview("alex")["items"][0]
    assert r["ok"] and item["category"] == slat(o, "Unsorted")["id"] and item["status"] == "unread" and item["site"] == "example.org"


def test_only_ordinary_web_links_are_saved():
    for bad in ("", "javascript:alert(1)", "file:///etc/passwd", "data:text/html,hi", "https://user:pw@example.org/", "https://example.org/" + "a" * 2100):
        assert not rl.add("alex", bad)["ok"], bad
    assert rl.add("alex", "http://example.org/ok")["ok"]


def test_sharing_the_same_link_again_moves_it_to_the_top_without_a_copy():
    rl.add("alex", URL, "One")
    rl.set_status("alex", [rl.overview("alex")["items"][0]["id"]], "removed")
    r = rl.add("alex", URL, "One")
    o = rl.overview("alex")
    assert r["again"] and len(o["items"]) == 1 and o["items"][0]["status"] == "unread" and not o["bin"]


def test_each_account_sees_only_its_own_list():
    rl.add("alex", URL, "Alex's")
    rl.add("sam", "https://example.org/sam", "Sam's")
    assert [i["title"] for i in rl.overview("alex")["items"]] == ["Alex's"]
    assert [i["title"] for i in rl.overview("SAM")["items"]] == ["Sam's"]
    sam_id = rl.overview("sam")["items"][0]["id"]
    assert rl.set_status("alex", [sam_id], "removed")["changed"] == 0        # cannot touch someone else's item
    assert rl.move("alex", [sam_id], slat(rl.overview("alex"), "News")["id"])["moved"] == 0


def test_move_read_keep_remove_and_the_bin():
    rl.add("alex", URL, "One")
    o = rl.overview("alex")
    iid, news = o["items"][0]["id"], slat(o, "News")
    assert rl.move("alex", [iid], news["id"])["moved"] == 1
    assert slat(rl.overview("alex"), "News")["unread"] == 1
    rl.set_status("alex", [iid], "read")
    assert rl.overview("alex")["items"][0]["read_at"]
    rl.set_status("alex", [iid], "kept")
    assert rl.overview("alex")["items"][0]["status"] == "kept"
    rl.set_status("alex", [iid], "removed")
    o = rl.overview("alex")
    assert not o["items"] and o["bin"][0]["id"] == iid
    assert not rl.set_status("alex", [iid], "gone")["ok"]


def test_bin_empties_itself_after_thirty_days():
    rl.add("alex", URL)
    iid = rl.overview("alex")["items"][0]["id"]
    rl.set_status("alex", [iid], "removed")
    con = sqlite3.connect(rl.db_path())
    con.execute("UPDATE items SET removed_at=?", (time.time() - 31 * 86400,))
    con.commit()
    con.close()
    assert not rl.overview("alex")["bin"]


def test_deleting_a_slat_moves_its_items_to_unsorted_and_limits_hold():
    rl.add("alex", URL)
    o = rl.overview("alex")
    news, uns = slat(o, "News"), slat(o, "Unsorted")
    rl.move("alex", [o["items"][0]["id"]], news["id"])
    assert rl.delete_slat("alex", news["id"])["ok"]
    o = rl.overview("alex")
    assert o["items"][0]["category"] == uns["id"] and len(o["slats"]) == 7
    assert not rl.delete_slat("alex", uns["id"])["ok"]                 # Unsorted stays
    rl.delete_slat("alex", slat(o, "Health")["id"])
    assert not rl.delete_slat("alex", slat(rl.overview("alex"), "Recipes")["id"])["ok"]   # at least 6
    assert rl.add_slat("alex", "Travel")["ok"] and rl.add_slat("alex", "Garden")["ok"]
    assert not rl.add_slat("alex", "One too many")["ok"]               # 8 at most


def test_reordering_slats_and_editing_them():
    o = rl.overview("alex")
    ids = [s["id"] for s in o["slats"]][::-1]
    rl.order_slats("alex", ids)
    assert [s["id"] for s in rl.overview("alex")["slats"]] == ids
    sid = ids[0]
    assert rl.edit_slat("alex", sid, name="Cooking", colour="#123456", sort="oldest")["ok"]
    s = next(x for x in rl.overview("alex")["slats"] if x["id"] == sid)
    assert (s["name"], s["colour"], s["sort"]) == ("Cooking", "#123456", "oldest")
    rl.edit_slat("alex", sid, colour="red;")
    assert next(x for x in rl.overview("alex")["slats"] if x["id"] == sid)["colour"] == "#9AA6A5"


def test_stored_outside_the_app_folder_and_survives_replacing_the_app(tmp_path):
    rl.add("alex", URL, "Kept across updates")
    assert rl.db_path().startswith(str(tmp_path / "userdata"))
    app = os.path.dirname(os.path.dirname(os.path.abspath(rl.__file__)))
    assert not rl.db_path().startswith(app)
    assert rl.overview("alex")["items"][0]["title"] == "Kept across updates"


def test_upgrade_keeps_a_backup_and_refuses_a_newer_database(monkeypatch):
    rl.add("alex", URL, "Old")
    now = rl.SCHEMA_VERSION
    monkeypatch.setattr(rl, "SCHEMA_VERSION", now + 1)
    monkeypatch.setitem(rl.MIGRATIONS, now + 1, "ALTER TABLE items ADD COLUMN extra TEXT;")
    assert rl.overview("alex")["items"][0]["title"] == "Old"
    assert os.path.exists(rl.db_path() + f".bak-v{now}")
    monkeypatch.setattr(rl, "SCHEMA_VERSION", now)
    with pytest.raises(RuntimeError):
        rl.overview("alex")


def test_default_folder_is_the_persons_own_data_folder(monkeypatch):
    monkeypatch.delenv("DEEZAI_READING_DIR")
    d = rl.data_dir()
    assert "deezai" in d.lower() and "deezai_data" not in d


def test_web_summary_has_counts_and_no_more_than_four_drops_a_spoke():
    news = slat(rl.overview("alex"), "News")["id"]
    for n in range(6):
        rl.add("alex", f"https://example.org/{n}", f"Story {n}", category=news)
    w = rl.web_summary("alex")
    s = next(x for x in w["slats"] if x["id"] == news)
    assert w["unread"] == 6 and s["unread"] == 6 and len(s["drops"]) == 4 and s["drops"][0]["title"] == "Story 5"


def test_titles_are_stored_as_text():
    rl.add("alex", URL, "<img src=x onerror=alert(1)>  spaced   out ")
    assert rl.overview("alex")["items"][0]["title"] == "<img src=x onerror=alert(1)> spaced out"     # the page shows it with textContent


def teardown_module():
    shutil.rmtree(os.environ.get("DEEZAI_READING_DIR", "/nonexistent"), ignore_errors=True)


# ---------------- offline copies ----------------
from deezai import cleanpage, core  # noqa: E402

PAGE = b"""<html><head><title>Lanes</title><meta property="og:title" content="Council approves cycle lanes">
<meta property="og:site_name" content="Example News"><meta name="author" content="Jo Bloggs">
<meta property="article:published_time" content="2026-12-01T09:00:00Z"><link rel="canonical" href="https://example.org/news/lanes">
<script>steal()</script></head><body class="has-cookie-banner"><nav>Menu</nav><div class="cookie-banner">Cookies <button>OK</button></div>
<div class="ad-slot"><img src="https://ads.example.net/a.gif">Buy now</div><article><h1>Council approves cycle lanes</h1>
<p>The council voted on Tuesday to approve <a href="/plans">new cycle lanes</a> across the city centre, after a long consultation.</p>
<img data-src="/img/lane.jpg" alt="A new lane"><img src="/px.gif" width="1" height="1"><img src="/logo.svg">
<p onclick="evil()" style="color:red">Work starts in March and should take <b>six months</b>, the council said in a statement this morning.</p>
<div class="share-tools">Share on X</div><iframe src="https://example.net/frame"></iframe>
<p>Some residents <a href="javascript:alert(1)">objected</a> to the loss of parking spaces near the station and the busy market square.</p>
<div class="related-stories"><p>Another story that should not be part of this article at all, however long it is.</p></div></article>
<footer>Copyright</footer></body></html>"""
JPEG = b"\xff\xd8\xff\xe0fake-jpeg"


def fake_fetch(calls):
    def f(url, limit, accept):
        calls.append(url)
        if url.endswith("lane.jpg"):
            return JPEG, "image/jpeg", url, None
        if url.endswith(".svg"):
            return b"<svg onload=alert(1)>", "image/svg+xml", url, None
        if "paywall" in url:
            return b"<html><body><p>Subscribe to read.</p></body></html>", "text/html", url, "utf-8"
        if url.endswith(".zip"):
            return b"PK\x03\x04", "application/zip", url, None
        return PAGE, "text/html", url, "utf-8"
    return f


def test_clean_copy_keeps_the_article_and_drops_everything_else():
    r = cleanpage.clean(PAGE.decode(), "https://example.org/news/lanes?utm=1")
    h = r["html"]
    assert "six months" in h and "<strong>six months</strong>" in h and 'href="https://example.org/plans"' in h
    for bad in ("<script", "steal", "onclick", "style=", "iframe", "Buy now", "Cookies", "Share on X", "Another story", "Menu",
                "Copyright", "javascript:", "ads.example.net", "px.gif", "<h1"):
        assert bad not in h, bad
    assert r["images"] == ["https://example.org/img/lane.jpg", "https://example.org/logo.svg"]
    assert (r["title"], r["author"], r["publisher"]) == ("Council approves cycle lanes", "Jo Bloggs", "Example News")


def test_offline_copy_needs_online_lookups_and_keeps_the_link_otherwise(monkeypatch):
    rl.add("alex", "https://example.org/news/lanes")
    iid = rl.overview("alex")["items"][0]["id"]
    monkeypatch.setattr(core, "ONLINE", False)
    calls = []
    r = rl.save_copy("alex", iid, fetch=fake_fetch(calls))
    assert not r["ok"] and not calls and "Online lookups" in r["message"]


def test_offline_copy_saved_with_local_pictures_and_never_svg(monkeypatch):
    monkeypatch.setattr(core, "ONLINE", True)
    rl.add("alex", "https://example.org/news/lanes")
    iid = rl.overview("alex")["items"][0]["id"]
    r = rl.save_copy("alex", iid, fetch=fake_fetch([]))
    assert r["ok"]
    a = rl.article("alex", iid)
    assert a["has_copy"] and a["images"] == [True, False] and a["author"] == "Jo Bloggs" and a["title"] == "Council approves cycle lanes"
    assert rl.image("alex", iid, 0) == (JPEG, "image/jpeg")
    assert rl.image("alex", iid, 1) is None and rl.image("sam", iid, 0) is None       # no SVG; nobody else's pictures
    assert "six months" in rl.overview("alex")["items"][0]["excerpt"]


def test_paywalls_and_files_keep_just_the_link(monkeypatch):
    monkeypatch.setattr(core, "ONLINE", True)
    for u in ("https://example.org/paywall/story", "https://example.org/files.zip"):
        rl.add("alex", u)
    for i in rl.overview("alex")["items"]:
        r = rl.save_copy("alex", i["id"], fetch=fake_fetch([]))
        assert not r["ok"] and "link is kept" in r["message"]
    assert all(not i["has_copy"] for i in rl.overview("alex")["items"])


def test_private_addresses_are_never_fetched(monkeypatch):
    monkeypatch.setattr(core, "ONLINE", True)
    for u in ("http://127.0.0.1/admin", "http://192.168.1.1/", "http://169.254.169.254/latest/meta-data/"):
        rl.add("alex", u)
    for i in rl.overview("alex")["items"]:
        r = rl.save_copy("alex", i["id"])                     # the real fetcher
        assert not r["ok"]


def test_deleting_from_the_bin_removes_the_saved_pictures(monkeypatch):
    monkeypatch.setattr(core, "ONLINE", True)
    rl.add("alex", "https://example.org/news/lanes")
    iid = rl.overview("alex")["items"][0]["id"]
    rl.save_copy("alex", iid, fetch=fake_fetch([]))
    assert os.path.isdir(rl.files_dir(iid))
    rl.set_status("alex", [iid], "removed")
    rl.delete_now("alex", [iid])
    assert not os.path.exists(rl.files_dir(iid))


# ---------------- phones and tablets ----------------

def test_phone_tokens_are_hashed_shown_once_and_revocable():
    r = rl.new_token("alex", "My iPhone")
    tok = r["token"]
    assert r["ok"] and tok.startswith("dz_")
    con = sqlite3.connect(rl.db_path())
    stored = [x[0] for x in con.execute("SELECT hash FROM tokens")]
    con.close()
    assert tok not in stored and rl._hash(tok) in stored                 # only the hash is kept
    assert "token" not in rl.tokens("alex")[0] and "hash" not in rl.tokens("alex")[0]
    assert rl.token_owner(tok) == "alex" and rl.tokens("alex")[0]["last_used"]
    assert rl.token_owner("dz_wrong") is None and rl.token_owner("") is None and rl.token_owner("x" * 500) is None
    assert not rl.revoke_token("sam", rl.tokens("alex")[0]["id"])["ok"]  # not someone else's
    assert rl.revoke_token("alex", rl.tokens("alex")[0]["id"])["ok"]
    assert rl.token_owner(tok) is None


def test_phone_tokens_are_rate_limited_and_capped():
    tok = rl.new_token("alex", "Phone")["token"]
    results = [rl.token_owner(tok) for _ in range(rl.CLIP_PER_MINUTE + 1)]
    assert results[:-1] == ["alex"] * rl.CLIP_PER_MINUTE and results[-1] is False
    for n in range(rl.MAX_TOKENS - 1):
        assert rl.new_token("alex", f"t{n}")["ok"]
    assert not rl.new_token("alex", "one too many")["ok"]


def test_slat_by_name_for_shortcuts():
    assert rl.slat_by_name("alex", "news") == next(s["id"] for s in rl.overview("alex")["slats"] if s["name"] == "News")
    assert rl.slat_by_name("alex", "nope") is None and rl.slat_by_name("alex", "") is None


def test_version_one_lists_upgrade_to_add_tokens(monkeypatch):
    now = rl.SCHEMA_VERSION
    monkeypatch.setattr(rl, "SCHEMA_VERSION", 1)
    rl.add("alex", URL, "Old list")
    monkeypatch.setattr(rl, "SCHEMA_VERSION", now)
    assert rl.new_token("alex", "Phone")["ok"] and rl.overview("alex")["items"][0]["title"] == "Old list"
    assert os.path.exists(rl.db_path() + ".bak-v1")


def test_phone_route_needs_a_token_not_a_sign_in(tmp_path):
    import json
    import socket
    import subprocess
    import urllib.error
    import urllib.request
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = dict(os.environ, DEEZAI_READING_DIR=str(tmp_path / "ud"))
    proc = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(__file__), "..", "deezai.py"), "--ui", "--ui-port", str(port),
                             "--logdir", str(tmp_path / "log"), "--reportdir", str(tmp_path / "r"), "--no-agent-notice"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    base = f"http://127.0.0.1:{port}"

    def call(path, headers=None, body=None):
        req = urllib.request.Request(base + path, data=body, method="POST" if body is not None else "GET", headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read(), r.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers
    try:
        for _ in range(60):
            try:
                call("/signin")
                break
            except OSError:
                time.sleep(0.25)
        st, man, _ = call("/manifest.webmanifest")                      # installable without signing in, nothing private in it
        m = json.loads(man)
        assert st == 200 and m["share_target"]["action"] == "/share-in" and m["share_target"]["params"]["files"][0]["accept"][0] == "application/pdf" and m["display"] == "standalone"
        st, sw, h = call("/sw.js")
        assert st == 200 and b"indexedDB" in sw and "javascript" in h.get("Content-Type")
        assert call("/icon-192.png")[0] == 200 and call("/share")[0] in (303, 200) and b"TOKEN" not in call("/share")[1]
        body = json.dumps({"url": "https://example.org/from-phone", "title": "From my phone", "category": "News"}).encode()
        hdr = {"Content-Type": "application/json"}
        assert call("/api/clip", hdr, body)[0] == 401                                  # no token
        assert call("/api/clip", {**hdr, "Authorization": "Bearer dz_nope"}, body)[0] == 401
        monkey = dict(os.environ)
        os.environ["DEEZAI_READING_DIR"] = str(tmp_path / "ud")
        try:
            tok = rl.new_token("tester", "Shortcut")["token"]
        finally:
            os.environ.clear()
            os.environ.update(monkey)
        assert call("/api/clip", {**hdr, "Authorization": "Bearer " + tok, "Host": "evil.example"}, body)[0] == 403   # DNS rebinding
        st, out, _ = call("/api/clip", {**hdr, "Authorization": "Bearer " + tok}, body)
        assert st == 200 and json.loads(out)["ok"]
        st, out, _ = call("/api/clip", {**hdr, "Authorization": "Bearer " + tok}, json.dumps({"url": "javascript:alert(1)"}).encode())
        assert st == 400
        assert call("/api/reading", {"Authorization": "Bearer " + tok})[0] in (401, 403)   # a token opens nothing else
    finally:
        proc.terminate()
        proc.wait(timeout=10)
    os.environ["DEEZAI_READING_DIR"] = str(tmp_path / "ud")
    item = rl.overview("tester")["items"][0]
    assert item["title"] == "From my phone" and item["source"] in ("phone-ios", "phone-android")
    assert item["category"] == rl.slat_by_name("tester", "News")


# ---------------- manuals (PDF) ----------------

def make_pdf(text="Router reset: hold the button for 10 seconds.", pages=2, title="Router manual"):
    import io
    from reportlab.pdfgen import canvas
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.setTitle(title)
    for n in range(pages):
        c.drawString(72, 720, f"Page {n + 1}. {text}")
        c.showPage()
    c.save()
    return buf.getvalue()


def test_pdf_manual_is_kept_searchable_and_goes_to_manuals():
    pytest.importorskip("pypdf")
    pytest.importorskip("reportlab")
    data = make_pdf()
    r = rl.add_pdf("alex", data, "router.pdf")
    assert r["ok"] and "2 pages" in r["message"] and "searchable" in r["message"]
    o = rl.overview("alex")
    item = o["items"][0]
    assert item["kind"] == "pdf" and item["pages"] == 2 and item["title"] == "Router manual"
    assert item["category"] == slat(o, "Manuals")["id"] and "hold the button" in item["excerpt"]
    with open(rl.pdf_file("alex", item["id"]), "rb") as f:
        assert f.read() == data
    assert rl.pdf_file("sam", item["id"]) is None                       # nobody else's
    again = rl.add_pdf("alex", data, "router-copy.pdf")
    assert again["again"] and len(rl.overview("alex")["items"]) == 1   # same file: no copy


def test_only_real_pdfs_are_accepted(monkeypatch):
    assert not rl.add_pdf("alex", b"<html>not a pdf</html>", "x.pdf")["ok"]
    assert not rl.add_pdf("alex", b"", "x.pdf")["ok"]
    monkeypatch.setattr(rl, "PDF_LIMIT", 10)
    assert not rl.add_pdf("alex", b"%PDF-1.7 " + b"x" * 20, "big.pdf")["ok"]


def test_a_link_to_a_pdf_saves_the_pdf(monkeypatch):
    pytest.importorskip("reportlab")
    monkeypatch.setattr(core, "ONLINE", True)
    data = make_pdf(pages=1)
    rl.add("alex", "https://example.org/files/manual.pdf")
    iid = rl.overview("alex")["items"][0]["id"]
    r = rl.save_copy("alex", iid, fetch=lambda url, limit, accept: (data, "application/pdf", url, None))
    assert r["ok"] and rl.overview("alex")["items"][0]["kind"] == "pdf" and rl.pdf_file("alex", iid)


def test_pdf_without_pypdf_is_still_kept(monkeypatch):
    pytest.importorskip("reportlab")
    monkeypatch.setattr(rl, "_pdf_read", lambda data: ("", 0, ""))
    r = rl.add_pdf("alex", make_pdf(), "scan.pdf")
    assert r["ok"] and rl.overview("alex")["items"][0]["title"] == "scan.pdf"


# ---------------- the phone app: sync ----------------

def test_token_scopes_shortcut_tokens_cannot_read():
    add = rl.new_token("alex", "Shortcut")["token"]
    app = rl.new_token("alex", "Pixel", "sync")["token"]
    assert rl.token_owner(add) == "alex" and rl.token_owner(add, need="sync") is None
    assert rl.token_owner(app, need="sync") == "alex" and rl.token_owner(app) == "alex"     # the app may add links too
    assert {t["label"]: t["scope"] for t in rl.tokens("alex")} == {"Shortcut": "add", "Pixel": "sync"}
    assert rl.new_token("alex", "odd", "admin")["scope"] == "add"


def test_sync_list_sends_only_changes_and_deletions():
    rl.add("alex", "https://example.org/1", "One")
    rl.add("alex", "https://example.org/2", "Two")
    first = rl.sync_list("alex", 0)
    assert {i["title"] for i in first["items"]} == {"One", "Two"} and len(first["slats"]) == 8 and not first["deleted"]
    assert set(first["items"][0]) >= {"id", "title", "kind", "category", "status", "updated", "original_url"}
    time.sleep(0.05)
    two = next(i["id"] for i in first["items"] if i["title"] == "Two")
    rl.set_status("alex", [two], "read")
    second = rl.sync_list("alex", first["now"])
    assert [i["title"] for i in second["items"]] == ["Two"] and second["items"][0]["status"] == "read"
    time.sleep(0.05)
    rl.set_status("alex", [two], "removed")
    rl.delete_now("alex", [two])
    third = rl.sync_list("alex", second["now"])
    assert third["deleted"] == [two] and not third["items"]
    assert rl.sync_list("sam", 0)["items"] == []                       # nobody else's


def test_version_two_lists_upgrade_to_sync(monkeypatch):
    now = rl.SCHEMA_VERSION
    monkeypatch.setattr(rl, "SCHEMA_VERSION", 2)
    rl.add("alex", URL, "Before the app")
    con = sqlite3.connect(rl.db_path())                     # a token made by the version-2 code (no scope column yet)
    con.execute("INSERT INTO tokens (owner, label, hash, created) VALUES ('alex', 'Old shortcut', 'x', 1)")
    con.commit()
    con.close()
    monkeypatch.setattr(rl, "SCHEMA_VERSION", now)
    s = rl.sync_list("alex", 0)
    assert s["items"][0]["title"] == "Before the app" and s["items"][0]["updated"]
    assert rl.tokens("alex")[0]["scope"] == "add" and os.path.exists(rl.db_path() + ".bak-v2")


def test_sync_routes_need_an_app_token(tmp_path):
    import json
    import socket
    import subprocess
    import urllib.error
    import urllib.request
    os.environ["DEEZAI_READING_DIR"] = str(tmp_path / "ud")
    rl.add("tester", "https://example.org/a", "Article A")
    add_tok = rl.new_token("tester", "Shortcut")["token"]
    app_tok = rl.new_token("tester", "Pixel", "sync")["token"]
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    proc = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(__file__), "..", "deezai.py"), "--ui", "--ui-port", str(port),
                             "--logdir", str(tmp_path / "log"), "--reportdir", str(tmp_path / "r"), "--no-agent-notice"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=dict(os.environ))
    base = f"http://127.0.0.1:{port}"

    def call(path, tok=None, body=None, headers=None):
        h = dict(headers or {}, **({"Authorization": "Bearer " + tok} if tok else {}), **({"Content-Type": "application/json"} if body else {}))
        req = urllib.request.Request(base + path, data=body, method="POST" if body is not None else "GET", headers=h)
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
    try:
        for _ in range(60):
            try:
                call("/signin")
                break
            except OSError:
                time.sleep(0.25)
        assert call("/api/sync/list")[0] == 401
        assert call("/api/sync/list", add_tok)[0] == 401                     # a Shortcut token can't read
        assert call("/api/sync/list", app_tok, headers={"Host": "evil.example"})[0] == 403
        st, out = call("/api/sync/list?since=0", app_tok)
        d = json.loads(out)
        assert st == 200 and [i["title"] for i in d["items"]] == ["Article A"]
        iid = d["items"][0]["id"]
        st, out = call("/api/sync/status", app_tok, json.dumps({"ids": [iid], "status": "kept"}).encode())
        assert st == 200 and json.loads(out)["changed"] == 1
        assert call("/api/sync/pdf?id=%d" % iid, app_tok)[0] == 404          # not a PDF
        assert call("/api/sync/nope", app_tok)[0] == 404
        assert call("/api/reading", app_tok)[0] in (401, 403)                # a token opens nothing else
    finally:
        proc.terminate()
        proc.wait(timeout=10)
    assert rl.overview("tester")["items"][0]["status"] == "kept"


# ---------------- helper summaries ----------------

def test_summary_from_the_saved_copy_is_stored_and_labelled(monkeypatch):
    monkeypatch.setattr(core, "ONLINE", True)
    rl.add("alex", "https://example.org/news/lanes")
    iid = rl.overview("alex")["items"][0]["id"]
    rl.save_copy("alex", iid, fetch=fake_fetch([]))
    asked = {}

    def ask(prompt, system, page=None):
        asked.update(prompt=prompt, system=system, page=page)
        return "- Work starts in March and takes six months [2]", "Ollama llama3.2", None
    r = rl.summarise("alex", iid, ask=ask)
    assert r["ok"] and r["model"] == "Ollama llama3.2"
    assert "six months" in asked["prompt"] and "[1]" in asked["prompt"] and "British English" in asked["system"] and asked["page"] == "/reading"
    a = rl.article("alex", iid)
    assert a["summary"].startswith("- Work starts") and a["summary_model"] == "Ollama llama3.2" and a["summary_at"]
    assert rl.overview("alex")["items"][0]["has_summary"]


def test_no_summary_without_a_saved_copy_or_a_working_helper(monkeypatch):
    rl.add("alex", "https://example.org/link-only")
    iid = rl.overview("alex")["items"][0]["id"]
    called = []
    r = rl.summarise("alex", iid, ask=lambda *a, **k: called.append(1))
    assert not r["ok"] and not called and "saved copy" in r["message"]
    monkeypatch.setattr(core, "ONLINE", True)
    rl.add("alex", "https://example.org/news/lanes")
    iid2 = next(i["id"] for i in rl.overview("alex")["items"] if i["url"].endswith("lanes"))
    rl.save_copy("alex", iid2, fetch=fake_fetch([]))
    r = rl.summarise("alex", iid2, ask=lambda p, s, page=None: (None, "built-in", "built-in answers only. Built-in answer instead."))
    assert not r["ok"] and r["setup"] == "/#brain" and "built-in answers only" in r["message"]
    assert not rl.article("alex", iid2)["summary"]


def test_cloud_helper_is_not_asked_when_online_lookups_are_off(monkeypatch):
    from deezai import brains
    monkeypatch.setattr(core, "ONLINE", False)
    s = {"_keys": {"claude": "k"}}
    assert brains._not_ready(s, "claude", True) == "Online lookups are off"           # the rule summaries rely on


def test_long_texts_keep_their_start_and_end():
    text = "\n".join(f"Paragraph {n} " + "word " * 60 for n in range(200))
    p = rl._summary_prompt("Long", text)
    assert "[1] Paragraph 0" in p and "[200] Paragraph 199" in p and "[...]" in p and len(p) < 14000


# ---------------- import and export ----------------
BOOKMARKS = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">
<TITLE>Bookmarks</TITLE><H1>Bookmarks</H1>
<DL><p>
    <DT><H3 ADD_DATE="1" PERSONAL_TOOLBAR_FOLDER="true">Bookmarks bar</H3>
    <DL><p>
        <DT><A HREF="https://example.org/news/1" ADD_DATE="1700000000">News one</A>
        <DT><H3>Recipes</H3>
        <DL><p>
            <DT><A HREF="https://example.org/stew" ADD_DATE="1700000100">Beef stew</A>
            <DT><A HREF="javascript:alert(1)">Bookmarklet</A>
        </DL><p>
    </DL><p>
    <DT><A HREF="https://example.org/news/1">News one again</A>
</DL><p>"""


def test_chrome_bookmarks_import_into_unsorted_with_folder_tags():
    r = rl.import_bookmarks("alex", BOOKMARKS)
    assert r["ok"] and r["added"] == 2 and r["again"] == 1 and r["skipped"] == 1 and r["folders"] == {"recipes": 1}
    items = {i["title"]: i for i in rl.overview("alex")["items"]}
    unsorted = slat(rl.overview("alex"), "Unsorted")["id"]
    assert items["Beef stew"]["tags"] == ["recipes"] and items["Beef stew"]["category"] == unsorted
    assert items["Beef stew"]["source"] == "import" and items["Beef stew"]["added"] == 1700000100
    assert not rl.import_bookmarks("alex", "<html>nothing</html>")["ok"]


def test_export_and_import_round_trip_with_files(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "ONLINE", True)
    news = slat(rl.overview("alex"), "News")["id"]
    r = rl.add("alex", "https://example.org/news/lanes", category=news)
    rl.save_copy("alex", r["id"], fetch=fake_fetch([]))
    rl.edit("alex", r["id"], note="Read before the meeting")
    rl.set_status("alex", [r["id"]], "kept")
    rl.new_token("alex", "Phone")
    data = rl.export_zip("alex")
    import io
    import zipfile
    z = zipfile.ZipFile(io.BytesIO(data))
    meta = json.loads(z.read("reading.json"))
    assert "tokens" not in json.dumps(meta) and "dz_" not in json.dumps(meta)
    assert any(n.endswith("/0.jpg") for n in z.namelist())
    got = rl.import_zip("sam", data)                    # into another account (single-account export)
    assert got["ok"] and got["added"] == 1
    it = rl.overview("sam")["items"][0]
    assert it["status"] == "kept" and it["note"] == "Read before the meeting" and it["category"] == slat(rl.overview("sam"), "News")["id"]
    assert rl.image("sam", it["id"], 0) == (JPEG, "image/jpeg")
    again = rl.import_zip("sam", data)
    assert again["added"] == 0 and again["kept"] == 1     # already there: left as it is
    assert not rl.import_zip("sam", b"not a zip")["ok"]


def test_import_refuses_odd_file_names_inside_an_export():
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("reading.json", json.dumps({"format": "deezai-reading-list", "accounts": {"alex": {"items": [
            {"url": "https://example.org/x", "title": "X", "files": ["files/alex/1/../../evil.py", "files/alex/1/0.jpg"]}]}}}))
        z.writestr("files/alex/1/../../evil.py", "print(1)")
        z.writestr("files/alex/1/0.jpg", JPEG)
    r = rl.import_zip("alex", buf.getvalue())
    iid = rl.overview("alex")["items"][0]["id"]
    assert r["ok"] and sorted(os.listdir(rl.files_dir(iid))) == ["0.jpg"]


def test_book_is_one_page_with_pictures_inside_and_no_scripts(monkeypatch):
    monkeypatch.setattr(core, "ONLINE", True)
    news = slat(rl.overview("alex"), "News")["id"]
    r = rl.add("alex", "https://example.org/news/lanes", category=news)
    rl.save_copy("alex", r["id"], fetch=fake_fetch([]))
    page = rl.book_html("alex", news)
    assert "six months" in page and "data:image/jpeg;base64," in page and "<script" not in page.lower()
    assert rl.book_html("alex", 99999) is None


def test_backup_can_include_the_reading_list(tmp_path):
    import zipfile
    from deezai import reports
    rl.add("alex", URL, "Backed up")
    core.LOG_DIR = str(tmp_path / "log")
    os.makedirs(core.LOG_DIR, exist_ok=True)
    out = reports.export_data(str(tmp_path / "b.zip"), groups=["reading"])
    assert "reading_list/DeezAI-reading-list.zip" in zipfile.ZipFile(out).namelist()
    assert not any(g["on"] for g in reports.DATA_GROUPS if g["id"] == "reading")      # off unless ticked


# ---------------- weekly news sift ----------------
RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>Example News</title>
<item><title>Council approves cycle lanes</title><link>https://example.org/news/lanes</link><pubDate>Mon, 07 Dec 2026 09:00:00 GMT</pubDate>
<description>&lt;p&gt;Work starts in &lt;b&gt;March&lt;/b&gt;.&lt;/p&gt;</description></item>
<item><title>Rates held</title><link>https://example.org/news/rates</link></item>
<item><title>No link</title></item></channel></rss>"""
ATOM = b"""<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><title>Tech Blog</title>
<entry><title>Small models</title><link rel="alternate" href="https://example.net/slm"/><updated>2026-12-06T10:00:00Z</updated><summary>On a Pi.</summary></entry>
<entry><title>Same story again</title><link href="https://example.org/news/rates"/></entry></feed>"""
OPML = b"""<?xml version="1.0"?><opml version="1.0"><body><outline text="News" title="News">
<outline type="rss" text="Example News" xmlUrl="https://example.org/feed.xml"/></outline>
<outline type="rss" text="Tech Blog" xmlUrl="https://example.net/atom.xml"/></body></opml>"""


def feed_fetch(url, limit, accept):
    if url.endswith("feed.xml"):
        return RSS, "application/rss+xml", url, None
    if url.endswith("atom.xml"):
        return ATOM, "application/atom+xml", url, None
    if url == "https://example.com/":
        return b'<html><head><link rel="alternate" type="application/rss+xml" href="/feed.xml"></head></html>', "text/html", url, "utf-8"
    raise OSError("offline")


def test_opml_import_and_safe_parsing():
    r = rl.import_opml("alex", OPML)
    assert r["ok"] and r["added"] == 2
    feeds = {f["title"]: f for f in rl.rss_settings("alex")["feeds"]}
    assert feeds["Example News"]["folder"] == "News" and feeds["Tech Blog"]["folder"] == ""
    bomb = b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;">]><rss><channel><title>&b;</title></channel></rss>'
    with pytest.raises(ValueError):
        rl.parse_feed(bomb)
    assert not rl.import_opml("alex", bomb)["ok"]
    title, items = rl.parse_feed(RSS)
    assert title == "Example News" and [i["title"] for i in items] == ["Council approves cycle lanes", "Rates held"]
    assert "March" in items[0]["snippet"] and "<" not in items[0]["snippet"]


def test_weekly_collection_dedupes_caps_and_clears_last_week(monkeypatch):
    rl.import_opml("alex", OPML)
    rl.add_feed("alex", "https://example.com/")                 # a site address: its feed is found on the page
    monkeypatch.setattr(core, "ONLINE", False)
    assert not rl.collect("alex", fetch=feed_fetch)["ok"]       # nothing is fetched with Online lookups off
    monkeypatch.setattr(core, "ONLINE", True)
    rl.add("alex", "https://example.org/news/lanes")            # already saved: not offered again
    r = rl.collect("alex", fetch=feed_fetch)
    links = [i["link"] for i in rl.sift_list("alex")]
    assert r["ok"] and sorted(links) == ["https://example.net/slm", "https://example.org/news/rates"]   # deduped across feeds
    assert rl.web_summary("alex")["sift"] == 2
    kept = rl.sift_keep("alex", rl.sift_list("alex")[0]["id"])
    assert kept["ok"] and any(i["source"] == "rss" for i in rl.overview("alex")["items"])
    assert rl.sift_count("alex") == 1
    rl.collect("alex", fetch=feed_fetch)                        # next week: the unsifted one is cleared, then refilled
    assert rl.sift_count("alex") == 1
    rl.sift_skip("alex")
    assert rl.sift_count("alex") == 0 and rl.sift_list("sam") == []


def test_schedule_is_off_by_default_and_catches_up_after_a_missed_slot():
    assert not rl.rss_settings("alex")["enabled"] and rl.due_owners() == []
    st = rl.rss_settings("alex", enabled=True, day=0, hour=7)
    assert st["enabled"] and rl.due_owners() == []              # turning it on waits for the next slot
    con = sqlite3.connect(rl.db_path())
    con.execute("UPDATE rss_settings SET last_dump=?", (time.time() - 8 * 86400,))   # the computer was off last week
    con.commit()
    con.close()
    assert rl.due_owners() == ["alex"]
