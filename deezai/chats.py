# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Saved helper conversations. Only saved when the person presses Save; kept with DeezAI's other data
(AES-256-GCM when encryption is on), never sent anywhere."""
import os
import secrets
import time

from . import core

MAX_CHATS = 200
MAX_MSGS = 400


def _path():
    return os.path.join(core.LOG_DIR, "helper_chats.json") if core.LOG_DIR else None


def _all():
    d = core._jload(_path(), []) if core.LOG_DIR else []
    return d if isinstance(d, list) else []


def _clean(msgs):
    out = []
    for m in (msgs if isinstance(msgs, list) else [])[:MAX_MSGS]:
        if isinstance(m, dict) and m.get("who") in ("me", "bot"):
            out.append({"who": m["who"], "text": str(m.get("text", ""))[:6000], "by": str(m.get("by", ""))[:80], "t": str(m.get("t", ""))[:20]})
    return out


def save(msgs, title="", cid=None):
    msgs = _clean(msgs)
    if not msgs:
        return {"ok": False, "message": "Nothing to save yet."}
    if not core.LOG_DIR:
        return {"ok": False, "message": "No data folder, so chats cannot be saved."}
    title = (str(title).strip() or next((m["text"] for m in msgs if m["who"] == "me"), "Chat"))[:80]
    chats = _all()
    now = time.strftime("%Y-%m-%d %H:%M")
    old = next((c for c in chats if c["id"] == cid), None) if cid else None
    if old:
        old.update(title=title, msgs=msgs, updated=now)
    else:
        cid = secrets.token_hex(6)
        chats.insert(0, {"id": cid, "title": title, "msgs": msgs, "saved": now, "updated": now})
    core._jdump(_path(), chats[:MAX_CHATS])
    return {"ok": True, "id": cid, "title": title}


def listing():
    return [{"id": c["id"], "title": c.get("title", ""), "saved": c.get("saved", ""), "updated": c.get("updated", ""),
             "count": len(c.get("msgs", []))} for c in _all()]


def get(cid):
    return next((c for c in _all() if c.get("id") == cid), None)


def delete(cid):
    chats = _all()
    keep = [c for c in chats if c.get("id") != cid]
    if len(keep) != len(chats):
        core._jdump(_path(), keep)
    return {"ok": len(keep) != len(chats)}
