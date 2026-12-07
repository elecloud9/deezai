# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Private notepad: notes kept in DeezAI's own data folder, readable only by this user, and encrypted
with AES-256-GCM when encrypted data mode is on (--encrypt-data). Nothing leaves this computer.
"""
import os
import platform
import secrets
import shutil
import subprocess
import tempfile
import time

from . import core

MAX_NOTE = 200_000          # characters per note
MAX_NOTES = 300
MAX_TITLE = 120
_last_copy = None


def _path():
    core.private_dir(core.LOG_DIR)
    return os.path.join(core.LOG_DIR, "notes.json")


def load():
    d = core._jload(_path(), {"notes": []})
    return d if isinstance(d, dict) and isinstance(d.get("notes"), list) else {"notes": []}


def listing():
    d = load()
    return {"notes": sorted(d["notes"], key=lambda n: -n.get("updated", 0)), "encrypted": bool(core.CIPHER),
            "limits": {"note": MAX_NOTE, "notes": MAX_NOTES}}


def save(note_id, title, text):
    title = str(title or "").strip()[:MAX_TITLE] or "Untitled"
    text = str(text or "")
    if len(text) > MAX_NOTE:
        return {"ok": False, "error": f"A note can hold up to {MAX_NOTE:,} characters."}
    d = load()
    note = next((n for n in d["notes"] if n.get("id") == note_id), None) if note_id else None
    if note is None:
        if len(d["notes"]) >= MAX_NOTES:
            return {"ok": False, "error": f"You have {MAX_NOTES} notes. Delete some first."}
        note = {"id": secrets.token_hex(8), "created": int(time.time())}
        d["notes"].append(note)
    note.update(title=title, text=text, updated=int(time.time()))
    core._jdump(_path(), d)
    return {"ok": True, "note": note}


def delete(note_id):
    d = load()
    before = len(d["notes"])
    d["notes"] = [n for n in d["notes"] if n.get("id") != note_id]
    core._jdump(_path(), d)
    return {"ok": len(d["notes"]) < before}


def open_in_system_editor(note_id):
    """Copy one note to a private temporary .txt file and open it in the computer's own text editor.
    The copy is plain text (so the editor can read it); it is removed the next time this runs."""
    note = next((n for n in load()["notes"] if n.get("id") == note_id), None)
    if not note:
        return {"ok": False, "error": "Note not found."}
    global _last_copy
    if _last_copy:
        shutil.rmtree(_last_copy, ignore_errors=True)          # remove the previous plain-text copy
    folder = tempfile.mkdtemp(prefix="deezai-note-")            # random name, private (0700), owned by this user
    _last_copy = folder
    safe = "".join(c for c in note["title"] if c.isalnum() or c in " -_")[:60].strip() or "note"
    path = os.path.join(folder, safe + ".txt")
    with core.private_open(path) as f:
        f.write(note["text"])
    s = platform.system()
    try:
        if s == "Windows":
            subprocess.Popen(["notepad.exe", path])
        elif s == "Darwin":
            subprocess.Popen(["open", "-t", path])
        else:
            opener = next((c for c in ("xed", "gnome-text-editor", "gedit", "kate", "mousepad", "xdg-open") if shutil.which(c)), None)
            if not opener:
                return {"ok": False, "error": "No text editor found."}
            subprocess.Popen([opener, path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        return {"ok": False, "error": e.strerror or "Could not open the editor."}
    return {"ok": True, "path": path, "note": "This copy is not encrypted. It is deleted the next time you open a note this way, or when your computer clears its temporary files."}
