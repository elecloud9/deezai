# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""#100: the Index's Charts and plots section: data-mining chart guides with security examples."""
import ast
import pathlib
import re

from deezai import chartguides, infoindex

PAGE = (pathlib.Path(__file__).resolve().parent.parent / "deezai" / "web" / "index.html").read_text(encoding="utf-8")


def test_a_seventh_wheel_section_for_charts():
    assert "{id: 'charts',   name: 'Charts and plots'" in PAGE and "pick: es => es.filter(e => e.kind === 'chart')" in PAGE
    assert "function chartBox(e)" in PAGE and "function drawChart(s)" in PAGE


def test_every_chart_kind_has_a_full_guide():
    kinds = {g["draw"]["type"] for g in chartguides.GUIDES}
    assert kinds == {"bar", "line", "scatter", "hist", "box", "heat", "pie", "network"}
    for g in chartguides.GUIDES:
        assert all(g[k] for k in ("what", "use", "read", "mislead", "python", "excel", "deezai")), g["term"]
        assert f"s.type === '{g['draw']['type']}'" in PAGE                     # the page can draw it


def test_python_snippets_parse_save_a_file_and_use_made_up_data():
    for g in chartguides.GUIDES:
        ast.parse(g["python"], g["term"])
        assert "plt.savefig(" in g["python"] or "fig.savefig(" in g["python"]   # a file, so it works without a screen
        for ip in re.findall(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", g["python"] + repr(g["draw"])):
            assert ip.startswith(("192.168.56.", "203.0.113.")), ip


def test_charts_are_in_the_index_even_while_the_lab_is_locked():
    for lab in (False, True):
        charts = [e for e in infoindex.build(lab=lab)["az"] if e["kind"] == "chart"]
        assert len(charts) == len(chartguides.GUIDES) and all(e["url"] == "/lab#analyse" for e in charts)
