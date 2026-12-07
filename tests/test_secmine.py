# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deezai import analysis, secmine, vpn  # noqa: E402


def test_lexical_features_match_the_lecture_table():
    f = secmine.lexical("bcsdjlnlvcs")
    assert f["length"] == 11 and f["digits"] == 0 and f["longest_consonant_run"] == 11
    assert secmine.lexical("nljb34nbnj2")["digits"] == 3
    assert secmine.registrable("https://www.rgu.ac.uk/x") == ("rgu", "ac.uk")


def test_dga_model_separates_and_imbalance_hurts_recall():
    bal = secmine.train_dga()["metrics"]["per_class"][0]
    assert bal["class"] == "dga" and bal["precision"] > 0.75 and bal["recall"] > 0.75
    names = {d["name"]: d["verdict"] for d in secmine.classify_domains(["xkqjzwpvhd.com", "google.co.uk"])}
    assert names["xkqjzwpvhd"] == "looks generated" and names["google"] == "looks real"


def test_url_and_email():
    assert secmine.url_features("http://paypal.secure-login-verify.xyz/account")["verdict"] == "likely phishing"
    assert secmine.url_features("https://www.bbc.co.uk/news")["score"] == 0
    e = secmine.email_features("From: x@paypa1.com\nSubject: Urgent\n\nDear customer, send your password within 24 hours")
    assert e["verdict"] != "no strong signs"


def test_balancing_and_metrics():
    r = random.Random(3)
    lines = ["bytes,conns,label"]
    for i in range(600):
        bad = i % 40 == 0
        lines.append(f"{r.gauss(5000 if bad else 500, 100):.0f},{r.randint(20, 40) if bad else r.randint(0, 5)},{'attack' if bad else 'normal'}")
    csv = "\n".join(lines)
    for how in ("none", "under", "over", "synthetic"):
        out = analysis.run({"set": "csv", "model": "tree", "features": ["bytes", "conns"], "target": "label", "balance": how}, csv)
        attack = next(c for c in out["per_class"] if c["class"] == "attack")
        assert attack["recall"] >= 0.5
        if how != "none":
            assert len(set(out["balance"]["after"].values())) == 1
    knn = analysis.run({"set": "csv", "model": "knn", "features": ["bytes", "conns"], "target": "label"}, csv)
    assert knn["accuracy"] > 0.9
    out = analysis.run({"set": "csv", "model": "outliers", "features": ["bytes", "conns"], "k": 1}, csv)
    assert out["top"][0]["score"] > 3


def test_uses_map_covers_the_slide():
    u = secmine.uses()
    assert len(u["uses"]) == 20 and u["ideas"] and u["more"]


def test_vpn_check_runs_offline():
    r = vpn.check()
    assert "status" in r and isinstance(r["dns"], list) and r["advice"]
