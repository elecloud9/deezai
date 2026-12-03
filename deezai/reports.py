# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""Verdict, conclusive spreadsheet, HTML report and data export."""
from collections import defaultdict
import datetime as dt
import html
import json
import os
import re
import socket

from . import core
from .core import LEVEL_WORDS, LOG_FIELDS, RISK_ORDER, findings, now
from .holding import load_holding
from .signatures import FAMILY_SERVICES


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------
def write_report(path):
    counts = defaultdict(int)
    for f in findings:
        counts[f["risk"]] += 1
    if path.lower().endswith(".json"):
        with core.private_open(path) as fh:
            json.dump({"host": socket.gethostname(), "generated": now(), "findings": findings}, fh, indent=2)
        return
    colour = {"HIGH": "#c62828", "MEDIUM": "#ef6c00", "LOW": "#00838f", "INFO": "#607d8b"}
    rows = "".join(
        f"<tr><td>{html.escape(f['time'])}</td><td>{html.escape(f['section'])}</td>"
        f"<td style='color:{colour.get(f['risk'], '#333')};font-weight:600'>{f['risk']}</td>"
        f"<td>{html.escape(f['title'])}</td><td><code>{html.escape(f['detail'])}</code></td></tr>"
        for f in sorted(findings, key=lambda x: ["HIGH", "MEDIUM", "LOW", "INFO"].index(x["risk"])
                        if x["risk"] in colour else 9))
    doc = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>DeezAI report</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem;color:#222}}table{{border-collapse:collapse;width:100%}}
td,th{{border-bottom:1px solid #ddd;padding:6px 8px;text-align:left;vertical-align:top;font-size:14px}}
th{{background:#f4f4f4}}code{{font-size:12px;white-space:pre-wrap}}.k{{display:inline-block;margin-right:1.5rem}}</style></head>
<body><h1>DeezAI report</h1><p>Device <b>{html.escape(socket.gethostname())}</b> &middot; {now()}</p>
<p>{''.join(f"<span class='k'><b style='color:{colour[k]}'>{k}</b>: {counts.get(k, 0)}</span>" for k in colour)}</p>
<table><tr><th>Time</th><th>Area</th><th>Risk</th><th>Finding</th><th>Detail</th></tr>{rows}</table>
<h3>What the risk levels mean</h3><ul>
<li><b>HIGH</b> - AI that can see your screen or act on its own, AI services open to the network, or someone probing this device. Check you recognise it.</li>
<li><b>MEDIUM</b> - AI coding agents/automation or live AI traffic. Normal if you use these tools.</li>
<li><b>LOW / INFO</b> - for awareness.</li></ul></body></html>"""
    with core.private_open(path) as fh:
        fh.write(doc)


def verdict(events):
    sec = defaultdict(int)
    for e in events:
        if e["risk"] == "HIGH":
            sec[e["section"]] += 1
    if not sec:
        return "NOTHING UNUSUAL", "No high-risk AI activity, exposure or probing was recorded."
    parts = []
    if sec.get("family"):
        parts.append(f"{sec['family']} companion/role-play AI service(s) used on a child's device - worth a conversation")
    if sec.get("holding"):
        parts.append(f"{sec['holding']} item(s) put in the holding area as possibly unsafe - review them")
    if sec.get("probing"):
        parts.append(f"{sec['probing']} probing/scan event(s) against this device - investigate the source addresses")
    if sec.get("processes") or sec.get("live"):
        parts.append(f"{sec.get('processes', 0) + sec.get('live', 0)} high-risk AI program sighting(s) "
                     "(screen capture, autonomous agents or recon tools) - confirm each one is expected")
    if sec.get("listening") or sec.get("lan"):
        parts.append(f"{sec.get('listening', 0) + sec.get('lan', 0)} AI service(s) reachable over the network - restrict or firewall")
    if sec.get("router"):
        parts.append("risky router management ports open - disable unused ones")
    return "HAVE A LOOK", "; ".join(parts) + "."


MAC_RX = re.compile(r"\b([0-9a-f]{2}):([0-9a-f]{2}):[0-9a-f]{2}:[0-9a-f]{2}:[0-9a-f]{2}:([0-9a-f]{2})\b", re.I)


def _mask_macs(text):
    return text if core.FULL_MAC else MAC_RX.sub(lambda m: f"{m.group(1)}:{m.group(2)}:••:••:••:{m.group(3)}", text)


def write_spreadsheet(path, events):
    events = [dict(e, detail=_mask_macs(e.get("detail", ""))) for e in events]
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
        from openpyxl.chart import BarChart, Reference
    except ImportError:
        csv_path = os.path.splitext(path)[0] + ".csv"
        import csv
        with core.private_open(csv_path, newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=LOG_FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows(events)
        print(f"  openpyxl not installed (pip install openpyxl) - wrote {csv_path} instead")
        return csv_path

    fills = {"HIGH": "F8D7DA", "MEDIUM": "FFE5CC", "LOW": "D9F2F4", "INFO": "ECEFF1",
             "Needs a look": "F8D7DA", "Worth knowing": "FFE5CC", "For info": "D9F2F4"}
    bold = Font(bold=True)
    head_fill = PatternFill("solid", fgColor="263238")
    head_font = Font(bold=True, color="FFFFFF")

    risk_fill = {k: PatternFill("solid", fgColor=v) for k, v in fills.items()}

    def table(ws, headers, rows, widths, risk_col=None):
        ws.append(headers)
        for c in ws[ws.max_row]:
            c.fill, c.font = head_fill, head_font
        start = row_no = ws.max_row          # max_row rescans the sheet, so count rows here (keeps big sheets fast)
        for r in rows:
            ws.append(r)
            row_no += 1
            if risk_col is not None and r[risk_col] in fills:
                ws.cell(row_no, risk_col + 1).fill = risk_fill[r[risk_col]]
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.auto_filter.ref = f"A{start}:{get_column_letter(len(headers))}{row_no}"
        ws.freeze_panes = f"A{start + 1}"

    wb = Workbook()

    # --- Summary ---
    s = wb.active
    s.title = "Summary"
    status, reason = verdict(events)
    times = sorted(e["time"] for e in events) or [now()]
    s["A1"] = "DeezAI - conclusive report"
    s["A1"].font = Font(bold=True, size=16)
    info = [("Device(s)", ", ".join(sorted({e.get("host", "?") for e in events}))),
            ("Period covered", f"{times[0]}  to  {times[-1]}"),
            ("Runs recorded", len({e.get("run_id") for e in events})),
            ("Total findings", len(events)),
            ("Conclusion", status), ("Why", reason)]
    for i, (k, v) in enumerate(info, 3):
        s.cell(i, 1, k).font = bold
        s.cell(i, 2, v).alignment = Alignment(wrap_text=True, vertical="top")
    s.cell(7, 2).font = Font(bold=True, color="C62828" if status == "HAVE A LOOK" else "2E7D32")
    s.column_dimensions["A"].width = 22
    s.column_dimensions["B"].width = 95
    s.row_dimensions[8].height = 60

    r0 = 11
    s.cell(r0, 1, "Findings by attention level").font = bold
    s.cell(r0 + 1, 1, "Attention").font = bold
    s.cell(r0 + 1, 2, "Count").font = bold
    levels = ["Needs a look", "Worth knowing", "For info"]
    for i, k in enumerate(levels, r0 + 2):
        s.cell(i, 1, k).fill = PatternFill("solid", fgColor=fills[k])
        s.cell(i, 2, f'=COUNTIF(Findings!E:E,"{k}")')
    chart = BarChart()
    chart.title, chart.y_axis.title = "Findings by attention level", "Count"
    chart.add_data(Reference(s, min_col=2, min_row=r0 + 1, max_row=r0 + 4), titles_from_data=True)
    chart.set_categories(Reference(s, min_col=1, min_row=r0 + 2, max_row=r0 + 4))
    chart.legend, chart.height, chart.width = None, 7, 12
    s.add_chart(chart, "D11")

    r1 = r0 + 8
    s.cell(r1, 1, "Findings by area").font = bold
    sections = sorted({e["section"] for e in events})
    for i, sec in enumerate(sections, r1 + 1):
        s.cell(i, 1, sec)
        s.cell(i, 2, f'=COUNTIF(Findings!D:D,"{sec}")')

    # --- Findings (every event) ---
    f = wb.create_sheet("Findings")
    W = lambda r: LEVEL_WORDS.get(r, r)
    rows = [[e["time"], e.get("run_id", ""), e.get("host", ""), e["section"], W(e["risk"]),
             e["title"], e["detail"]] for e in events]
    table(f, ["Time", "Run", "Host", "Area", "Attention", "Finding", "Detail"], rows,
          [20, 17, 18, 11, 9, 55, 90], risk_col=4)

    # --- AI Software (distinct programs, first/last seen) ---
    a = wb.create_sheet("AI Software")
    progs = {}
    for e in events:
        if e["section"] in ("processes", "live") and not e["title"].startswith("New AI connection"):
            name = e["title"].replace("AI software started: ", "").split("  (")[0]
            p = progs.setdefault(name, {"risk": e["risk"], "first": e["time"], "last": e["time"], "n": 0})
            p["n"] += 1
            p["last"] = max(p["last"], e["time"])
            if RISK_ORDER.index(e["risk"]) < RISK_ORDER.index(p["risk"]):
                p["risk"] = e["risk"]
    table(a, ["AI program", "Attention", "First seen", "Last seen", "Sightings", "Expected? (Y/N)", "Notes"],
          [[k, W(v["risk"]), v["first"], v["last"], v["n"], "", ""] for k, v in
           sorted(progs.items(), key=lambda kv: RISK_ORDER.index(kv[1]["risk"]))],
          [45, 9, 20, 20, 10, 15, 40], risk_col=1)

    # --- Probing / attack sources ---
    p = wb.create_sheet("Probing Sources")
    src = {}
    for e in events:
        if e["section"] == "probing":
            m = re.search(r"(\d+\.\d+\.\d+\.\d+|[0-9a-f:]{6,})", e["title"] + " " + e["detail"])
            ip = m.group(1) if m else "?"
            d = src.setdefault(ip, {"n": 0, "first": e["time"], "last": e["time"], "what": set()})
            d["n"] += 1
            d["last"] = max(d["last"], e["time"])
            d["what"].add(e["title"])
            if "matches AI" in e["detail"]:
                d["what"].add("AI/automation client")
    table(p, ["Source address", "Events", "First seen", "Last seen", "What happened", "Action taken"],
          [[ip, d["n"], d["first"], d["last"], "; ".join(sorted(d["what"])), ""]
           for ip, d in sorted(src.items(), key=lambda kv: -kv[1]["n"])],
          [20, 9, 20, 20, 70, 30])

    # --- Network & Router ---
    n = wb.create_sheet("Network & Router")
    table(n, ["Time", "Area", "Attention", "Finding", "Detail"],
          [[e["time"], e["section"], W(e["risk"]), e["title"], e["detail"]] for e in events
           if e["section"] in ("network", "listening", "lan", "router")],
          [20, 11, 9, 60, 90], risk_col=2)

    # --- Family AI Audit ---
    fam_tot = {}
    for e in events:
        if e["section"] == "family" and e["title"].startswith("Family audit total: "):
            svc = e["title"][len("Family audit total: "):]
            kv = dict(x.split("=", 1) for x in e["detail"].split("; ") if "=" in x)
            t = fam_tot.setdefault((kv.get("child", ""), svc), {"min": 0.0, "late": 0.0, "first": kv.get("first", ""),
                                                                 "last": kv.get("last", ""), "cat": kv.get("category", "")})
            t["min"] += float(kv.get("minutes", 0) or 0)
            t["late"] += float(kv.get("late_minutes", 0) or 0)
            t["first"] = min(t["first"], kv.get("first", t["first"]))
            t["last"] = max(t["last"], kv.get("last", t["last"]))
    if fam_tot:
        fa = wb.create_sheet("Family AI Audit")
        table(fa, ["Child", "AI service", "Type", "Minutes seen", "Late-night minutes (22:00-06:00)", "First seen",
                   "Last seen", "Parental controls", "Talked about it? (Y/N)"],
              [[c, svc, t["cat"], round(t["min"], 1), round(t["late"], 1), t["first"], t["last"],
                FAMILY_SERVICES.get(svc, {}).get("controls", ""), ""]
               for (c, svc), t in sorted(fam_tot.items(), key=lambda kv: -kv[1]["min"])],
              [14, 30, 12, 13, 18, 20, 20, 55, 18])

    # --- Free vs Paid AI ---
    use = {}
    for e in events:
        if e["section"] == "usage" and e["title"].startswith("Usage total: "):
            kv = dict(x.split("=", 1) for x in e["detail"].split("; ") if "=" in x)
            k = (e["time"][:10], e["title"][len("Usage total: "):])
            use[k] = [k[0], k[1], kv.get("billing", ""), int(kv.get("requests", 0) or 0),
                      float(kv.get("minutes", 0) or 0), kv.get("paid_keys", ""), kv.get("limit", ""),
                      sum(1 for x in events if x["section"] == "usage" and x["title"].startswith("Over usage")
                          and x["time"][:10] == k[0] and k[1].startswith(x["title"][len("Over usage: "):].split(" passed")[0]))]
    if use:
        fp = wb.create_sheet("Free vs Paid AI")
        table(fp, ["Date", "Agent -> service", "Billing", "Requests", "Connected minutes", "Paid key names seen",
                   "Daily limit", "Over-usage alerts"],
              sorted(use.values(), key=lambda r: (r[0], not r[2].startswith("Pay"), -r[3])), [12, 48, 24, 10, 16, 30, 11, 16])

    # --- Holding Area ---
    ha = wb.create_sheet("Holding Area")
    held = load_holding() if core.LOG_DIR else {}
    table(ha, ["Name", "Type", "Status", "Why", "First", "Last", "Evidence", "Your decision"],
          [[e["name"], "This computer" if e["kind"] == "local" else "Network address", e["status"],
            "; ".join(e["reasons"]), e["first"], e["last"], " | ".join(e["evidence"][-5:]), ""] for e in held.values()],
          [38, 16, 10, 40, 20, 20, 80, 20])

    # --- Nearby Devices (network + Bluetooth) ---
    nd = wb.create_sheet("Nearby Devices")
    table(nd, ["Time", "Where", "Attention", "Device", "Detail", "Mine? (Y/N)"],
          [[e["time"], {"lan": "Network", "nearby": "Bluetooth", "serial": "USB/serial", "containers": "Container/VM", "ports": "Port"}[e["section"]], W(e["risk"]), e["title"], e["detail"], ""]
           for e in events if e["section"] in ("lan", "nearby", "serial", "containers", "ports")],
          [20, 11, 14, 55, 80, 12], risk_col=2)

    # --- Timeline (findings per day) ---
    t = wb.create_sheet("Timeline")
    per_day = defaultdict(lambda: defaultdict(int))
    for e in events:
        per_day[e["time"][:10]][e["risk"]] += 1
    table(t, ["Date", "Needs a look", "Worth knowing", "For info"],
          [[d, per_day[d]["HIGH"], per_day[d]["MEDIUM"], per_day[d]["LOW"] + per_day[d]["INFO"]] for d in sorted(per_day)],
          [14, 14, 14, 10])

    wb.save(path)
    return path


# --------------------------------------------------------------------------
# One-time quick check: run once, file a report, then remove the app
# --------------------------------------------------------------------------
def report_folder():
    home = os.path.expanduser("~")
    for name in ("Desktop", "OneDrive/Desktop", "Downloads"):
        p = os.path.join(home, name)
        if os.path.isdir(p):
            return p
    return home


def new_report_path():
    core.private_dir(core.REPORT_DIR)
    return os.path.join(core.REPORT_DIR, f"DeezAI_Report_{dt.datetime.now().strftime('%Y-%m-%d_%H%M')}.xlsx")


# What can be downloaded, as groups the user ticks. Secrets (vault, data key, household pairing keys,
# Security lab settings) are never in any group, so they can never be exported.
DATA_GROUPS = [
    {"id": "findings", "label": "Findings and logs", "help": "Everything DeezAI noticed, day by day", "match": r"deezai_.*\.(jsonl|log)$", "on": True},
    {"id": "holding", "label": "Holding area", "help": "Programs and addresses held or frozen, with evidence", "match": r"holding\.json$", "on": True},
    {"id": "choices", "label": "Your Allow / Hold back choices", "help": "", "match": r"choices\.json$", "on": True},
    {"id": "board", "label": "Message board", "help": "Notes AI agents left at the tripwires", "match": r"board\.json$", "on": True},
    {"id": "tracker", "label": "AI tracker history", "help": "AI apps and models over time, training settings", "match": r"tracker\.json$", "on": True},
    {"id": "baseline", "label": "What's normal (baseline)", "help": "", "match": r"baseline\.json$", "on": True},
    {"id": "devices", "label": "Devices seen on your network", "help": "Names and shortened hardware addresses", "match": r"known_devices\.json$", "on": True},
    {"id": "meter", "label": "Usage meter", "help": "How much AI you used, if the meter is on", "match": r"meter(_settings)?\.json$", "on": True},
    {"id": "budgets", "label": "Free vs paid limits", "help": "", "match": r"budgets\.json$", "on": True},
    {"id": "lookups", "label": "Address and CVE lookups", "help": "Saved answers from online lookups", "match": r"(whoiswho|cve_watch)\.json$", "on": True},
    {"id": "servers", "label": "Watched servers", "help": "Server addresses you added", "match": r"servers\.json$", "on": True},
    {"id": "signatures", "label": "Your own AI list additions", "help": "", "match": r"signatures_local\.json$", "on": True},
    {"id": "notes", "label": "Notes", "help": "Your private notepad: off unless you tick it", "match": r"notes\.json$", "on": False},
]
NEVER = ("vault.bin", "datakey.bin", "hub.json", "hub_client.json", "security.json")


def data_groups():
    """Each group with how many files and bytes it has now (only groups that have data)."""
    import re
    names = [n for n in sorted(os.listdir(core.LOG_DIR)) if n not in NEVER] if core.LOG_DIR and os.path.isdir(core.LOG_DIR) else []
    out = []
    for g in DATA_GROUPS:
        files = [n for n in names if re.match(g["match"], n)]
        if files:
            out.append({k: g[k] for k in ("id", "label", "help", "on")} |
                       {"files": len(files), "bytes": sum(os.path.getsize(os.path.join(core.LOG_DIR, n)) for n in files)})
    return out


def export_data(zip_path, groups=None, spreadsheet=False):
    """Zip the chosen groups of kept data (default: every group that is ticked by default). Never secrets."""
    import re
    import zipfile
    want = [g for g in DATA_GROUPS if (g["id"] in groups if groups is not None else g["on"])]
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(os.listdir(core.LOG_DIR)):
            if name in NEVER:
                continue
            if any(re.match(g["match"], name) for g in want):
                z.write(os.path.join(core.LOG_DIR, name), arcname=f"deezai_data/{name}")
        if spreadsheet:
            out = write_spreadsheet(new_report_path(), core.load_logs(core.LOG_DIR))
            z.write(out, arcname=f"deezai_data/{os.path.basename(out)}")
        z.writestr("deezai_data/README.txt",
                   "DeezAI data export\n\nGroups: " + ", ".join(g["label"] for g in want) + (", spreadsheet" if spreadsheet else "") +
                   "\n\nIf data encryption was on, files are still encrypted: only DeezAI with your passphrase can read them.\n"
                   "Secrets (vault, keys, household pairing keys) are never included.\n")
    return zip_path
