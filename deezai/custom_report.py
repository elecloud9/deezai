# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Report builder: the user picks the rows (levels, dates, sections), the columns, the colours and the
document type (Excel, PDF, Word, CSV or a web page). Built in memory and handed to the browser; nothing
is sent anywhere. Hardware addresses stay shortened unless --full-mac is on.
"""
import csv
import datetime as dt
import html
import io

from . import core
from .core import LEVEL_WORDS

COLUMNS = [("time", "Time"), ("level", "Level"), ("section", "Area"), ("title", "What was found"),
           ("detail", "Details"), ("host", "Device"), ("run_id", "Check run")]
COL_IDS = [c for c, _ in COLUMNS]
LEVELS = ["Needs a look", "Worth knowing", "For info"]
THEMES = {   # header colour (hex, no #) and its text colour
    "teal": ("16606B", "FFFFFF"), "navy": ("00205B", "FFFFFF"), "blue": ("006AA7", "FFFFFF"), "red": ("BA0C2F", "FFFFFF"),
    "yellow": ("FECC02", "172322"), "purple": ("4A4F8C", "FFFFFF"), "grey": ("3B4948", "FFFFFF"), "plain": ("FFFFFF", "172322"),
}
LEVEL_FILL = {"Needs a look": "F8D7DA", "Worth knowing": "FFE5CC", "For info": "D9F2F4"}
FORMATS = {"xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx"),
           "pdf": ("application/pdf", "pdf"),
           "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"),
           "csv": ("text/csv; charset=utf-8", "csv"), "html": ("text/html; charset=utf-8", "html")}
MAX_ROWS = {"xlsx": 50000, "csv": 50000, "html": 5000, "pdf": 3000, "docx": 2000}


def clean(o):
    """Keep only known options, with safe defaults."""
    o = o if isinstance(o, dict) else {}
    fmt = o.get("format") if o.get("format") in FORMATS else "xlsx"
    cols = [c for c in (o.get("columns") or []) if c in COL_IDS] or ["time", "level", "section", "title", "detail"]
    levels = [l for l in (o.get("levels") or []) if l in LEVELS] or LEVELS
    try:
        days = max(0, min(int(o.get("days", 30)), 3650))
    except (TypeError, ValueError):
        days = 30
    sections = [str(s)[:40] for s in (o.get("sections") or [])][:50]
    sort = o.get("sort") if o.get("sort") in ("newest", "oldest", "level") else "newest"
    theme = o.get("theme") if o.get("theme") in THEMES else "teal"
    title = (str(o.get("title") or "").strip() or "DeezAI report")[:80]
    try:
        limit = max(1, min(int(o.get("limit") or MAX_ROWS[fmt]), MAX_ROWS[fmt]))
    except (TypeError, ValueError):
        limit = MAX_ROWS[fmt]
    return {"format": fmt, "columns": cols, "levels": levels, "days": days, "sections": sections, "sort": sort,
            "theme": theme, "shade": bool(o.get("shade", True)), "stripes": bool(o.get("stripes", False)),
            "summary": bool(o.get("summary", True)), "title": title, "limit": limit, "landscape": bool(o.get("landscape", True))}


def rows(o, events=None):
    from .reports import _mask_macs
    events = core.load_logs(core.LOG_DIR) if events is None else events
    since = (dt.datetime.now() - dt.timedelta(days=o["days"])).strftime("%Y-%m-%d %H:%M:%S") if o["days"] else ""
    out = []
    for e in events:
        lvl = LEVEL_WORDS.get(e.get("risk"), "For info")
        if lvl not in o["levels"] or (since and str(e.get("time", "")) < since):
            continue
        if o["sections"] and e.get("section") not in o["sections"]:
            continue
        out.append({"time": str(e.get("time", ""))[:19], "level": lvl, "section": e.get("section", ""), "title": e.get("title", ""),
                    "detail": _mask_macs(str(e.get("detail", ""))), "host": e.get("host", ""), "run_id": e.get("run_id", "")})
    if o["sort"] == "level":
        out.sort(key=lambda r: r["time"], reverse=True)          # newest first within each level
        out.sort(key=lambda r: LEVELS.index(r["level"]))
    else:
        out.sort(key=lambda r: r["time"], reverse=o["sort"] == "newest")
    return out


def options():
    """What the builder can offer: sections present and how many findings each level has."""
    ev = core.load_logs(core.LOG_DIR)
    secs, lv = {}, {l: 0 for l in LEVELS}
    for e in ev:
        secs[e.get("section", "")] = secs.get(e.get("section", ""), 0) + 1
        lv[LEVEL_WORDS.get(e.get("risk"), "For info")] += 1
    return {"columns": COLUMNS, "levels": lv, "sections": sorted(secs.items(), key=lambda x: -x[1]), "themes": THEMES,
            "formats": list(FORMATS), "max_rows": MAX_ROWS, "total": len(ev),
            "have": {"docx": _has("docx"), "pdf": _has("reportlab")}}


def count(o):
    return len(rows(clean(o)))


def _has(mod):
    import importlib.util
    try:
        return importlib.util.find_spec(mod) is not None
    except (ImportError, ValueError):
        return False


def build(opts):
    """Return (bytes, content_type, filename) for the chosen options."""
    o = clean(opts)
    data = rows(o)
    cut = len(data) > o["limit"]
    data = data[:o["limit"]]
    heads = [dict(COLUMNS)[c] for c in o["columns"]]
    body = [[r[c] for c in o["columns"]] for r in data]
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    ctype, ext = FORMATS[o["format"]]
    base = "".join(ch for ch in o["title"] if ch.isalnum() or ch in " -_").strip().replace(" ", "_") or "report"
    name = f"{base if base.lower().startswith('deezai') else 'DeezAI_' + base}_{stamp}.{ext}"
    summary = _summary(data, o, cut)
    fn = {"xlsx": _xlsx, "csv": _csv, "html": _html, "pdf": _pdf, "docx": _docx}[o["format"]]
    return fn(o, heads, body, data, summary), ctype, name


def _summary(data, o, cut):
    n = {l: sum(1 for r in data if r["level"] == l) for l in LEVELS}
    span = "all time" if not o["days"] else f"last {o['days']} days"
    return [("Made", dt.datetime.now().strftime("%d %b %Y %H:%M")), ("Covers", span),
            ("Findings", f"{len(data)}" + (f" (cut to the first {o['limit']})" if cut else "")),
            ("Needs a look", n["Needs a look"]), ("Worth knowing", n["Worth knowing"]), ("For info", n["For info"]),
            ("Areas", ", ".join(o["sections"]) if o["sections"] else "all")]


def _hex(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _widths(cols):
    return {"time": 19, "level": 15, "section": 14, "title": 42, "detail": 70, "host": 16, "run_id": 14}


# ---------- Excel ----------
def _xlsx(o, heads, body, data, summary):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    hb, hf = THEMES[o["theme"]]
    wb = Workbook()
    ws = wb.active
    ws.title = "Findings"
    r0 = 1
    if o["summary"]:
        ws["A1"] = o["title"]
        ws["A1"].font = Font(bold=True, size=15)
        for i, (k, v) in enumerate(summary, 2):
            ws.cell(i, 1, k).font = Font(bold=True)
            ws.cell(i, 2, v)
        r0 = len(summary) + 3
    for j, h in enumerate(heads, 1):
        c = ws.cell(r0, j, h)
        c.fill = PatternFill("solid", fgColor=hb)
        c.font = Font(bold=True, color=hf)
    lvl_i = o["columns"].index("level") if "level" in o["columns"] else None
    fills = {k: PatternFill("solid", fgColor=v) for k, v in LEVEL_FILL.items()}
    stripe = PatternFill("solid", fgColor="F4F6F6")
    for i, (row, rec) in enumerate(zip(body, data), r0 + 1):
        for j, v in enumerate(row, 1):
            c = ws.cell(i, j, v)
            c.alignment = Alignment(wrap_text=o["columns"][j - 1] in ("detail", "title"), vertical="top")
            if o["shade"] and (lvl_i is None or j - 1 == lvl_i):
                c.fill = fills[rec["level"]]
            elif o["stripes"] and i % 2:
                c.fill = stripe
    w = _widths(o["columns"])
    for j, c in enumerate(o["columns"], 1):
        ws.column_dimensions[get_column_letter(j)].width = w[c]
    ws.freeze_panes = ws.cell(r0 + 1, 1)
    ws.auto_filter.ref = f"A{r0}:{get_column_letter(len(heads))}{r0 + len(body)}"
    if o["landscape"]:
        ws.page_setup.orientation = "landscape"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ---------- CSV ----------
def _csv(o, heads, body, data, summary):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(heads)
    for r in body:
        w.writerow(["'" + v if isinstance(v, str) and v[:1] in "=+-@" else v for v in r])   # stop spreadsheet formula injection
    return ("﻿" + buf.getvalue()).encode("utf-8")


# ---------- web page ----------
def _html(o, heads, body, data, summary):
    hb, hf = THEMES[o["theme"]]
    e = html.escape
    lvl_i = o["columns"].index("level") if "level" in o["columns"] else None
    trs = []
    for i, (row, rec) in enumerate(zip(body, data)):
        fill = LEVEL_FILL[rec["level"]] if o["shade"] else ("F4F6F6" if o["stripes"] and i % 2 else None)
        whole = fill and (not o["shade"] or lvl_i is None)        # stripes, or level colour with no Level column
        tds = "".join(f'<td{f" style=background:#{fill}" if fill and not whole and j == lvl_i else ""}>{e(str(v))}</td>' for j, v in enumerate(row))
        trs.append(f'<tr{f" style=background:#{fill}" if whole else ""}>{tds}</tr>')
    summ = "".join(f"<tr><th>{e(k)}</th><td>{e(str(v))}</td></tr>" for k, v in summary) if o["summary"] else ""
    doc = f"""<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>{e(o['title'])}</title>
<style>body{{font:14px/1.5 system-ui,sans-serif;color:#172322;margin:32px}}h1{{font-size:22px}}table{{border-collapse:collapse;width:100%}}
th,td{{border:1px solid #E1E6E6;padding:6px 8px;text-align:left;vertical-align:top}}thead th{{background:#{hb};color:#{hf}}}
.sum th{{background:#F4F6F6;width:140px}}.sum{{width:auto;margin-bottom:18px}}@media print{{body{{margin:0}}}}</style></head><body>
<h1>{e(o['title'])}</h1>{'<table class="sum">' + summ + '</table>' if summ else ''}
<table><thead><tr>{''.join(f'<th>{e(h)}</th>' for h in heads)}</tr></thead><tbody>{''.join(trs)}</tbody></table></body></html>"""
    return doc.encode("utf-8")


# ---------- PDF ----------
def _pdf(o, heads, body, data, summary):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    hb, hf = THEMES[o["theme"]]
    ss = getSampleStyleSheet()
    cell = ss["BodyText"].clone("cell", fontSize=7.5, leading=9.5)
    buf = io.BytesIO()
    page = landscape(A4) if o["landscape"] else A4
    doc = SimpleDocTemplate(buf, pagesize=page, leftMargin=12 * mm, rightMargin=12 * mm, topMargin=12 * mm, bottomMargin=12 * mm,
                            title=o["title"], author="DeezAI")
    story = [Paragraph(html.escape(o["title"]), ss["Title"])]
    if o["summary"]:
        st = Table([[k, str(v)] for k, v in summary], hAlign="LEFT", colWidths=[35 * mm, 120 * mm])
        st.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 8.5), ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
        story += [st, Spacer(1, 6 * mm)]
    w = _widths(o["columns"])
    total = sum(w[c] for c in o["columns"])
    avail = page[0] - 24 * mm
    widths = [avail * w[c] / total for c in o["columns"]]
    hs = cell.clone("h", textColor=colors.HexColor("#" + hf), fontName="Helvetica-Bold")
    tbl = [[Paragraph(html.escape(h), hs) for h in heads]] + [[Paragraph(html.escape(str(v)), cell) for v in r] for r in body]
    t = Table(tbl, colWidths=widths, repeatRows=1)
    style = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#" + hb)), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#C9D3D3"))]
    lvl_i = o["columns"].index("level") if "level" in o["columns"] else None
    for i, rec in enumerate(data, 1):
        if o["shade"]:
            a, b = ((lvl_i, i), (lvl_i, i)) if lvl_i is not None else ((0, i), (-1, i))
            style.append(("BACKGROUND", a, b, colors.HexColor("#" + LEVEL_FILL[rec["level"]])))
        elif o["stripes"] and i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F4F6F6")))
    t.setStyle(TableStyle(style))
    story.append(t)
    doc.build(story)
    return buf.getvalue()


# ---------- Word ----------
def _docx(o, heads, body, data, summary):
    from docx import Document
    from docx.enum.section import WD_ORIENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor
    hb, hf = THEMES[o["theme"]]

    def shade(c, hexcol):
        p = c._tc.get_or_add_tcPr()
        s = OxmlElement("w:shd")
        s.set(qn("w:val"), "clear")
        s.set(qn("w:color"), "auto")
        s.set(qn("w:fill"), hexcol)
        p.append(s)

    d = Document()
    if o["landscape"]:
        sec = d.sections[0]
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = sec.page_height, sec.page_width
    d.add_heading(o["title"], 1)
    if o["summary"]:
        for k, v in summary:
            p = d.add_paragraph()
            p.paragraph_format.space_after = Pt(0)
            p.add_run(f"{k}: ").bold = True
            p.add_run(str(v))
    t = d.add_table(rows=1, cols=len(heads))
    t.style = "Table Grid"
    for j, h in enumerate(heads):
        c = t.rows[0].cells[j]
        c.text = ""
        run = c.paragraphs[0].add_run(h)
        run.bold = True
        run.font.color.rgb = RGBColor.from_string(hf)
        shade(c, hb)
    from docx.shared import Mm
    sec = d.sections[0]
    avail = (sec.page_width - sec.left_margin - sec.right_margin) / 36000      # EMU -> mm
    wmap = _widths(o["columns"])
    widths = [Mm(avail * wmap[c] / sum(wmap[x] for x in o["columns"])) for c in o["columns"]]
    t.autofit = False
    for j, wd in enumerate(widths):
        t.rows[0].cells[j].width = wd
    lvl_i = o["columns"].index("level") if "level" in o["columns"] else None
    for i, (row, rec) in enumerate(zip(body, data)):
        cells = t.add_row().cells
        for j, wd in enumerate(widths):
            cells[j].width = wd
        for j, v in enumerate(row):
            cells[j].text = str(v)
            for p in cells[j].paragraphs:
                for r in p.runs:
                    r.font.size = Pt(8)
            if o["shade"] and (lvl_i is None or j == lvl_i):
                shade(cells[j], LEVEL_FILL[rec["level"]])
            elif o["stripes"] and i % 2:
                shade(cells[j], "F4F6F6")
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()
