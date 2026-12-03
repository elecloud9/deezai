# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deezai import analysis, datawatch  # noqa: E402


def _csv(n=300):
    r = random.Random(1)
    out = ["x,y,group,score"]
    for _ in range(n):
        g = r.choice("ABC")
        c = {"A": 0, "B": 5, "C": 10}[g]
        x, y = c + r.gauss(0, 1), c * 0.5 + r.gauss(0, 1)
        out.append(f"{x:.3f},{y:.3f},{g},{3 * x - 2 * y + r.gauss(0, .3):.3f}")
    return "\n".join(out)


def test_describe_types():
    d = analysis.describe("csv", _csv())
    assert d["count"] == 300 and d["types"] == {"x": "number", "y": "number", "group": "category", "score": "number"}


def test_kmeans_finds_three_groups():
    r = analysis.run({"set": "csv", "model": "kmeans", "features": ["x", "y"], "k": 3}, _csv())
    assert r["silhouette"] > 0.5 and sorted(c["size"] for c in r["clusters"])[0] > 60


def test_linear_and_tree():
    lin = analysis.run({"set": "csv", "model": "linear", "features": ["x", "y"], "target": "score"}, _csv())
    assert lin["test"]["r2"] > 0.95
    w = {c["column"]: c["per_unit"] for c in lin["weights"]}
    assert abs(w["x"] - 3) < 0.3 and abs(w["y"] + 2) < 0.3
    tree = analysis.run({"set": "csv", "model": "tree", "features": ["x", "y"], "target": "group", "depth": 3}, _csv())
    assert tree["accuracy"] > 0.9 and tree["rules"]


def test_bad_input_is_explained():
    try:
        analysis.run({"set": "csv", "model": "linear", "features": ["x"], "target": "group"}, _csv())
    except ValueError as e:
        assert "number" in str(e)
    else:
        raise AssertionError("expected a ValueError")


def test_folder_kinds_never_keep_names():
    assert datawatch.folder_kind(r"C:\Users\a\AppData\Local\Google\Chrome\User Data\Default\Cookies").startswith("Browser")
    assert datawatch.folder_kind("/home/a/.ssh/id_ed25519") == "SSH and cloud keys"
    assert datawatch.folder_kind("/home/a/Documents/cv.docx") == "Documents"


def test_cyberai_catalogue_is_complete():
    from deezai import cyberai
    c = cyberai.catalogue()
    assert c["tools"] and c["law"]
    for t in c["tools"]:
        assert t["cat"] in c["cats"] and t["lawful"] and (t["url"].startswith("https://") or t["url"].startswith("/"))
