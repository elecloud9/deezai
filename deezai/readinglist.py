# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Reading list: articles, recipes and manuals each person chose to keep, sorted into category slats.

Why it lives apart from the rest of DeezAI's data: a reading list is kept for months or years, so it is stored in the
person's own data folder (not the app folder or deezai_data/), where a new DeezAI build can never overwrite it. Every
item belongs to one signed-in account; nobody sees anyone else's list.

Saving an item is always the user's own choice for that one item (AGENTS.md section 2). A page is fetched only when
the user asks for an offline copy of that article, with Online lookups on: once, without the browser's cookies or
sign-ins, never from a local or private address. The copy keeps the words and pictures only (see cleanpage.py).
"""
import hashlib
import json
import re
import os
import secrets
import shutil
import sqlite3
import sys
import threading
import time
from urllib.parse import urlparse

from . import cleanpage, core

SCHEMA_VERSION = 4
MAX_URL = 2048
BIN_DAYS = 30
MIN_SLATS, MAX_SLATS = 6, 8
STATUSES = ("unread", "read", "kept", "removed")
SORTS = ("newest", "oldest", "unread", "site")
# the starting slats; people rename, recolour and reorder them
DEFAULT_SLATS = (("News", "#378ADD"), ("Law and policy", "#7F77DD"), ("Security", "#E24B4A"), ("Tech and AI", "#1D9E75"),
                 ("Recipes", "#EF9F27"), ("Manuals", "#888780"), ("Health", "#D4537E"), ("Unsorted", "#9AA6A5"))
UNSORTED = "Unsorted"
PAGE_LIMIT = 3 * 1024 * 1024           # the page itself
IMAGE_LIMIT = 3 * 1024 * 1024          # each picture
IMAGE_BUDGET = 25                      # seconds for all the pictures of one article
PDF_LIMIT = 50 * 1024 * 1024           # a manual
PDF_PAGES_READ = 300                   # pages whose text is kept for search
IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif", "image/webp": "webp", "image/avif": "avif"}  # never SVG: it can carry script
_lock = threading.Lock()

# each step upgrades the database by one version; steps are only ever added, never changed
MIGRATIONS = {
    1: """
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY, owner TEXT NOT NULL, name TEXT NOT NULL, parent_id INTEGER,
        position INTEGER NOT NULL DEFAULT 0, colour TEXT NOT NULL DEFAULT '#9AA6A5', sort TEXT NOT NULL DEFAULT 'newest');
    CREATE TABLE IF NOT EXISTS items (
        id INTEGER PRIMARY KEY, owner TEXT NOT NULL, url TEXT NOT NULL, title TEXT NOT NULL, site TEXT NOT NULL DEFAULT '',
        added_at REAL NOT NULL, source TEXT NOT NULL DEFAULT 'paste', kind TEXT NOT NULL DEFAULT 'link-only',
        category_id INTEGER, note TEXT NOT NULL DEFAULT '', tags TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'unread', read_at REAL, removed_at REAL,
        snapshot TEXT, author TEXT, publisher TEXT, published_at TEXT, original_url TEXT, archive_url TEXT,
        summary TEXT, summary_model TEXT, summary_at REAL,
        UNIQUE(owner, url));
    CREATE INDEX IF NOT EXISTS items_owner ON items(owner, category_id, status);
    """,
    2: """
    CREATE TABLE IF NOT EXISTS tokens (
        id INTEGER PRIMARY KEY, owner TEXT NOT NULL, label TEXT NOT NULL, hash TEXT NOT NULL UNIQUE,
        created REAL NOT NULL, last_used REAL);
    """,
    # phone app sync: what a token may do, when each item last changed, and which items were deleted
    3: """
    ALTER TABLE tokens ADD COLUMN scope TEXT NOT NULL DEFAULT 'add';
    ALTER TABLE items ADD COLUMN updated_at REAL;
    UPDATE items SET updated_at = added_at;
    CREATE TABLE IF NOT EXISTS deleted (id INTEGER NOT NULL, owner TEXT NOT NULL, at REAL NOT NULL);
    CREATE INDEX IF NOT EXISTS deleted_owner ON deleted(owner, at);
    CREATE TRIGGER IF NOT EXISTS items_new AFTER INSERT ON items WHEN NEW.updated_at IS NULL
        BEGIN UPDATE items SET updated_at = (julianday('now') - 2440587.5) * 86400.0 WHERE id = NEW.id; END;
    CREATE TRIGGER IF NOT EXISTS items_touch AFTER UPDATE ON items WHEN NEW.updated_at IS OLD.updated_at
        BEGIN UPDATE items SET updated_at = (julianday('now') - 2440587.5) * 86400.0 WHERE id = NEW.id; END;
    CREATE TRIGGER IF NOT EXISTS items_gone AFTER DELETE ON items
        BEGIN INSERT INTO deleted (id, owner, at) VALUES (OLD.id, OLD.owner, (julianday('now') - 2440587.5) * 86400.0); END;
    """,
    # the optional weekly news sift (RSS and Atom feeds)
    4: """
    CREATE TABLE IF NOT EXISTS feeds (id INTEGER PRIMARY KEY, owner TEXT NOT NULL, url TEXT NOT NULL, title TEXT NOT NULL DEFAULT '',
        folder TEXT NOT NULL DEFAULT '', added REAL NOT NULL, last_fetch REAL, last_error TEXT, UNIQUE(owner, url));
    CREATE TABLE IF NOT EXISTS sift (id INTEGER PRIMARY KEY, owner TEXT NOT NULL, feed_id INTEGER, feed TEXT NOT NULL DEFAULT '',
        title TEXT NOT NULL, link TEXT NOT NULL, published TEXT NOT NULL DEFAULT '', snippet TEXT NOT NULL DEFAULT '',
        dump_at REAL NOT NULL, state TEXT NOT NULL DEFAULT 'new');
    CREATE INDEX IF NOT EXISTS sift_owner ON sift(owner, state);
    CREATE TABLE IF NOT EXISTS rss_settings (owner TEXT PRIMARY KEY, enabled INTEGER NOT NULL DEFAULT 0, day INTEGER NOT NULL DEFAULT 6,
        hour INTEGER NOT NULL DEFAULT 7, last_dump REAL);
    """,
}


def data_dir():
    """The person's own data folder: survives reinstalling or replacing DeezAI. DEEZAI_READING_DIR overrides it."""
    env = os.environ.get("DEEZAI_READING_DIR")
    if env:
        return env
    if sys.platform.startswith("win"):
        return os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "DeezAI")
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Application Support/DeezAI")
    return os.path.join(os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "deezai")


def db_path():
    return os.path.join(data_dir(), "reading.db")


def _connect():
    os.makedirs(data_dir(), exist_ok=True)
    path = db_path()
    existed = os.path.exists(path) and os.path.getsize(path) > 0
    con = sqlite3.connect(path, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT)")
    row = con.execute("SELECT v FROM meta WHERE k='schema_version'").fetchone()
    have = int(row["v"]) if row else 0
    if have > SCHEMA_VERSION:
        con.close()
        raise RuntimeError("This reading list was made by a newer DeezAI. Update DeezAI to open it.")
    if have < SCHEMA_VERSION:
        if existed and have:
            con.close()                       # copy the file as it is before changing it, so nothing can be lost
            shutil.copy2(path, f"{path}.bak-v{have}")
            con = sqlite3.connect(path, timeout=10)
            con.row_factory = sqlite3.Row
        for v in range(have + 1, SCHEMA_VERSION + 1):
            con.executescript(MIGRATIONS[v])
            con.execute("INSERT OR REPLACE INTO meta (k, v) VALUES ('schema_version', ?)", (str(v),))
        con.commit()
    return con


def _owner(owner):
    o = str(owner or "").strip().lower()[:60]
    return o or "me"


def _clean(text, n):
    return " ".join(str(text or "").split())[:n]


def check_url(url):
    """(url, error). Only ordinary web links: no javascript:, file:, data: or links with a password in them."""
    u = str(url or "").strip()
    if not u:
        return None, "Paste a link first."
    if len(u) > MAX_URL:
        return None, "That link is too long (2,048 characters at most)."
    p = urlparse(u)
    if p.scheme.lower() not in ("http", "https") or not p.hostname:
        return None, "Only web links (http or https) can be saved."
    if p.username or p.password:
        return None, "That link has a sign-in name or password in it. Remove it first."
    return u, None


def site_of(url):
    h = (urlparse(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def _ensure_slats(con, owner):
    if con.execute("SELECT 1 FROM categories WHERE owner=? LIMIT 1", (owner,)).fetchone():
        return
    for i, (name, colour) in enumerate(DEFAULT_SLATS):
        con.execute("INSERT INTO categories (owner, name, position, colour) VALUES (?,?,?,?)", (owner, name, i, colour))
    con.commit()


def _unsorted_id(con, owner):
    r = con.execute("SELECT id FROM categories WHERE owner=? AND name=? AND parent_id IS NULL", (owner, UNSORTED)).fetchone()
    if r:
        return r["id"]
    pos = con.execute("SELECT COALESCE(MAX(position), -1) + 1 AS p FROM categories WHERE owner=?", (owner,)).fetchone()["p"]
    cur = con.execute("INSERT INTO categories (owner, name, position, colour) VALUES (?,?,?,?)", (owner, UNSORTED, pos, "#9AA6A5"))
    return cur.lastrowid


def _cat_ok(con, owner, cid):
    try:
        cid = int(cid)
    except (TypeError, ValueError):
        return None
    r = con.execute("SELECT id FROM categories WHERE owner=? AND id=?", (owner, cid)).fetchone()
    return r["id"] if r else None


def files_dir(iid):
    return os.path.join(data_dir(), "files", str(int(iid)))


def _drop_files(ids):
    for i in ids:
        shutil.rmtree(files_dir(i), ignore_errors=True)


def _empty_bin(con, owner):
    old = [r["id"] for r in con.execute("SELECT id FROM items WHERE owner=? AND status='removed' AND removed_at < ?",
                                        (owner, time.time() - BIN_DAYS * 86400))]
    for i in old:
        con.execute("DELETE FROM items WHERE id=?", (i,))
    _drop_files(old)


def _item(r):
    return {"id": r["id"], "url": r["url"], "title": r["title"], "site": r["site"], "added": r["added_at"], "source": r["source"],
            "kind": r["kind"], "category": r["category_id"], "note": r["note"], "tags": [t for t in r["tags"].split(",") if t],
            "status": r["status"], "read_at": r["read_at"], "removed_at": r["removed_at"], "has_summary": bool(r["summary"]),
            "has_copy": r["kind"] == "article" and bool(r["snapshot"]), "pages": _pages(r["snapshot"]) if r["kind"] == "pdf" else 0, "excerpt": _excerpt(r["snapshot"]),
            "author": r["author"] or "", "publisher": r["publisher"] or ""}


def _pages(snap):
    try:
        return int(json.loads(snap).get("pages") or 0) if snap else 0
    except (ValueError, TypeError):
        return 0


def _excerpt(snap):
    try:
        return (json.loads(snap).get("text") or "")[:400] if snap else ""
    except ValueError:
        return ""


def overview(owner):
    """Everything the contents page needs: slats in order, each with its items, plus the bin."""
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            _ensure_slats(con, owner)
            _empty_bin(con, owner)
            con.commit()
            cats = [dict(r) for r in con.execute("SELECT id, name, parent_id, position, colour, sort FROM categories WHERE owner=? ORDER BY position, id", (owner,))]
            items = [_item(r) for r in con.execute("SELECT * FROM items WHERE owner=? ORDER BY added_at DESC", (owner,))]
        finally:
            con.close()
    live = [i for i in items if i["status"] != "removed"]
    for c in cats:
        mine = [i for i in live if i["category"] == c["id"]]
        c["count"], c["unread"] = len(mine), sum(1 for i in mine if i["status"] == "unread")
    return {"slats": cats, "items": live, "bin": [i for i in items if i["status"] == "removed"],
            "unread": sum(1 for i in live if i["status"] == "unread"), "bin_days": BIN_DAYS, "max_slats": MAX_SLATS}


def add(owner, url, title="", note="", category=None, source="paste"):
    owner = _owner(owner)
    url, err = check_url(url)
    if err:
        return {"ok": False, "message": err}
    title = _clean(title, 300) or site_of(url) or url[:300]
    source = source if source in ("paste", "phone-ios", "phone-android", "rss", "import") else "paste"
    with _lock:
        con = _connect()
        try:
            _ensure_slats(con, owner)
            cid = _cat_ok(con, owner, category) or _unsorted_id(con, owner)
            old = con.execute("SELECT id FROM items WHERE owner=? AND url=?", (owner, url)).fetchone()
            if old:                    # shared again: bring it back to the top as unread instead of making a copy
                con.execute("UPDATE items SET added_at=?, status='unread', removed_at=NULL, category_id=? WHERE id=?", (time.time(), cid, old["id"]))
                iid, again = old["id"], True
            else:
                cur = con.execute("INSERT INTO items (owner, url, title, site, added_at, source, category_id, note) VALUES (?,?,?,?,?,?,?,?)",
                                  (owner, url, title, site_of(url), time.time(), source, cid, _clean(note, 2000)))
                iid, again = cur.lastrowid, False
            con.commit()
        finally:
            con.close()
    return {"ok": True, "id": iid, "again": again, "message": "Already saved: moved back to the top." if again else "Saved."}


def _ids(ids):
    out = []
    for i in (ids if isinstance(ids, (list, tuple)) else [ids])[:500]:
        try:
            out.append(int(i))
        except (TypeError, ValueError):
            continue
    return out


def edit(owner, iid, title=None, note=None, tags=None):
    owner = _owner(owner)
    sets, vals = [], []
    if title is not None:
        t = _clean(title, 300)
        if not t:
            return {"ok": False, "message": "A headline cannot be empty."}
        sets.append("title=?"), vals.append(t)
    if note is not None:
        sets.append("note=?"), vals.append(str(note or "")[:2000])
    if tags is not None:
        tl = tags if isinstance(tags, list) else str(tags).split(",")
        sets.append("tags=?"), vals.append(",".join(dict.fromkeys(_clean(t, 30).lower() for t in tl if _clean(t, 30)))[:300])
    if not sets:
        return {"ok": False, "message": "Nothing to change."}
    with _lock:
        con = _connect()
        try:
            n = con.execute(f"UPDATE items SET {', '.join(sets)} WHERE owner=? AND id=?", (*vals, owner, int(iid))).rowcount  # nosec B608 - column names are fixed above
            con.commit()
        finally:
            con.close()
    return {"ok": bool(n), "message": "Saved." if n else "That item is not in your list."}


def move(owner, ids, category):
    owner = _owner(owner)
    ids = _ids(ids)
    with _lock:
        con = _connect()
        try:
            cid = _cat_ok(con, owner, category)
            if not cid:
                return {"ok": False, "message": "That slat is not in your list."}
            n = sum(con.execute("UPDATE items SET category_id=? WHERE owner=? AND id=?", (cid, owner, i)).rowcount for i in ids)
            con.commit()
        finally:
            con.close()
    return {"ok": True, "moved": n}


def set_status(owner, ids, status):
    """unread, read, kept or removed (removed goes to the bin and is deleted after 30 days)."""
    owner = _owner(owner)
    if status not in STATUSES:
        return {"ok": False, "message": "Unknown status."}
    ids, now = _ids(ids), time.time()
    with _lock:
        con = _connect()
        try:
            n = 0
            for i in ids:
                if status == "removed":
                    n += con.execute("UPDATE items SET status='removed', removed_at=? WHERE owner=? AND id=?", (now, owner, i)).rowcount
                elif status == "unread":
                    n += con.execute("UPDATE items SET status='unread', read_at=NULL, removed_at=NULL WHERE owner=? AND id=?", (owner, i)).rowcount
                else:
                    n += con.execute("UPDATE items SET status=?, read_at=COALESCE(read_at, ?), removed_at=NULL WHERE owner=? AND id=?",
                                     (status, now, owner, i)).rowcount
            con.commit()
        finally:
            con.close()
    return {"ok": True, "changed": n}


def delete_now(owner, ids):
    """Empty chosen items from the bin straight away (only items already in the bin)."""
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            gone = [i for i in _ids(ids) if con.execute("DELETE FROM items WHERE owner=? AND id=? AND status='removed'", (owner, i)).rowcount]
            n = len(gone)
            con.commit()
            _drop_files(gone)
        finally:
            con.close()
    return {"ok": True, "deleted": n}


def add_slat(owner, name, colour="#9AA6A5", parent=None):
    owner = _owner(owner)
    name = _clean(name, 40)
    if not name:
        return {"ok": False, "message": "Give the slat a name."}
    with _lock:
        con = _connect()
        try:
            _ensure_slats(con, owner)
            pid = _cat_ok(con, owner, parent) if parent else None
            if not pid and con.execute("SELECT COUNT(*) AS n FROM categories WHERE owner=? AND parent_id IS NULL", (owner,)).fetchone()["n"] >= MAX_SLATS:
                return {"ok": False, "message": f"There are already {MAX_SLATS} slats. Rename one, or add this inside a slat."}
            if con.execute("SELECT 1 FROM categories WHERE owner=? AND lower(name)=lower(?) AND parent_id IS ?", (owner, name, pid)).fetchone():
                return {"ok": False, "message": "There is already a slat with that name."}
            pos = con.execute("SELECT COALESCE(MAX(position), -1) + 1 AS p FROM categories WHERE owner=?", (owner,)).fetchone()["p"]
            cur = con.execute("INSERT INTO categories (owner, name, parent_id, position, colour) VALUES (?,?,?,?,?)",
                              (owner, name, pid, pos, _colour(colour)))
            con.commit()
            return {"ok": True, "id": cur.lastrowid}
        finally:
            con.close()


def _colour(c):
    c = str(c or "")
    return c if len(c) == 7 and c[0] == "#" and all(ch in "0123456789abcdefABCDEF" for ch in c[1:]) else "#9AA6A5"


def edit_slat(owner, cid, name=None, colour=None, sort=None):
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            cid = _cat_ok(con, owner, cid)
            if not cid:
                return {"ok": False, "message": "That slat is not in your list."}
            if name is not None:
                n = _clean(name, 40)
                if not n:
                    return {"ok": False, "message": "Give the slat a name."}
                con.execute("UPDATE categories SET name=? WHERE id=?", (n, cid))
            if colour is not None:
                con.execute("UPDATE categories SET colour=? WHERE id=?", (_colour(colour), cid))
            if sort is not None and sort in SORTS:
                con.execute("UPDATE categories SET sort=? WHERE id=?", (sort, cid))
            con.commit()
        finally:
            con.close()
    return {"ok": True}


def order_slats(owner, ids):
    """Save the order of the blinds (the dashboard web's spokes follow it)."""
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            for pos, cid in enumerate(_ids(ids)):
                con.execute("UPDATE categories SET position=? WHERE owner=? AND id=?", (pos, owner, cid))
            con.commit()
        finally:
            con.close()
    return {"ok": True}


def delete_slat(owner, cid):
    """Delete a slat: its items (and any slats inside it) move to Unsorted; nothing is lost."""
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            cid = _cat_ok(con, owner, cid)
            if not cid:
                return {"ok": False, "message": "That slat is not in your list."}
            uid = _unsorted_id(con, owner)
            if cid == uid:
                return {"ok": False, "message": "Unsorted is where things go when a slat is deleted, so it stays."}
            if con.execute("SELECT COUNT(*) AS n FROM categories WHERE owner=? AND parent_id IS NULL", (owner,)).fetchone()["n"] <= MIN_SLATS:
                if con.execute("SELECT parent_id FROM categories WHERE id=?", (cid,)).fetchone()["parent_id"] is None:
                    return {"ok": False, "message": f"Keep at least {MIN_SLATS} slats. Rename this one instead."}
            kids = [r["id"] for r in con.execute("SELECT id FROM categories WHERE owner=? AND parent_id=?", (owner, cid))]
            for k in kids + [cid]:
                con.execute("UPDATE items SET category_id=? WHERE owner=? AND category_id=?", (uid, owner, k))
                con.execute("DELETE FROM categories WHERE owner=? AND id=?", (owner, k))
            con.commit()
        finally:
            con.close()
    return {"ok": True}


def web_summary(owner):
    """The small numbers the dashboard's news web draws: slats in order with unread counts (no titles)."""
    o = overview(owner)
    top = [s for s in o["slats"] if s["parent_id"] is None][:MAX_SLATS]
    newest = {}
    for i in o["items"]:
        if i["status"] == "unread":
            newest.setdefault(i["category"], []).append({"id": i["id"], "title": i["title"]})
    return {"unread": o["unread"], "sift": sift_count(owner), "slats": [{"id": s["id"], "name": s["name"], "colour": s["colour"], "unread": s["unread"],
                                              "drops": newest.get(s["id"], [])[:4]} for s in top]}


# ---------------- offline copies ----------------

def _fetch(url, limit, accept):
    """(bytes, content type, final address). Public addresses only, also after every redirect; no cookies are sent."""
    import urllib.error
    import urllib.request
    from . import online

    class _Safe(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            if not online.public_url(newurl):
                raise urllib.error.URLError("redirected to a private or local address; not followed")
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    if not online.public_url(url):
        raise urllib.error.URLError("only public web addresses can be saved")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; DeezAI reading list)", "Accept": accept,
                                               "Accept-Language": "en-GB,en;q=0.8"})
    with urllib.request.build_opener(_Safe).open(req, timeout=10) as r:   # nosec B310 - scheme and address checked above
        data = r.read(limit + 1)
        if len(data) > limit:
            raise ValueError("too large")
        return data, (r.headers.get_content_type() or ""), r.geturl(), r.headers.get_content_charset()


def _google_news(url):
    h = (urlparse(url).hostname or "").lower()
    return h == "news.google.com" or h.endswith(".news.google.com")


def save_copy(owner, iid, fetch=None):
    """Fetch one saved article once and keep a clean copy (words and pictures; no adverts, scripts or trackers)."""
    owner, fetch = _owner(owner), fetch or _fetch
    if not core.ONLINE:
        return {"ok": False, "message": "Switch Online lookups on to save an offline copy. The link is kept either way."}
    with _lock:
        con = _connect()
        try:
            row = con.execute("SELECT id, url, title FROM items WHERE owner=? AND id=?", (owner, int(iid))).fetchone()
        finally:
            con.close()
    if not row:
        return {"ok": False, "message": "That item is not in your list."}
    try:
        raw, ctype, final, charset = fetch(row["url"], PDF_LIMIT, "text/html,application/xhtml+xml;q=0.9,application/pdf;q=0.8,*/*;q=0.5")
    except Exception as e:      # noqa: BLE001 - any network failure: keep the link and say why in plain words
        return {"ok": False, "message": f"Could not fetch the page ({type(e).__name__}). The link is kept; try again later."}
    if ctype == "application/pdf" or raw[:5] == b"%PDF-":
        return _store_pdf(owner, row["id"], raw, final)
    if ctype not in ("text/html", "application/xhtml+xml"):
        return {"ok": False, "message": "That link is not a web page or a PDF. The link is kept."}
    if len(raw) > PAGE_LIMIT:
        return {"ok": False, "message": "That page is too large to keep (3 MB at most). The link is kept."}
    page = cleanpage.clean(raw.decode(charset or "utf-8", "replace"), final)
    if page["words"] < 40:
        return {"ok": False, "message": "Could not find an article on that page (it may be behind a paywall or need a sign-in). The link is kept."}
    original = page["canonical"] if page["canonical"] and not _google_news(page["canonical"]) else final
    folder = files_dir(row["id"])
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder, exist_ok=True)
    kinds, started = [], time.time()
    for n, src in enumerate(page["images"]):
        ext = None
        if time.time() - started < IMAGE_BUDGET:
            try:
                data, itype, _, _ = fetch(src, IMAGE_LIMIT, "image/avif,image/webp,image/png,image/jpeg,image/gif;q=0.9")
                ext = IMAGE_TYPES.get(itype)
                if ext:
                    with open(os.path.join(folder, f"{n}.{ext}"), "wb") as f:
                        f.write(data)
            except Exception:     # noqa: BLE001 - a missing picture never stops the article being saved
                ext = None
        kinds.append(ext)
    snap = json.dumps({"html": page["html"], "text": page["text"][:200000], "words": page["words"], "images": kinds,
                       "saved": time.time(), "fetched_from": final})
    with _lock:
        con = _connect()
        try:
            con.execute("UPDATE items SET kind='article', snapshot=?, author=?, publisher=?, published_at=?, original_url=?, "
                        "title=CASE WHEN title=site AND ?<>'' THEN ? ELSE title END WHERE owner=? AND id=?",
                        (snap, page["author"], page["publisher"], page["published"], original, page["title"], page["title"], owner, row["id"]))
            con.commit()
        finally:
            con.close()
    got = sum(1 for k in kinds if k)
    return {"ok": True, "message": f"Offline copy saved: {page['words']} words, {got} picture(s), no adverts.",
            "google_news": _google_news(original)}


def article(owner, iid):
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            r = con.execute("SELECT * FROM items WHERE owner=? AND id=?", (owner, int(iid))).fetchone()
        finally:
            con.close()
    if not r:
        return {"ok": False, "message": "That item is not in your list."}
    try:
        snap = json.loads(r["snapshot"]) if r["snapshot"] else None
    except ValueError:
        snap = None
    out = _item(r)
    out.update({"ok": True, "original_url": r["original_url"] or r["url"], "published": r["published_at"] or "",
                "summary": r["summary"] or "", "summary_model": r["summary_model"] or "", "summary_at": r["summary_at"]})
    if snap:
        out.update({"html": snap.get("html", ""), "words": snap.get("words", 0), "saved": snap.get("saved"),
                    "images": [bool(k) for k in snap.get("images", [])]})
    return out


def image(owner, iid, n):
    """(bytes, content type) of picture n of an article the owner saved, or None."""
    a = article(owner, iid)
    try:
        n = int(n)
    except (TypeError, ValueError):
        return None
    if not a.get("ok") or not a.get("html"):
        return None
    for ext, ctype in ((v, k) for k, v in IMAGE_TYPES.items()):
        p = os.path.join(files_dir(a["id"]), f"{n}.{ext}")
        if os.path.isfile(p):
            with open(p, "rb") as f:
                return f.read(), ctype
    return None


# ---------------- phone and tablet tokens ----------------
# An iPhone Shortcut cannot sign in, so it sends a personal token instead. Only a hash of each token is kept; the token
# itself is shown once. Each token saves into one account only and can be revoked at any time.
CLIP_PER_MINUTE = 30
MAX_TOKENS = 10
_recent = {}


def _hash(tok):
    return hashlib.sha256(str(tok).encode()).hexdigest()


SCOPES = ("add", "sync")          # add: a Shortcut that only adds links; sync: the DeezAI app, which also reads the list
SYNC_PER_MINUTE = 600             # the app downloads pictures and PDFs, so it may ask more often


def new_token(owner, label, scope="add"):
    owner, label = _owner(owner), _clean(label, 40) or "My phone"
    scope = scope if scope in SCOPES else "add"
    tok = "dz_" + secrets.token_urlsafe(24)
    with _lock:
        con = _connect()
        try:
            if con.execute("SELECT COUNT(*) AS n FROM tokens WHERE owner=?", (owner,)).fetchone()["n"] >= MAX_TOKENS:
                return {"ok": False, "message": f"You already have {MAX_TOKENS} phone tokens. Revoke one you no longer use."}
            con.execute("INSERT INTO tokens (owner, label, hash, created, scope) VALUES (?,?,?,?,?)", (owner, label, _hash(tok), time.time(), scope))
            con.commit()
        finally:
            con.close()
    return {"ok": True, "token": tok, "label": label, "scope": scope, "message": "Copy it now: it is shown only once."}


def tokens(owner):
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            return [dict(r) for r in con.execute("SELECT id, label, created, last_used, scope FROM tokens WHERE owner=? ORDER BY created", (owner,))]
        finally:
            con.close()


def revoke_token(owner, tid):
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            n = con.execute("DELETE FROM tokens WHERE owner=? AND id=?", (owner, int(tid))).rowcount
            con.commit()
        finally:
            con.close()
    return {"ok": bool(n), "message": "Revoked: that phone can no longer save here." if n else "No such token."}


def token_owner(tok, need="add"):
    """The account a token belongs to, or None (unknown, or not allowed to do this). False when used too often."""
    tok = str(tok or "").strip()
    if not tok.startswith("dz_") or len(tok) > 80:
        return None
    h, now = _hash(tok), time.time()
    with _lock:
        con = _connect()
        try:
            r = con.execute("SELECT id, owner, scope FROM tokens WHERE hash=?", (h,)).fetchone()
            if not r or (need == "sync" and r["scope"] != "sync"):
                return None
            limit = SYNC_PER_MINUTE if r["scope"] == "sync" else CLIP_PER_MINUTE
            seen = [t for t in _recent.get(h, []) if now - t < 60]
            if len(seen) >= limit:
                _recent[h] = seen
                return False
            _recent[h] = seen + [now]
            con.execute("UPDATE tokens SET last_used=? WHERE id=?", (now, r["id"]))
            con.commit()
            return r["owner"]
        finally:
            con.close()


def slat_by_name(owner, name):
    """A slat's id from its name (a Shortcut can ask which slat by name), or None for Unsorted."""
    name = _clean(name, 40).lower()
    if not name:
        return None
    o = overview(owner)
    return next((s["id"] for s in o["slats"] if s["name"].lower() == name), None)


# ---------------- manuals (PDF files) ----------------

def _pdf_read(data):
    """(title, pages, text) from a PDF, or ("", 0, "") if pypdf is not installed or the file can't be read.
    Only the words are read: nothing in the PDF is run."""
    try:
        import io
        from pypdf import PdfReader
    except ImportError:
        return "", 0, ""
    try:
        r = PdfReader(io.BytesIO(data))
        title = ""
        try:
            title = str((r.metadata or {}).get("/Title") or "")
        except Exception:      # noqa: BLE001 - broken metadata is common in manuals
            title = ""
        words = []
        for page in r.pages[:PDF_PAGES_READ]:
            try:
                words.append(page.extract_text() or "")
            except Exception:  # noqa: BLE001 - one unreadable page never stops the rest
                continue
            if sum(len(w) for w in words) > 200000:
                break
        return " ".join(title.split())[:300], len(r.pages), " ".join(" ".join(words).split())[:200000]
    except Exception:          # noqa: BLE001 - a damaged PDF is still kept, just not searchable
        return "", 0, ""


def _store_pdf(owner, iid, data, source_url=""):
    if len(data) > PDF_LIMIT:
        return {"ok": False, "message": "That PDF is too large (50 MB at most)."}
    if data[:5] != b"%PDF-":
        return {"ok": False, "message": "That file is not a PDF."}
    title, pages, text = _pdf_read(data)
    folder = files_dir(iid)
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "manual.pdf"), "wb") as f:
        f.write(data)
    snap = json.dumps({"text": text, "pages": pages, "bytes": len(data), "saved": time.time(), "fetched_from": source_url})
    with _lock:
        con = _connect()
        try:
            con.execute("UPDATE items SET kind='pdf', snapshot=?, title=CASE WHEN (title=site OR title LIKE '%.pdf') AND ?<>'' THEN ? ELSE title END "
                        "WHERE owner=? AND id=?", (snap, title, title, _owner(owner), iid))
            con.commit()
        finally:
            con.close()
    searchable = "searchable" if text else "kept (install pypdf to search its words)" if not pages else "kept (no text to search: it may be scanned pictures)"
    return {"ok": True, "id": iid, "message": f"PDF saved: {pages or 'unknown number of'} pages, {searchable}."}


def add_pdf(owner, data, filename="", title="", category=None, source="upload"):
    """Keep an uploaded PDF (a manual or instructions). Same file twice: no copy, it moves back to the top."""
    owner = _owner(owner)
    if not data or data[:5] != b"%PDF-":
        return {"ok": False, "message": "That file is not a PDF."}
    if len(data) > PDF_LIMIT:
        return {"ok": False, "message": "That PDF is too large (50 MB at most)."}
    digest = hashlib.sha256(data).hexdigest()
    name = os.path.basename(str(filename or ""))[:200] or "manual.pdf"
    r = _add_raw(owner, f"deezai:pdf/{digest}", _clean(title, 300) or name, category, source, site="PDF file", default_slat="Manuals")
    if not r["ok"]:
        return r
    s = _store_pdf(owner, r["id"], data)
    s["again"] = r["again"]
    return s


def _add_raw(owner, key, title, category, source, site, default_slat=None):
    """Add an item whose address is DeezAI's own (an uploaded file), not a web link."""
    source = source if source in ("upload", "phone-ios", "phone-android", "import") else "upload"
    with _lock:
        con = _connect()
        try:
            _ensure_slats(con, owner)
            cid = _cat_ok(con, owner, category)
            if not cid and default_slat:
                r = con.execute("SELECT id FROM categories WHERE owner=? AND name=? AND parent_id IS NULL", (owner, default_slat)).fetchone()
                cid = r["id"] if r else None
            cid = cid or _unsorted_id(con, owner)
            old = con.execute("SELECT id FROM items WHERE owner=? AND url=?", (owner, key)).fetchone()
            if old:
                con.execute("UPDATE items SET added_at=?, status='unread', removed_at=NULL, category_id=? WHERE id=?", (time.time(), cid, old["id"]))
                iid, again = old["id"], True
            else:
                cur = con.execute("INSERT INTO items (owner, url, title, site, added_at, source, category_id, kind) VALUES (?,?,?,?,?,?,?,'pdf')",
                                  (owner, key, title, site, time.time(), source, cid))
                iid, again = cur.lastrowid, False
            con.commit()
        finally:
            con.close()
    return {"ok": True, "id": iid, "again": again}


def pdf_file(owner, iid):
    """Path of a PDF the owner saved, or None."""
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            r = con.execute("SELECT id, kind FROM items WHERE owner=? AND id=?", (owner, int(iid))).fetchone()
        finally:
            con.close()
    if not r or r["kind"] != "pdf":
        return None
    p = os.path.join(files_dir(r["id"]), "manual.pdf")
    return p if os.path.isfile(p) else None


# ---------------- the phone app: changes since the last sync ----------------
SYNC_FIELDS = ("id", "title", "site", "kind", "category", "status", "added", "author", "publisher", "note", "tags",
               "has_copy", "pages", "has_summary", "excerpt")


def sync_list(owner, since=0.0):
    """Everything the app needs to catch up: all slats (a handful), items changed after `since` (including removed
    ones, so the phone can drop them), ids deleted after `since`, and `now` to send as `since` next time."""
    owner = _owner(owner)
    try:
        since = float(since or 0)
    except (TypeError, ValueError):
        since = 0.0
    with _lock:
        con = _connect()
        try:
            _ensure_slats(con, owner)
            _empty_bin(con, owner)
            con.commit()
            now = con.execute("SELECT (julianday('now') - 2440587.5) * 86400.0 AS t").fetchone()["t"]
            slats = [dict(r) for r in con.execute("SELECT id, name, parent_id, position, colour, sort FROM categories WHERE owner=? ORDER BY position, id", (owner,))]
            rows = con.execute("SELECT * FROM items WHERE owner=? AND updated_at > ? ORDER BY updated_at", (owner, since)).fetchall()
            gone = [r["id"] for r in con.execute("SELECT DISTINCT id FROM deleted WHERE owner=? AND at > ?", (owner, since))]
        finally:
            con.close()
    items = []
    for r in rows:
        i = _item(r)
        d = {k: i[k] for k in SYNC_FIELDS}
        d.update({"original_url": r["original_url"] or (r["url"] if not r["url"].startswith("deezai:") else ""),
                  "published": r["published_at"] or "", "updated": r["updated_at"]})
        items.append(d)
    return {"ok": True, "now": now, "slats": slats, "items": items, "deleted": gone}


# ---------------- helper summaries ----------------
SUMMARY_SYSTEM = ("You summarise a saved article or manual for its owner. British English. Only facts that are in the text; "
                  "never guess or add opinions. If something isn't stated, say 'not stated'.")


def _summary_prompt(title, text):
    # paragraphs are numbered so each point can say where it came from; long texts keep their start and end
    paras = [p.strip() for p in text.replace("\r", "").split("\n") if p.strip()] or [text]
    if len(paras) == 1 and len(text) > 600:                 # saved text is one long run: cut it into ~500-character pieces
        paras = [text[i:i + 500] for i in range(0, len(text), 500)]
    numbered = [f"[{n + 1}] {p}" for n, p in enumerate(paras)]
    body = "\n".join(numbered)
    if len(body) > 12000:
        head, tail = [], []
        for p in numbered:
            if sum(len(x) for x in head) > 8000:
                break
            head.append(p)
        for p in reversed(numbered):
            if sum(len(x) for x in tail) > 3000:
                break
            tail.insert(0, p)
        body = "\n".join(head) + "\n[...]\n" + "\n".join(tail)
    return (f"Title: {title}\n\nText (paragraphs numbered):\n{body}\n\n"
            "Write 3 to 5 bullet points with the key facts, keeping every date, number and name exactly as written. "
            "End each bullet with the paragraph number it came from, like [3]. No introduction, no conclusion.")


def summarise(owner, iid, ask=None):
    """Ask the helper (the free local model by default) for a short summary of the saved copy, never the live page.
    The helper's own rules apply: a cloud AI only with your own key, Online lookups on and your agreement."""
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            r = con.execute("SELECT id, title, snapshot FROM items WHERE owner=? AND id=?", (owner, int(iid))).fetchone()
        finally:
            con.close()
    if not r:
        return {"ok": False, "message": "That item is not in your list."}
    try:
        text = (json.loads(r["snapshot"]).get("text") or "") if r["snapshot"] else ""
    except ValueError:
        text = ""
    if len(text.split()) < 40:
        return {"ok": False, "message": "There is no saved copy to summarise. Save an offline copy (or a PDF with text) first."}
    if ask is None:
        from . import brains
        ask = brains.ask
    try:
        answer, who, note = ask(_summary_prompt(r["title"], text), SUMMARY_SYSTEM, page="/reading")
    except Exception as e:      # noqa: BLE001 - any helper failure becomes a plain message
        return {"ok": False, "message": f"The helper could not answer ({type(e).__name__})."}
    if not answer:
        why = (note or "").replace("Built-in answer instead.", "").strip().rstrip(".;: ")
        return {"ok": False, "message": "The helper isn't set up to write summaries" + (f" ({why})" if why else "") +
                ". Set up the free helper in Helper's brain on the dashboard.", "setup": "/#brain"}
    summary, now = str(answer).strip()[:4000], time.time()
    with _lock:
        con = _connect()
        try:
            con.execute("UPDATE items SET summary=?, summary_model=?, summary_at=? WHERE owner=? AND id=?", (summary, str(who)[:80], now, owner, r["id"]))
            con.commit()
        finally:
            con.close()
    return {"ok": True, "summary": summary, "model": str(who)[:80], "at": now}


# ---------------- import and export ----------------
IMPORT_LIMIT = 5000                   # links in one bookmarks file
EXPORT_FIELDS = ("url", "title", "site", "added_at", "source", "kind", "note", "tags", "status", "read_at", "snapshot", "author",
                 "publisher", "published_at", "original_url", "archive_url", "summary", "summary_model", "summary_at")


def import_bookmarks(owner, page_html):
    """Bookmarks exported from Chrome (or Edge, Firefox): the 'Netscape bookmark' HTML file. Every http/https link goes into
    Unsorted with its folder as a tag, so you can search by folder and drag them into slats. Nothing is fetched."""
    from html.parser import HTMLParser
    owner = _owner(owner)

    class P(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.folders, self.pending, self.links, self.a, self.h3 = [], None, [], None, None

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "h3":
                self.h3 = ""
            elif tag == "dl":
                self.folders.append(self.pending or "")
                self.pending = None
            elif tag == "a" and a.get("href"):
                self.a = {"url": a.get("href"), "title": "", "added": a.get("add_date"), "folder": next((f for f in reversed(self.folders) if f), "")}

        def handle_endtag(self, tag):
            if tag == "h3":
                self.pending, self.h3 = (self.h3 or "").strip(), None
            elif tag == "dl" and self.folders:
                self.folders.pop()
            elif tag == "a" and self.a:
                self.links.append(self.a)
                self.a = None

        def handle_data(self, d):
            if self.h3 is not None:
                self.h3 += d
            elif self.a is not None:
                self.a["title"] += d
    p = P()
    try:
        p.feed(str(page_html or ""))
    except Exception:      # noqa: BLE001 - a damaged file still gives what was read before the damage
        pass
    if not p.links:
        return {"ok": False, "message": "No bookmarks found. In Chrome: Bookmarks manager › ⋮ › Export bookmarks, then upload that file."}
    added = again = skipped = 0
    folders = {}
    for b in p.links[:IMPORT_LIMIT]:
        url, err = check_url(b["url"])
        if err:
            skipped += 1
            continue
        r = add(owner, url, b["title"], "", None, "import")
        if not r.get("ok"):
            skipped += 1
            continue
        again += r["again"]
        added += not r["again"]
        tag = _clean(b["folder"], 30).lower()
        if tag and tag not in ("bookmarks bar", "bookmarks", "other bookmarks", "mobile bookmarks"):
            edit(owner, r["id"], tags=[tag])
            folders[tag] = folders.get(tag, 0) + 1
        if str(b.get("added") or "").isdigit():                 # keep when it was bookmarked, so 'newest' stays true
            with _lock:
                con = _connect()
                try:
                    con.execute("UPDATE items SET added_at=? WHERE owner=? AND id=? AND source='import'", (float(b["added"]), owner, r["id"]))
                    con.commit()
                finally:
                    con.close()
    msg = f"Imported {added} bookmark(s) into Unsorted" + (f", {again} already there" if again else "") + (f", {skipped} skipped (not web links)" if skipped else "") + "."
    if folders:
        msg += " Their Chrome folders are tags: search for one, tick them and use Move to."
    return {"ok": True, "added": added, "again": again, "skipped": skipped, "folders": folders, "message": msg}


def _rows(owner):
    with _lock:
        con = _connect()
        try:
            slats = [dict(r) for r in con.execute("SELECT id, name, parent_id, position, colour, sort FROM categories WHERE owner=? ORDER BY position", (owner,))]
            items = [dict(r) for r in con.execute("SELECT * FROM items WHERE owner=? ORDER BY added_at", (owner,))]
        finally:
            con.close()
    return slats, items


def export_zip(owner=None):
    """A ZIP of one account's reading list (or every account's, for a backup): reading.json plus the saved pictures and
    PDFs. Phone tokens are never included."""
    import io
    import zipfile
    owners = [_owner(owner)] if owner is not None else _all_owners()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        data = {"format": "deezai-reading-list", "version": 1, "exported": time.time(), "accounts": {}}
        for o in owners:
            slats, items = _rows(o)
            names = {s["id"]: s["name"] for s in slats}
            out = []
            for it in items:
                d = {k: it.get(k) for k in EXPORT_FIELDS}
                d["slat"] = names.get(it["category_id"], UNSORTED)
                d["files"] = []
                folder = files_dir(it["id"])
                if os.path.isdir(folder):
                    for f in sorted(os.listdir(folder)):
                        arc = f"files/{o}/{it['id']}/{f}"
                        z.write(os.path.join(folder, f), arcname=arc)
                        d["files"].append(arc)
                out.append(d)
            data["accounts"][o] = {"slats": [{k: s[k] for k in ("name", "position", "colour", "sort")} for s in slats if s["parent_id"] is None], "items": out}
        z.writestr("reading.json", json.dumps(data, indent=1))
        z.writestr("README.txt", "DeezAI reading list export.\nreading.json has your slats and items (notes, statuses, summaries, references);\n"
                                 "files/ has the saved pictures and PDFs. Import it on the Reading list page. Phone tokens are not included.\n")
    return buf.getvalue()


def _all_owners():
    with _lock:
        con = _connect()
        try:
            return [r["owner"] for r in con.execute("SELECT DISTINCT owner FROM categories UNION SELECT DISTINCT owner FROM items")]
        finally:
            con.close()


def import_zip(owner, data):
    """Bring a DeezAI reading-list export into this account. Items already here (same address) are left as they are, so
    nothing newer is overwritten; new ones keep their slat (by name, else Unsorted), notes, status, summaries and files."""
    import io
    import zipfile
    owner = _owner(owner)
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        meta = json.loads(z.read("reading.json"))
    except (zipfile.BadZipFile, KeyError, ValueError):
        return {"ok": False, "message": "That isn't a DeezAI reading-list export (no reading.json inside)."}
    if meta.get("format") != "deezai-reading-list":
        return {"ok": False, "message": "That isn't a DeezAI reading-list export."}
    accounts = meta.get("accounts") or {}
    src = accounts.get(owner) or (next(iter(accounts.values())) if len(accounts) == 1 else None)
    if src is None:
        return {"ok": False, "message": "That export has several accounts and none with your name. Export from your own account."}
    overview(owner)                                            # makes the starting slats if this account has none yet
    added = kept = 0
    for it in src.get("items", [])[:IMPORT_LIMIT * 4]:
        url = str(it.get("url") or "")
        if not (url.startswith(("http://", "https://")) or url.startswith("deezai:pdf/")):
            continue
        with _lock:
            con = _connect()
            try:
                if con.execute("SELECT 1 FROM items WHERE owner=? AND url=?", (owner, url)).fetchone():
                    kept += 1
                    continue
                cat = con.execute("SELECT id FROM categories WHERE owner=? AND lower(name)=lower(?) AND parent_id IS NULL", (owner, str(it.get("slat") or ""))).fetchone()
                cid = cat["id"] if cat else _unsorted_id(con, owner)
                vals = {k: it.get(k) for k in EXPORT_FIELDS}
                vals["status"] = vals["status"] if vals["status"] in STATUSES else "unread"
                vals["kind"] = vals["kind"] if vals["kind"] in ("article", "pdf", "link-only") else "link-only"
                vals["title"] = _clean(vals["title"], 300) or site_of(url) or url[:300]
                vals["site"] = _clean(vals["site"], 120)
                vals["added_at"] = float(vals["added_at"] or time.time())
                vals["source"] = "import"
                vals["note"] = str(vals["note"] or "")[:2000]
                vals["tags"] = str(vals["tags"] or "")[:300]
                cols = list(vals) + ["owner", "category_id"]
                cur = con.execute(f"INSERT INTO items ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",   # nosec B608 - fixed column names
                                  [vals[k] for k in EXPORT_FIELDS] + [owner, cid])
                iid = cur.lastrowid
                con.commit()
            finally:
                con.close()
        for arc in it.get("files") or []:
            name = os.path.basename(str(arc))
            if not re.fullmatch(r"(manual\.pdf|\d+\.(jpg|png|gif|webp|avif))", name):     # only the file names DeezAI itself writes
                continue
            try:
                blob = z.read(arc)
            except KeyError:
                continue
            os.makedirs(files_dir(iid), exist_ok=True)
            with open(os.path.join(files_dir(iid), name), "wb") as f:
                f.write(blob)
        added += 1
    return {"ok": True, "added": added, "kept": kept, "message": f"Imported {added} item(s)" + (f"; {kept} were already in your list and were left as they are" if kept else "") + "."}


def book_html(owner, slat_id):
    """One slat as a single readable HTML page: the saved articles with their pictures inside, no scripts, for keeping,
    printing or reading anywhere."""
    import base64
    import html as h
    owner = _owner(owner)
    o = overview(owner)
    s = next((x for x in o["slats"] if x["id"] == int(slat_id)), None)
    if not s:
        return None
    parts = []
    for i in sorted((x for x in o["items"] if x["category"] == s["id"]), key=lambda x: -x["added"]):
        a = article(owner, i["id"])
        body = a.get("html") or ""
        for n, ok in enumerate(a.get("images") or []):
            got = image(owner, i["id"], n) if ok else None
            src = f'data:{got[1]};base64,{base64.b64encode(got[0]).decode()}' if got else ""
            body = body.replace(f'<img data-dz="{n}"', f'<img src="{src}"' if src else "<img")
        if not body:
            body = f'<p><a href="{h.escape(a.get("original_url", ""))}">{h.escape(a.get("original_url", ""))}</a> (link only, or a PDF kept separately)</p>'
        parts.append(f'<article><h2>{h.escape(i["title"])}</h2><p class="m">{h.escape(i["publisher"] or i["site"])}'
                     f'{" · " + h.escape(i["author"]) if i["author"] else ""} · <a href="{h.escape(a.get("original_url", ""))}">original</a></p>{body}</article>')
    return ('<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'">'
            f'<title>{h.escape(s["name"])} · DeezAI reading list</title><style>body{{max-width:760px;margin:0 auto;padding:24px;font:18px/1.65 Georgia,serif}}'
            'article{border-top:1px solid #ccc;padding-top:18px;margin-top:28px}img{max-width:100%;height:auto}.m{font:14px sans-serif;color:#555}</style></head>'
            f'<body><h1>{h.escape(s["name"])}</h1><p class="m">{len(parts)} item(s) from your DeezAI reading list. Private: don\'t share or publish.</p>'
            + "".join(parts) + "</body></html>")


# ---------------- the weekly news sift (optional; no notifications of any kind) ----------------
FEED_LIMIT = 2 * 1024 * 1024
PER_FEED, PER_WEEK = 20, 200
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def rss_settings(owner, enabled=None, day=None, hour=None):
    """Off unless the person turns it on. Default: Sunday 07:00 (local time on the DeezAI computer)."""
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            con.execute("INSERT OR IGNORE INTO rss_settings (owner) VALUES (?)", (owner,))
            if enabled is not None:
                con.execute("UPDATE rss_settings SET enabled=? WHERE owner=?", (1 if enabled else 0, owner))
                # turning it on waits for the next chosen day and time (use Collect now for a dump straight away)
                con.execute("UPDATE rss_settings SET last_dump=? WHERE owner=? AND last_dump IS NULL", (time.time(), owner))
            if day is not None and str(day).isdigit() and 0 <= int(day) <= 6:
                con.execute("UPDATE rss_settings SET day=? WHERE owner=?", (int(day), owner))
            if hour is not None and str(hour).isdigit() and 0 <= int(hour) <= 23:
                con.execute("UPDATE rss_settings SET hour=? WHERE owner=?", (int(hour), owner))
            con.commit()
            r = dict(con.execute("SELECT enabled, day, hour, last_dump FROM rss_settings WHERE owner=?", (owner,)).fetchone())
            r["feeds"] = [dict(x) for x in con.execute("SELECT id, url, title, folder, last_fetch, last_error FROM feeds WHERE owner=? ORDER BY folder, title", (owner,))]
        finally:
            con.close()
    r["enabled"] = bool(r["enabled"])
    r["next"] = _next_due(r)
    return r


def _last_slot(st, now):
    """The most recent scheduled collection time at or before now (the chosen weekday and hour, local time)."""
    lt = time.localtime(now)
    back = (lt.tm_wday - st["day"]) % 7
    slot = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday - back, st["hour"], 0, 0, 0, 0, -1))
    return slot - 7 * 86400 if slot > now else slot


def _next_due(st, now=None):
    """When the next weekly collection is due. A slot missed while the computer was off is due straight away."""
    now = now or time.time()
    last = _last_slot(st, now)
    return last if (st.get("last_dump") or 0) < last else last + 7 * 86400


def due_owners(now=None):
    """Accounts whose weekly collection is due (including a missed one while the computer was off)."""
    now = now or time.time()
    with _lock:
        con = _connect()
        try:
            rows = [dict(r) for r in con.execute("SELECT owner, enabled, day, hour, last_dump FROM rss_settings WHERE enabled=1")]
        finally:
            con.close()
    return [r["owner"] for r in rows if _next_due(r, now) <= now]


def add_feed(owner, url, title="", folder=""):
    owner = _owner(owner)
    url, err = check_url(url)
    if err:
        return {"ok": False, "message": err}
    with _lock:
        con = _connect()
        try:
            if con.execute("SELECT COUNT(*) AS n FROM feeds WHERE owner=?", (owner,)).fetchone()["n"] >= 200:
                return {"ok": False, "message": "200 feeds at most."}
            cur = con.execute("INSERT OR IGNORE INTO feeds (owner, url, title, folder, added) VALUES (?,?,?,?,?)",
                              (owner, url, _clean(title, 120) or site_of(url), _clean(folder, 40), time.time()))
            con.commit()
        finally:
            con.close()
    return {"ok": True, "message": "Feed added." if cur.rowcount else "That feed is already in your list."}


def remove_feed(owner, fid):
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            n = con.execute("DELETE FROM feeds WHERE owner=? AND id=?", (owner, int(fid))).rowcount
            con.commit()
        finally:
            con.close()
    return {"ok": bool(n)}


def _xml(raw):
    """Parse feed or OPML XML safely: anything with a DOCTYPE or ENTITY declaration is refused (no entity expansion)."""
    import xml.etree.ElementTree as ET   # nosec B405 - declarations are refused before parsing
    head = raw[:4096] if isinstance(raw, bytes) else raw[:4096].encode("utf-8", "replace")
    if b"<!DOCTYPE" in head.upper() or b"<!ENTITY" in (raw if isinstance(raw, bytes) else raw.encode("utf-8", "replace")).upper():
        raise ValueError("refused: DOCTYPE or ENTITY in XML")
    return ET.fromstring(raw)            # nosec B314 - see above


def _local(tag):
    return tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def import_opml(owner, raw):
    """Feeds from an OPML file (Inoreader: Preferences › Import/Export › Export OPML). Folders are kept with each feed."""
    try:
        root = _xml(raw)
    except Exception:      # noqa: BLE001 - any bad file gets the same plain answer
        return {"ok": False, "message": "That isn't an OPML file DeezAI can read."}
    added = 0

    def walk(node, folder):
        nonlocal added
        for o in node:
            if _local(o.tag) != "outline":
                continue
            x = o.get("xmlUrl") or o.get("xmlurl")
            if x:
                added += add_feed(owner, x, o.get("title") or o.get("text") or "", folder).get("message") == "Feed added."
            walk(o, o.get("title") or o.get("text") or folder if not x else folder)
    walk(root.find("body") if root.find("body") is not None else root, "")
    return {"ok": added > 0, "added": added, "message": f"Added {added} feed(s)." if added else "No new feeds found in that file."}


def parse_feed(raw):
    """(title, [ {title, link, published, snippet} ]) from RSS 2.0, RSS 1.0 or Atom."""
    import html as h
    root = _xml(raw)
    items, title = [], ""
    for el in root.iter():
        t = _local(el.tag)
        if t == "title" and not title:
            title = (el.text or "").strip()
        if t not in ("item", "entry"):
            continue
        d = {"title": "", "link": "", "published": "", "snippet": ""}
        for c in el:
            ct = _local(c.tag)
            if ct == "title":
                d["title"] = " ".join((c.text or "").split())
            elif ct == "link":
                href = c.get("href")
                if href and c.get("rel", "alternate") == "alternate":
                    d["link"] = href
                elif not href and c.text:
                    d["link"] = c.text.strip()
            elif ct in ("pubdate", "published", "updated", "date") and not d["published"]:
                d["published"] = (c.text or "").strip()[:40]
            elif ct in ("description", "summary", "content") and not d["snippet"]:
                txt = re.sub(r"<[^>]+>", " ", h.unescape(c.text or ""))
                d["snippet"] = " ".join(txt.split())[:240]
            elif ct == "guid" and not d["link"] and (c.text or "").startswith("http"):
                d["link"] = c.text.strip()
        if d["link"].startswith(("http://", "https://")) and d["title"]:
            items.append(d)
    return " ".join(title.split())[:120], items


def _discover(page, base):
    m = re.search(r"""<link[^>]+type=["']application/(?:rss|atom)\+xml["'][^>]*>""", page, re.I)
    href = m and re.search(r"""href=["']([^"']+)""", m.group(0), re.I)
    from urllib.parse import urljoin
    return urljoin(base, href.group(1)) if href else None


def collect(owner, fetch=None):
    """This week's dump: once, only with Online lookups on. Unsifted items from last time are cleared first."""
    owner, fetch = _owner(owner), fetch or _fetch
    if not core.ONLINE:
        return {"ok": False, "message": "Switch Online lookups on to collect your feeds."}
    st = rss_settings(owner)
    with _lock:
        con = _connect()
        try:
            con.execute("DELETE FROM sift WHERE owner=? AND state='new'", (owner,))
            have = {r["url"] for r in con.execute("SELECT url FROM items WHERE owner=?", (owner,))}
            con.commit()
        finally:
            con.close()
    found, now = [], time.time()
    for f in st["feeds"]:
        url, err, title = f["url"], None, f["title"]
        try:
            raw, ctype, final, _ = fetch(url, FEED_LIMIT, "application/rss+xml, application/atom+xml, application/xml;q=0.9, text/xml;q=0.9, text/html;q=0.5")
            if ctype == "text/html" or raw.lstrip()[:15].lower().startswith((b"<!doctype html", b"<html")):
                found_url = _discover(raw.decode("utf-8", "replace"), final)
                if not found_url:
                    raise ValueError("no feed found on that page")
                raw, ctype, final, _ = fetch(found_url, FEED_LIMIT, "application/rss+xml, application/atom+xml, application/xml;q=0.9")
                url = found_url
            t, entries = parse_feed(raw)
            title = f["title"] if f["title"] and f["title"] != site_of(f["url"]) else (t or f["title"])
            for e in entries[:PER_FEED]:
                found.append(dict(e, feed=title, feed_id=f["id"]))
        except Exception as e:      # noqa: BLE001 - one broken feed never stops the others
            err = f"{type(e).__name__}: {e}"[:200]
        with _lock:
            con = _connect()
            try:
                con.execute("UPDATE feeds SET url=?, title=?, last_fetch=?, last_error=? WHERE id=?", (url, title, now, err, f["id"]))
                con.commit()
            finally:
                con.close()
    seen, keep = set(have), []
    for e in found:
        if e["link"] in seen:
            continue
        seen.add(e["link"])
        keep.append(e)
    keep = keep[:PER_WEEK]
    with _lock:
        con = _connect()
        try:
            for e in keep:
                con.execute("INSERT INTO sift (owner, feed_id, feed, title, link, published, snippet, dump_at) VALUES (?,?,?,?,?,?,?,?)",
                            (owner, e["feed_id"], e["feed"], e["title"][:300], e["link"][:MAX_URL], e["published"], e["snippet"], now))
            con.execute("UPDATE rss_settings SET last_dump=? WHERE owner=?", (now, owner))
            con.commit()
        finally:
            con.close()
    return {"ok": True, "count": len(keep), "message": f"This week's sift: {len(keep)} headline(s) from {len(st['feeds'])} feed(s)."}


def sift_list(owner):
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            return [dict(r) for r in con.execute("SELECT id, feed, title, link, published, snippet, dump_at FROM sift WHERE owner=? AND state='new' ORDER BY feed, id", (owner,))]
        finally:
            con.close()


def sift_count(owner):
    with _lock:
        con = _connect()
        try:
            return con.execute("SELECT COUNT(*) AS n FROM sift WHERE owner=? AND state='new'", (_owner(owner),)).fetchone()["n"]
        finally:
            con.close()


def sift_keep(owner, sid, category=None):
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            r = con.execute("SELECT id, title, link FROM sift WHERE owner=? AND id=? AND state='new'", (owner, int(sid))).fetchone()
        finally:
            con.close()
    if not r:
        return {"ok": False, "message": "That headline isn't in this week's sift any more."}
    a = add(owner, r["link"], r["title"], "", category, "rss")
    if a.get("ok"):
        with _lock:
            con = _connect()
            try:
                con.execute("UPDATE sift SET state='kept' WHERE id=?", (r["id"],))
                con.commit()
            finally:
                con.close()
    return a


def sift_skip(owner, ids=None):
    """Skip some headlines, or all that are left (ids=None)."""
    owner = _owner(owner)
    with _lock:
        con = _connect()
        try:
            if ids is None:
                n = con.execute("UPDATE sift SET state='skipped' WHERE owner=? AND state='new'", (owner,)).rowcount
            else:
                n = sum(con.execute("UPDATE sift SET state='skipped' WHERE owner=? AND id=? AND state='new'", (owner, i)).rowcount for i in _ids(ids))
            con.commit()
        finally:
            con.close()
    return {"ok": True, "skipped": n}
