# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Reading list: articles, recipes and manuals each person chose to keep, sorted into category slats.

Why it lives apart from the rest of DeezAI's data: a reading list is kept for months or years, so it is stored in the
person's own data folder (not the app folder or deezai_data/), where a new DeezAI build can never overwrite it. Every
item belongs to one signed-in account; nobody sees anyone else's list.

Saving an item is always the user's own choice for that one item (AGENTS.md section 2). Nothing here fetches a page:
this phase keeps the link, headline and the user's own notes only.
"""
import os
import shutil
import sqlite3
import sys
import threading
import time
from urllib.parse import urlparse

SCHEMA_VERSION = 1
MAX_URL = 2048
BIN_DAYS = 30
MIN_SLATS, MAX_SLATS = 6, 8
STATUSES = ("unread", "read", "kept", "removed")
SORTS = ("newest", "oldest", "unread", "site")
# the starting slats; people rename, recolour and reorder them
DEFAULT_SLATS = (("News", "#378ADD"), ("Law and policy", "#7F77DD"), ("Security", "#E24B4A"), ("Tech and AI", "#1D9E75"),
                 ("Recipes", "#EF9F27"), ("Manuals", "#888780"), ("Health", "#D4537E"), ("Unsorted", "#9AA6A5"))
UNSORTED = "Unsorted"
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


def _empty_bin(con, owner):
    con.execute("DELETE FROM items WHERE owner=? AND status='removed' AND removed_at < ?", (owner, time.time() - BIN_DAYS * 86400))


def _item(r):
    return {"id": r["id"], "url": r["url"], "title": r["title"], "site": r["site"], "added": r["added_at"], "source": r["source"],
            "kind": r["kind"], "category": r["category_id"], "note": r["note"], "tags": [t for t in r["tags"].split(",") if t],
            "status": r["status"], "read_at": r["read_at"], "removed_at": r["removed_at"], "has_summary": bool(r["summary"])}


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
            n = sum(con.execute("DELETE FROM items WHERE owner=? AND id=? AND status='removed'", (owner, i)).rowcount for i in _ids(ids))
            con.commit()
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
    return {"unread": o["unread"], "slats": [{"id": s["id"], "name": s["name"], "colour": s["colour"], "unread": s["unread"],
                                              "drops": newest.get(s["id"], [])[:4]} for s in top]}
