# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
import os
import shutil
import sqlite3
import sys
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
    monkeypatch.setattr(rl, "SCHEMA_VERSION", 2)
    monkeypatch.setitem(rl.MIGRATIONS, 2, "ALTER TABLE items ADD COLUMN extra TEXT;")
    assert rl.overview("alex")["items"][0]["title"] == "Old"
    assert os.path.exists(rl.db_path() + ".bak-v1")
    monkeypatch.setattr(rl, "SCHEMA_VERSION", 1)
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
