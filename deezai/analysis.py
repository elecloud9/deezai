# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Data lab: run simple, explainable models on YOUR OWN data, on this computer.

Data sets are DeezAI's own records (what AI programs took, computer statistics, findings, AI usage)
or a CSV the person pastes in. Nothing is collected from anyone else, nothing is sent anywhere,
and a pasted CSV is used for the one run and not kept.

Pure Python (no NumPy) so it ships in the one-file program: rows are capped at MAX_FIT for model
fitting, which keeps every run to a few seconds.
"""
import csv
import io
import math
import random
import re
import time

MAX_ROWS, MAX_FIT, MAX_COLS, MAX_LEVELS = 20000, 4000, 60, 20

SETS = {
    "ai_activity": "What AI programs took: one row per AI program every 30 s (CPU, memory, disk read/write, connections, addresses, folder kinds).",
    "computer": "Computer statistics: CPU, memory, GPU, disk and network every 5 s for the last hour.",
    "findings": "Findings: one row per thing DeezAI noted (hour, area, level).",
    "usage": "AI usage meter: minutes per AI program per hour.",
    "csv": "Your own CSV: pasted in, used for this run only, not saved.",
}
LEVEL_NUM = {"INFO": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3}


# ---------------------------------------------------------------- built-in examples
# Made-up data, generated the same way every time, so anyone can try each method before using their own.
# Each comes with a recipe (the model and columns that show the idea well) and what to look for.
EXAMPLES = {
    "ex_logins": {"name": "Example: sign-ins", "about": "Example (made up): 600 sign-ins with the hour, failed tries before, a new device, distance from usual place and whether it was suspicious. About 1 in 9 is suspicious.",
                  "recipe": {"model": "tree", "target": "outcome", "depth": 3, "balance": "over"},
                  "look": "A decision tree learns the questions a security analyst would ask. Look at the recall for 'suspicious': with imbalanced data, accuracy can look great while the rare class is missed. Try balancing on and off."},
    "ex_urls": {"name": "Example: links", "about": "Example (made up): 600 web links described by length, dots, digits, hyphens, an @, an IP address instead of a name, and whether it was phishing.",
                "recipe": {"model": "knn", "target": "label", "knn_k": 5},
                "look": "Nearest neighbours answers like the most similar links it has seen. Compare precision and recall for 'phishing', then switch scaling to None and see how much worse it gets."},
    "ex_sessions": {"name": "Example: AI program behaviour", "about": "Example (made up): 450 sessions of AI programs: minutes, MB read and written, connections, internet addresses and sensitive files open. Three kinds of behaviour, plus a few odd ones.",
                    "recipe": {"model": "kmeans", "k": 3},
                    "look": "k-means should find the three behaviours (chat, coding agent, sync). Check the elbow chart for k, then try 'Find unusual rows' to pull out the few sessions that read many sensitive files and talk to many addresses."},
    "ex_domains": {"name": "Example: domain names", "about": "Example (made up): 500 domain names, real-looking or made by a botnet's domain generation algorithm (DGA).",
                   "recipe": {"model": "tree", "target": "label", "text_features": ["domain"], "depth": 4},
                   "look": "The names are words, so DeezAI first makes number columns from the text (length, vowels, consonant runs, randomness). The tree then shows which of those give a generated name away."},
    "ex_battery": {"name": "Example: battery drain", "about": "Example (made up): 400 hours of laptop use: brightness, CPU, GPU, Wi-Fi traffic, whether a local AI model was running, and battery used per hour.",
                   "recipe": {"model": "linear", "target": "battery_per_hour"},
                   "look": "Linear regression draws the best straight-line rule. 'Which columns matter' shows how much each one pushes battery use up; a local AI model should stand out."},
}


def example(name):
    rnd = random.Random(sum(map(ord, name)))
    rows = []
    if name == "ex_logins":
        for _ in range(600):
            bad = rnd.random() < 0.11
            odd = rnd.random() < 0.15                  # normal people do odd things too: travel, a new phone, a late night
            hour = rnd.randint(0, 23) if bad and rnd.random() < .6 else rnd.choice([1, 2, 3, 23]) if odd and rnd.random() < .4 else int(min(23, max(6, rnd.gauss(13, 3.5))))
            rows.append({"hour": hour, "failed_before": min(9, int(abs(rnd.gauss(1.8 if bad else 0.4, 2 if bad else 0.9)))),
                         "new_device": "yes" if rnd.random() < (0.5 if bad else 0.3 if odd else 0.06) else "no",
                         "distance_km": round(abs(rnd.gauss(500 if bad else 300 if odd else 6, 600 if bad else 400 if odd else 10)), 1),
                         "minutes_since_last": round(abs(rnd.gauss(120 if bad else 600, 200 if bad else 450)), 0),
                         "vpn": "yes" if rnd.random() < (0.4 if bad else 0.18) else "no", "outcome": "suspicious" if bad else "normal"})
    elif name == "ex_urls":
        for _ in range(600):
            bad = rnd.random() < 0.2
            rows.append({"length": int(abs(rnd.gauss(78 if bad else 38, 22 if bad else 10))) + 12, "dots": max(1, int(rnd.gauss(4.2 if bad else 2.1, 1.2))),
                         "digits": max(0, int(rnd.gauss(9 if bad else 1.5, 5 if bad else 1.5))), "hyphens": max(0, int(rnd.gauss(2.2 if bad else 0.3, 1.4 if bad else 0.6))),
                         "has_at": 1 if rnd.random() < (0.18 if bad else 0.01) else 0, "ip_address": 1 if rnd.random() < (0.22 if bad else 0.005) else 0,
                         "https": 1 if rnd.random() < (0.55 if bad else 0.93) else 0, "label": "phishing" if bad else "legitimate"})
    elif name == "ex_sessions":
        kinds = [("chat app", ["ChatGPT desktop", "Claude desktop", "Copilot"], (25, 15), (3, 2), (1, 1), (4, 2), (2, 1), (0.1, .3)),
                 ("coding agent", ["Cursor agent", "Claude Code", "Aider"], (60, 25), (220, 80), (40, 20), (9, 3), (3, 1.5), (0.6, .7)),
                 ("sync / indexer", ["Ollama", "Recall indexer", "Copilot+ search"], (180, 60), (900, 250), (300, 90), (2, 1), (1, 1), (0.3, .5))]
        for i in range(450):
            k = kinds[i % 3]
            g = lambda m: max(0, round(rnd.gauss(*m), 1))
            rows.append({"program": rnd.choice(k[1]), "kind": k[0], "minutes": g(k[2]), "mb_read": g(k[3]), "mb_written": g(k[4]),
                         "connections": int(g(k[5])), "internet_addresses": int(g(k[6])), "sensitive_files": int(g(k[7]))})
        for _ in range(9):
            rows.append({"program": rnd.choice(["UnknownAgent", "ResearchAgent", "helper.exe"]), "kind": "odd", "minutes": round(rnd.uniform(5, 40), 1),
                         "mb_read": round(rnd.uniform(300, 900), 1), "mb_written": round(rnd.uniform(0, 5), 1), "connections": rnd.randint(30, 80),
                         "internet_addresses": rnd.randint(25, 60), "sensitive_files": rnd.randint(6, 20)})
        rnd.shuffle(rows)
    elif name == "ex_domains":
        words = ["cloud", "mail", "shop", "news", "bank", "home", "photo", "music", "school", "city", "green", "river", "data", "smart", "travel", "food",
                 "learn", "play", "sport", "health", "office", "garden", "star", "blue", "tech", "car", "book", "film", "line", "net", "hub", "web"]
        tlds = [".com", ".co.uk", ".org", ".net", ".io", ".uk"]
        for _ in range(500):
            if rnd.random() < 0.35:
                n = "".join(rnd.choice("abcdefghijklmnopqrstuvwxyz0123456789" if rnd.random() < .5 else "bcdfghjklmnpqrstvwxz") for _ in range(rnd.randint(9, 18)))
                rows.append({"domain": n + rnd.choice([".com", ".net", ".info", ".ru", ".biz"]), "label": "generated (DGA)"})
            else:
                rows.append({"domain": rnd.choice(words) + rnd.choice(["", "-", ""]) + rnd.choice(words) + rnd.choice(tlds), "label": "real"})
    elif name == "ex_battery":
        for _ in range(400):
            b, c, g, w = rnd.randint(10, 100), round(rnd.uniform(3, 95), 1), round(rnd.uniform(0, 90), 1), round(abs(rnd.gauss(300, 250)), 0)
            ai = rnd.random() < 0.3
            drain = 4 + 0.06 * b + 0.12 * c + 0.09 * g + 0.004 * w + (9 if ai else 0) + rnd.gauss(0, 2.5)
            rows.append({"brightness": b, "cpu_percent": c, "gpu_percent": g, "wifi_mb": w, "local_ai_model": "yes" if ai else "no", "battery_per_hour": round(max(2, drain), 1)})
    return rows


# ---------------------------------------------------------------- data sets
def dataset(name, csv_text=None):
    rows, about = [], SETS.get(name, "") or EXAMPLES.get(name, {}).get("about", "")
    if name in EXAMPLES:
        rows = example(name)
    elif name == "ai_activity":
        from . import datawatch
        for r in datawatch.load():
            x = {k: r[k] for k in ("time", "hour", "program", "kind", "processes", "cpu", "mem_mb", "read_kb", "write_kb",
                                   "connections", "addresses", "internet_addresses", "files_open", "sensitive_files")}
            for k in ("Documents", "Downloads", "Desktop", "Browser profile (cookies, saved logins)", "SSH and cloud keys", "Code projects"):
                x["files: " + k] = r.get("folders", {}).get(k, 0)
            rows.append(x)
    elif name == "computer":
        from . import stats
        for h in list(stats.HISTORY):
            x = {k: h.get(k) for k in ("cpu", "ram", "gpu", "disk", "cpu_temp", "gpu_temp", "disk_read", "disk_write", "net_up", "net_down")}
            x = {"time": time.strftime("%H:%M:%S", time.localtime(h.get("t") or 0)), **x}
            rows.append(x)
    elif name == "findings":
        from . import core
        if core.LOG_DIR:
            for e in core.load_logs(core.LOG_DIR)[-MAX_ROWS:]:
                t = e.get("time", "")
                rows.append({"date": t[:10], "hour": int(t[11:13]) if len(t) >= 13 and t[11:13].isdigit() else None,
                             "area": e.get("section", ""), "level": e.get("risk", ""), "level_number": LEVEL_NUM.get(e.get("risk"), None)})
    elif name == "usage":
        from . import core
        import os
        d = core._jload(os.path.join(core.LOG_DIR, "meter.json"), {}) if core.LOG_DIR else {}
        for day, progs in sorted((d or {}).items()):
            if isinstance(progs, dict):
                for prog, hours in progs.items():
                    for h, mins in enumerate(hours if isinstance(hours, list) else []):
                        if mins:
                            rows.append({"date": day, "hour": h, "program": prog, "minutes": mins})
    elif name == "csv":
        rows = parse_csv(csv_text or "")
    else:
        raise ValueError("Unknown data set")
    rows = rows[-MAX_ROWS:]
    cols = list(rows[0].keys())[:MAX_COLS] if rows else []
    return {"name": name, "about": about, "columns": cols, "types": {c: col_type([r.get(c) for r in rows]) for c in cols},
            "rows": [[r.get(c) for c in cols] for r in rows]}


def parse_csv(text):
    if len(text) > 5 * 1024 * 1024:
        raise ValueError("CSV over 5 MB")
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rd = csv.reader(io.StringIO(text), dialect)
    head = next(rd, None)
    if not head:
        return []
    head = [(h.strip() or f"column {i + 1}")[:60] for i, h in enumerate(head[:MAX_COLS])]
    out = []
    for row in rd:
        if len(out) >= MAX_ROWS:
            break
        if not any(c.strip() for c in row):
            continue
        out.append({h: (row[i].strip() if i < len(row) else "") for i, h in enumerate(head)})
    for r in out:
        for k, v in r.items():
            r[k] = _num(v) if _num(v) is not None else (v if v != "" else None)
    return out


def _num(v):
    if isinstance(v, bool):
        return float(v)
    if isinstance(v, (int, float)):
        return None if (isinstance(v, float) and math.isnan(v)) else float(v)
    if isinstance(v, str):
        s = v.strip().replace(",", "") if v.count(",") and v.count(".") <= 1 and not v.strip().startswith(",") else v.strip()
        try:
            f = float(s)
            return None if math.isnan(f) or math.isinf(f) else f
        except ValueError:
            return None
    return None


def col_type(vals):
    present = [v for v in vals if v is not None and v != ""]
    if not present:
        return "empty"
    nums = sum(1 for v in present if _num(v) is not None)
    if nums >= 0.9 * len(present):
        return "number"
    return "category"


# ---------------------------------------------------------------- pre-processing
def prepare(ds, features, target=None, missing="drop", scale="standard", outliers=False, seed=7):
    """Turn chosen columns into a numeric matrix. Returns X, y, names, notes, transform info."""
    cols, types = ds["columns"], ds["types"]
    idx = {c: i for i, c in enumerate(cols)}
    features = [f for f in features if f in idx and f != target][:MAX_COLS]
    if not features:
        raise ValueError("Pick at least one column to learn from")
    notes = []
    rows = ds["rows"]
    keep = []
    for r in rows:
        vals = [r[idx[f]] for f in features] + ([r[idx[target]]] if target else [])
        if any(v is None or v == "" for v in vals):
            if missing == "drop":
                continue
        keep.append(r)
    if missing == "drop" and len(keep) < len(rows):
        notes.append(f"Dropped {len(rows) - len(keep)} rows with a missing value.")
    rows = keep
    if len(rows) > MAX_FIT:
        rnd = random.Random(seed)
        rows = rnd.sample(rows, MAX_FIT)
        notes.append(f"Used a random sample of {MAX_FIT} rows to keep it quick.")
    names, columns = [], []
    for f in features:
        vals = [r[idx[f]] for r in rows]
        if types[f] == "number":
            nums = [_num(v) for v in vals]
            ok = [v for v in nums if v is not None]
            fill = (sorted(ok)[len(ok) // 2] if missing == "median" else sum(ok) / len(ok)) if ok else 0.0
            if any(v is None for v in nums):
                notes.append(f"Filled {sum(v is None for v in nums)} missing values in '{f}' with the {'median' if missing == 'median' else 'mean'}.")
            columns.append([fill if v is None else v for v in nums])
            names.append(f)
        elif types[f] == "category":
            levels = {}
            for v in vals:
                levels[str(v)] = levels.get(str(v), 0) + 1
            top = [k for k, _ in sorted(levels.items(), key=lambda kv: -kv[1])[:MAX_LEVELS]]
            if len(levels) > MAX_LEVELS:
                notes.append(f"'{f}' has {len(levels)} different values; kept the {MAX_LEVELS} most common as yes/no columns.")
            for lv in top:
                columns.append([1.0 if str(v) == lv else 0.0 for v in vals])
                names.append(f"{f} = {lv}")
    if not columns:
        raise ValueError("None of the chosen columns can be used")
    X = [list(r) for r in zip(*columns)]
    y = None
    if target:
        tv = [r[idx[target]] for r in rows]
        y = [_num(v) for v in tv] if types[target] == "number" else [str(v) for v in tv]
        if types[target] == "number":
            pairs = [(x, v) for x, v in zip(X, y) if v is not None]
            X, y = [p[0] for p in pairs], [p[1] for p in pairs]
    if outliers and X:
        num_idx = [i for i, n in enumerate(names) if " = " not in n]
        mu = [sum(x[i] for x in X) / len(X) for i in range(len(names))]
        sd = [math.sqrt(sum((x[i] - mu[i]) ** 2 for x in X) / len(X)) or 1.0 for i in range(len(names))]
        mask = [all(abs((x[i] - mu[i]) / sd[i]) <= 3 for i in num_idx) for x in X]
        removed = mask.count(False)
        X = [x for x, m in zip(X, mask) if m]
        y = [v for v, m in zip(y, mask) if m] if y is not None else None
        if removed:
            notes.append(f"Removed {removed} outlier rows (more than 3 standard deviations from the average).")
    info = {"scale": scale, "mean": [], "sd": [], "min": [], "max": []}
    if X and scale in ("standard", "minmax"):
        n = len(X)
        for i in range(len(names)):
            col = [x[i] for x in X]
            m = sum(col) / n
            s = math.sqrt(sum((v - m) ** 2 for v in col) / n) or 1.0
            lo, hi = min(col), max(col)
            info["mean"].append(m); info["sd"].append(s); info["min"].append(lo); info["max"].append(hi)
            for x in X:
                x[i] = (x[i] - m) / s if scale == "standard" else ((x[i] - lo) / (hi - lo) if hi > lo else 0.0)
        notes.append("Scaled every column to " + ("mean 0, spread 1 (standardised)." if scale == "standard" else "the range 0 to 1 (min-max)."))
    if len(X) < 10:
        raise ValueError(f"Only {len(X)} usable rows: need at least 10")
    return X, y, names, notes, info


def split(n, test=0.25, seed=7):
    idx = list(range(n))
    random.Random(seed).shuffle(idx)
    k = max(1, int(n * test))
    return idx[k:], idx[:k]


def folds(n, k=5, seed=7):
    idx = list(range(n))
    random.Random(seed).shuffle(idx)
    return [idx[i::k] for i in range(k)]


# ---------------------------------------------------------------- k-means
def _d2(a, b):
    return sum((p - q) ** 2 for p, q in zip(a, b))


def kmeans(X, k, seed=7, n_init=4, iters=60):
    best = None
    rnd = random.Random(seed)
    for _ in range(n_init):
        cents = [list(rnd.choice(X))]
        while len(cents) < k:                                   # k-means++
            d = [min(_d2(x, c) for c in cents) for x in X]
            tot = sum(d)
            if tot == 0:
                cents.append(list(rnd.choice(X)))
                continue
            r, acc = rnd.random() * tot, 0.0
            for x, w in zip(X, d):
                acc += w
                if acc >= r:
                    cents.append(list(x))
                    break
        lab = [0] * len(X)
        for _ in range(iters):
            changed = False
            for i, x in enumerate(X):
                j = min(range(k), key=lambda c: _d2(x, cents[c]))
                if j != lab[i]:
                    lab[i] = j
                    changed = True
            for c in range(k):
                mem = [X[i] for i in range(len(X)) if lab[i] == c]
                if mem:
                    cents[c] = [sum(col) / len(mem) for col in zip(*mem)]
            if not changed:
                break
        inertia = sum(_d2(x, cents[l]) for x, l in zip(X, lab))
        if best is None or inertia < best[2]:
            best = (lab, cents, inertia)
    return best


def silhouette(X, lab, k, seed=7, cap=600):
    idx = list(range(len(X)))
    if len(idx) > cap:
        idx = random.Random(seed).sample(idx, cap)
    if k < 2:
        return None
    tot, n = 0.0, 0
    for i in idx:
        by = {}
        for j in idx:
            if j != i:
                by.setdefault(lab[j], []).append(math.sqrt(_d2(X[i], X[j])))
        a = sum(by.get(lab[i], [0])) / max(1, len(by.get(lab[i], [])))
        others = [sum(v) / len(v) for c, v in by.items() if c != lab[i] and v]
        if not others or lab[i] not in by:
            continue
        b = min(others)
        tot += (b - a) / max(a, b) if max(a, b) else 0
        n += 1
    return round(tot / n, 3) if n else None


def pca2(X):
    """First two principal components (power iteration) for a scatter plot."""
    n, d = len(X), len(X[0])
    mu = [sum(x[i] for x in X) / n for i in range(d)]
    C = [[x[i] - mu[i] for i in range(d)] for x in X]
    comps = []
    rnd = random.Random(3)
    for _ in range(min(2, d)):
        v = [rnd.random() for _ in range(d)]
        for _ in range(40):
            proj = [sum(r[i] * v[i] for i in range(d)) for r in C]
            w = [sum(C[j][i] * proj[j] for j in range(n)) for i in range(d)]
            for c in comps:
                dot = sum(a * b for a, b in zip(w, c))
                w = [a - dot * b for a, b in zip(w, c)]
            nrm = math.sqrt(sum(a * a for a in w)) or 1.0
            v = [a / nrm for a in w]
        comps.append(v)
    pts = [[sum(r[i] * c[i] for i in range(d)) for c in comps] for r in C]
    if d == 1:
        pts = [[p[0], 0.0] for p in pts]
    return pts


def run_kmeans(X, names, k=3, info=None, seed=7):
    k = max(1, min(int(k), 10, len(X)))
    elbow = []
    for kk in range(1, min(8, len(X)) + 1):
        elbow.append({"k": kk, "spread": round(kmeans(X, kk, seed, n_init=2, iters=40)[2], 2)})
    lab, cents, inertia = kmeans(X, k, seed)
    sizes = [lab.count(c) for c in range(k)]
    # describe each cluster by the columns that differ most from the overall average (in scaled units)
    overall = [sum(x[i] for x in X) / len(X) for i in range(len(names))]
    desc = []
    for c in range(k):
        diffs = sorted(((cents[c][i] - overall[i], names[i]) for i in range(len(names))), key=lambda t: -abs(t[0]))[:3]
        raw = []
        for i, nm in enumerate(names):
            v = cents[c][i]
            if info and info["scale"] == "standard" and info["mean"]:
                v = v * info["sd"][i] + info["mean"][i]
            elif info and info["scale"] == "minmax" and info["min"]:
                v = info["min"][i] + v * (info["max"][i] - info["min"][i])
            raw.append(round(v, 3))
        desc.append({"cluster": c + 1, "size": sizes[c], "centre": raw,
                     "stands_out": [f"{'higher' if d > 0 else 'lower'} {nm}" for d, nm in diffs if abs(d) > 0.25] or ["close to average"]})
    pts = pca2(X)
    step = max(1, len(X) // 1500)
    return {"model": "kmeans", "k": k, "spread": round(inertia, 2), "silhouette": silhouette(X, lab, k, seed),
            "elbow": elbow, "clusters": desc, "names": names,
            "points": [[round(p[0], 3), round(p[1], 3), lab[i]] for i, p in enumerate(pts)][::step]}


# ---------------------------------------------------------------- linear regression
def _solve(A, b):
    n = len(A)
    M = [A[i][:] + [b[i]] for i in range(n)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-12:
            continue
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] if abs(M[i][i]) > 1e-12 else 0.0 for i in range(n)]


def fit_linear(X, y, ridge=1e-6):
    Xb = [[1.0] + x for x in X]
    d = len(Xb[0])
    A = [[sum(r[i] * r[j] for r in Xb) + (ridge if i == j and i else 0) for j in range(d)] for i in range(d)]
    b = [sum(r[i] * t for r, t in zip(Xb, y)) for i in range(d)]
    return _solve(A, b)


def predict_linear(w, X):
    return [w[0] + sum(a * b for a, b in zip(w[1:], x)) for x in X]


def reg_metrics(y, p):
    n = len(y)
    m = sum(y) / n
    ss_tot = sum((v - m) ** 2 for v in y) or 1e-12
    ss_res = sum((a - b) ** 2 for a, b in zip(y, p))
    return {"r2": round(1 - ss_res / ss_tot, 4), "mae": round(sum(abs(a - b) for a, b in zip(y, p)) / n, 4),
            "rmse": round(math.sqrt(ss_res / n), 4)}


def run_linear(X, y, names, test=0.25, seed=7, info=None):
    if any(not isinstance(v, float) for v in y):
        raise ValueError("Linear regression needs a number to predict")
    tr, te = split(len(X), test, seed)
    w = fit_linear([X[i] for i in tr], [y[i] for i in tr])
    pte = predict_linear(w, [X[i] for i in te])
    cv = []
    for f in folds(len(X), 5, seed):
        fs = set(f)
        tri = [i for i in range(len(X)) if i not in fs]
        wf = fit_linear([X[i] for i in tri], [y[i] for i in tri])
        cv.append(reg_metrics([y[i] for i in f], predict_linear(wf, [X[i] for i in f]))["r2"])
    coefs = []
    for i, (n, c) in enumerate(zip(names, w[1:])):
        row = {"column": n, "weight": round(c, 4)}
        if info and info.get("scale") == "standard" and info["sd"]:
            row["per_unit"] = round(c / info["sd"][i], 6)          # change in the answer for +1 of the original column
        elif info and info.get("scale") == "minmax" and info["max"]:
            rng = info["max"][i] - info["min"][i]
            row["per_unit"] = round(c / rng, 6) if rng else 0.0
        else:
            row["per_unit"] = round(c, 6)
        coefs.append(row)
    coefs.sort(key=lambda c: -abs(c["weight"]))
    yt = [y[i] for i in te]
    return {"model": "linear", "train_rows": len(tr), "test_rows": len(te), "test": reg_metrics(yt, pte),
            "cv_r2": [round(v, 3) for v in cv], "cv_mean": round(sum(cv) / len(cv), 3), "intercept": round(w[0], 4),
            "weights": coefs, "pairs": [[round(a, 4), round(b, 4)] for a, b in zip(yt, pte)][:1500]}


# ---------------------------------------------------------------- evaluation beyond accuracy, imbalanced data
def class_metrics(yt, pred, positive=None):
    """Accuracy plus precision, recall and F1 for each class (or one chosen positive class)."""
    labels = sorted(set(yt) | set(pred))
    out = {"accuracy": round(sum(a == b for a, b in zip(yt, pred)) / max(1, len(yt)), 4), "per_class": []}
    for lab in ([positive] if positive in labels else labels):
        tp = sum(a == lab and b == lab for a, b in zip(yt, pred))
        fp = sum(a != lab and b == lab for a, b in zip(yt, pred))
        fn = sum(a == lab and b != lab for a, b in zip(yt, pred))
        tn = len(yt) - tp - fp - fn
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        out["per_class"].append({"class": lab, "tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": round(prec, 4), "recall": round(rec, 4),
                                 "f1": round(2 * prec * rec / (prec + rec), 4) if prec + rec else 0.0, "support": tp + fn})
    return out


def balance(X, y, how, seed=7):
    """Balance classes in the LEARNING rows only: undersample, random oversample, or make synthetic rows (SMOTE-style)."""
    if how in (None, "", "none") or not y or not isinstance(y[0], str):
        return X, y, None
    rnd = random.Random(seed)
    groups = {}
    for x, v in zip(X, y):
        groups.setdefault(v, []).append(x)
    sizes = {k: len(v) for k, v in groups.items()}
    lo, hi = min(sizes.values()), max(sizes.values())
    nx, ny = [], []
    for lab, rows in groups.items():
        if how == "under":
            pick = rnd.sample(rows, lo)
        elif how == "over":
            pick = rows + [rnd.choice(rows) for _ in range(hi - len(rows))]
        else:                                                   # synthetic: a random point between a row and one of its near neighbours
            pick = list(rows)
            for _ in range(hi - len(rows)):
                a = rnd.choice(rows)
                near = sorted(rows, key=lambda b: _d2(a, b))[1:6] or [a]
                b = rnd.choice(near)
                t = rnd.random()
                pick.append([p + t * (q - p) for p, q in zip(a, b)])
        nx += pick
        ny += [lab] * len(pick)
    after = {}
    for v in ny:
        after[v] = after.get(v, 0) + 1
    return nx, ny, {"before": sizes, "after": after, "how": how}


# ---------------------------------------------------------------- k nearest neighbours
def knn_predict(Xtr, ytr, x, k, classify):
    near = sorted(range(len(Xtr)), key=lambda i: _d2(Xtr[i], x))[:k]
    if classify:
        c = {}
        for i in near:
            c[ytr[i]] = c.get(ytr[i], 0) + 1
        return max(c, key=c.get)
    return sum(ytr[i] for i in near) / len(near)


def run_knn(X, y, names, k=5, test=0.25, seed=7, how=None):
    classify = any(isinstance(v, str) for v in y)
    tr, te = split(len(X), test, seed)
    Xtr, ytr, bal = balance([X[i] for i in tr], [y[i] for i in tr], how, seed)
    if len(Xtr) > 2500:
        keep = random.Random(seed).sample(range(len(Xtr)), 2500)
        Xtr, ytr = [Xtr[i] for i in keep], [ytr[i] for i in keep]
    pred = [knn_predict(Xtr, ytr, X[i], k, classify) for i in te[:800]]
    yt = [y[i] for i in te[:800]]
    out = {"model": "knn", "k": k, "task": "classify" if classify else "regress", "train_rows": len(Xtr), "test_rows": len(yt), "balance": bal}
    if classify:
        out.update(class_metrics(yt, pred))
        labels = sorted(set(y))[:15]
        out["labels"] = labels
        out["confusion"] = [[sum(1 for a, b in zip(yt, pred) if a == r and b == c) for c in labels] for r in labels]
        cnt = {}
        for v in y:
            cnt[v] = cnt.get(v, 0) + 1
        out["baseline"] = round(max(cnt.values()) / len(y), 4)
    else:
        out["test"] = reg_metrics(yt, pred)
        out["pairs"] = [[round(a, 4), round(b, 4)] for a, b in zip(yt, pred)]
    return out


# ---------------------------------------------------------------- outlier (anomaly) detection
def run_outliers(X, names, ds_rows, k=3, seed=7, top=25):
    """Score every row by how far it is from the nearest group centre (k-means), in spreads. High = unusual."""
    k = max(1, min(int(k), 8, len(X)))
    lab, cents, _ = kmeans(X, k, seed, n_init=2, iters=40)
    d = [math.sqrt(_d2(x, cents[l])) for x, l in zip(X, lab)]
    med = sorted(d)[len(d) // 2]
    mad = sorted(abs(v - med) for v in d)[len(d) // 2] * 1.4826 or 1.0
    scores = [(v - med) / mad for v in d]
    order = sorted(range(len(X)), key=lambda i: -scores[i])[:top]
    rows = []
    for i in order:
        why = sorted(((abs(X[i][j] - cents[lab[i]][j]), names[j]) for j in range(len(names))), key=lambda t: -t[0])[:3]
        rows.append({"row": i, "score": round(scores[i], 2), "unusual_in": [n for _, n in why], "values": ds_rows[i] if ds_rows else None})
    flagged = sum(1 for v in scores if v > 3.5)
    return {"model": "outliers", "k": k, "flagged": flagged, "rows_checked": len(X), "top": rows,
            "hist": [sum(1 for v in scores if lo <= v < lo + 1) for lo in range(-2, 10)]}


# ---------------------------------------------------------------- feature creation from text
def text_features(value):
    from .secmine import lexical
    return lexical(re.sub(r"\s+", "", str(value or ""))[:200])


# ---------------------------------------------------------------- decision tree (CART)
def _gini(ys):
    n = len(ys)
    if not n:
        return 0.0
    c = {}
    for v in ys:
        c[v] = c.get(v, 0) + 1
    return 1 - sum((k / n) ** 2 for k in c.values())


def _var(ys):
    n = len(ys)
    if not n:
        return 0.0
    m = sum(ys) / n
    return sum((v - m) ** 2 for v in ys) / n


def _leaf(ys, classify):
    if classify:
        c = {}
        for v in ys:
            c[v] = c.get(v, 0) + 1
        return max(c, key=c.get)
    return sum(ys) / len(ys)


def build_tree(X, y, classify, depth=0, max_depth=4, min_leaf=5, imp=None):
    imp = imp if imp is not None else [0.0] * len(X[0])
    node = {"n": len(y), "value": _leaf(y, classify)}
    crit = _gini if classify else _var
    base = crit(y)
    if depth >= max_depth or len(y) < 2 * min_leaf or base == 0:
        return node
    best = None
    n = len(y)
    for f in range(len(X[0])):
        order = sorted(range(n), key=lambda i: X[i][f])
        vals = [X[i][f] for i in order]
        ys = [y[i] for i in order]
        cands = sorted(set(vals))
        if len(cands) > 24:                                   # quantile thresholds keep it fast
            cands = [cands[int(len(cands) * q / 24)] for q in range(1, 24)]
        else:
            cands = cands[:-1]
        j = 0
        for t in cands:
            while j < n and vals[j] <= t:
                j += 1
            if j < min_leaf or n - j < min_leaf:
                continue
            score = (j * crit(ys[:j]) + (n - j) * crit(ys[j:])) / n
            if best is None or score < best[0]:
                best = (score, f, t)
    if best is None or best[0] >= base:
        return node
    _, f, t = best
    imp[f] += (base - best[0]) * n
    L = [i for i in range(n) if X[i][f] <= t]
    R = [i for i in range(n) if X[i][f] > t]
    node.update({"feature": f, "threshold": t,
                 "left": build_tree([X[i] for i in L], [y[i] for i in L], classify, depth + 1, max_depth, min_leaf, imp),
                 "right": build_tree([X[i] for i in R], [y[i] for i in R], classify, depth + 1, max_depth, min_leaf, imp)})
    return node


def tree_predict(node, x):
    while "feature" in node:
        node = node["left"] if x[node["feature"]] <= node["threshold"] else node["right"]
    return node["value"]


def tree_rules(node, names, info=None, indent=""):
    if "feature" not in node:
        v = node["value"]
        return [f"{indent}→ {v if isinstance(v, str) else round(v, 3)}  ({node['n']} rows)"]
    f, t = node["feature"], node["threshold"]
    if info and info.get("scale") == "standard" and info["mean"]:
        t = t * info["sd"][f] + info["mean"][f]
    elif info and info.get("scale") == "minmax" and info["min"]:
        t = info["min"][f] + t * (info["max"][f] - info["min"][f])
    nm = names[f]
    if " = " in nm:
        out = [f"{indent}if NOT {nm}:"] + tree_rules(node["left"], names, info, indent + "   ")
        out += [f"{indent}if {nm}:"] + tree_rules(node["right"], names, info, indent + "   ")
        return out
    out = [f"{indent}if {nm} ≤ {round(t, 3)}:"] + tree_rules(node["left"], names, info, indent + "   ")
    out += [f"{indent}else ({nm} > {round(t, 3)}):"] + tree_rules(node["right"], names, info, indent + "   ")
    return out


def run_tree(X, y, names, max_depth=4, min_leaf=5, test=0.25, seed=7, info=None, how=None):
    classify = any(isinstance(v, str) for v in y)
    if classify and len(set(y)) > 30:
        raise ValueError("Too many different answers to sort into (30 at most)")
    tr, te = split(len(X), test, seed)
    imp = [0.0] * len(names)
    Xtr, ytr, bal = balance([X[i] for i in tr], [y[i] for i in tr], how, seed)
    tree = build_tree(Xtr, ytr, classify, 0, max_depth, min_leaf, imp)
    pred = [tree_predict(tree, X[i]) for i in te]
    yt = [y[i] for i in te]
    out = {"model": "tree", "task": "classify" if classify else "regress", "train_rows": len(Xtr), "test_rows": len(te), "balance": bal,
           "rules": tree_rules(tree, names, info)[:200]}
    tot = sum(imp) or 1.0
    out["importance"] = sorted(({"column": n, "share": round(v / tot, 3)} for n, v in zip(names, imp) if v > 0), key=lambda d: -d["share"])
    cv = []
    for f in folds(len(X), 5, seed):
        fs = set(f)
        tri = [i for i in range(len(X)) if i not in fs]
        bx, by_, _ = balance([X[i] for i in tri], [y[i] for i in tri], how, seed)
        tf = build_tree(bx, by_, classify, 0, max_depth, min_leaf, [0.0] * len(names))
        pf = [tree_predict(tf, X[i]) for i in f]
        yf = [y[i] for i in f]
        cv.append(sum(a == b for a, b in zip(yf, pf)) / len(f) if classify else reg_metrics(yf, pf)["r2"])
    out["cv"] = [round(v, 3) for v in cv]
    out["cv_mean"] = round(sum(cv) / len(cv), 3)
    if classify:
        labels = sorted(set(y))[:15]
        out.update(class_metrics(yt, pred))
        out["labels"] = labels
        out["confusion"] = [[sum(1 for a, b in zip(yt, pred) if a == r and b == c) for c in labels] for r in labels]
        cnt = {}
        for v in y[:]:
            cnt[v] = cnt.get(v, 0) + 1
        out["baseline"] = round(max(cnt.values()) / len(y), 4)
    else:
        out["test"] = reg_metrics(yt, pred)
        out["pairs"] = [[round(a, 4), round(b, 4)] for a, b in zip(yt, pred)][:1500]
    return out


# ---------------------------------------------------------------- entry point
def add_text_features(ds, cols):
    """Feature creation: turn text columns (domain names, usernames, file names...) into number columns."""
    idx = {c: i for i, c in enumerate(ds["columns"])}
    made = []
    for c in cols:
        if c not in idx or ds["types"].get(c) != "category":
            continue
        feats = [text_features(r[idx[c]]) for r in ds["rows"]]
        for k in feats[0] if feats else []:
            name = f"{c}: {k.replace('_', ' ')}"
            ds["columns"].append(name)
            ds["types"][name] = "number"
            made.append(name)
            for r, f in zip(ds["rows"], feats):
                r.append(f[k])
    return made


def run(cfg, csv_text=None):
    t0 = time.time()
    ds = dataset(cfg.get("set", ""), csv_text)
    made = add_text_features(ds, cfg.get("text_features") or [])
    features = list(cfg.get("features") or []) + made
    model = cfg.get("model", "kmeans")
    if model == "compare":
        return compare(cfg, ds, features, t0)
    target = cfg.get("target") if model in ("linear", "tree", "knn") else None
    if model in ("linear", "tree", "knn") and not target:
        raise ValueError("Pick the column to predict")
    if model == "linear" and ds["types"].get(target) != "number":
        raise ValueError("Linear regression predicts a number: pick a number column, or use a decision tree")
    seed = int(cfg.get("seed") or 7)
    X, y, names, notes, info = prepare(ds, features, target, cfg.get("missing", "drop"),
                                       cfg.get("scale", "standard"), bool(cfg.get("outliers")), seed)
    test = min(0.5, max(0.1, float(cfg.get("test") or 0.25)))
    if model == "kmeans":
        r = run_kmeans(X, names, int(cfg.get("k") or 3), info, seed)
    elif model == "linear":
        r = run_linear(X, y, names, test, seed, info)
    elif model == "tree":
        r = run_tree(X, y, names, int(cfg.get("depth") or 4), int(cfg.get("min_leaf") or 5), test, seed, info, cfg.get("balance"))
    elif model == "knn":
        r = run_knn(X, y, names, max(1, min(int(cfg.get("knn_k") or 5), 25)), test, seed, cfg.get("balance"))
    elif model == "outliers":
        r = run_outliers(X, names, None, int(cfg.get("k") or 3), seed)
        for t in r["top"]:
            raw = []
            for j, v in enumerate(X[t["row"]]):
                if info["scale"] == "standard" and info["mean"]:
                    v = v * info["sd"][j] + info["mean"][j]
                elif info["scale"] == "minmax" and info["min"]:
                    v = info["min"][j] + v * (info["max"][j] - info["min"][j])
                raw.append(round(v, 3))
            t["values"] = dict(list(zip(names, raw))[:10])
    else:
        raise ValueError("Unknown model")
    if made:
        notes.insert(0, f"Created {len(made)} number columns from text (length, digits, vowels, consonant runs, randomness...).")
    r.update({"rows_used": len(X), "columns_used": names, "notes": notes, "seconds": round(time.time() - t0, 2)})
    return r


def compare(cfg, ds, features, t0):
    """Run every model that can predict the chosen column on the same split, and rank them."""
    target = cfg.get("target")
    if not target:
        raise ValueError("Pick the column to predict")
    seed = int(cfg.get("seed") or 7)
    test = min(0.5, max(0.1, float(cfg.get("test") or 0.25)))
    X, y, names, notes, info = prepare(ds, features, target, cfg.get("missing", "drop"), cfg.get("scale", "standard"), bool(cfg.get("outliers")), seed)
    classify = ds["types"].get(target) != "number"
    board = []
    plan = [("Decision tree (depth 3)", lambda: run_tree(X, y, names, 3, 5, test, seed, info, cfg.get("balance"))),
            ("Decision tree (depth 5)", lambda: run_tree(X, y, names, 5, 5, test, seed, info, cfg.get("balance"))),
            ("Nearest neighbours (k 5)", lambda: run_knn(X, y, names, 5, test, seed, cfg.get("balance"))),
            ("Nearest neighbours (k 15)", lambda: run_knn(X, y, names, 15, test, seed, cfg.get("balance")))]
    if not classify:
        plan.insert(0, ("Linear regression", lambda: run_linear(X, y, names, test, seed, info)))
    for label, fn in plan:
        t = time.time()
        r = fn()
        if classify:
            rare = min(r["per_class"], key=lambda c: c["support"]) if r.get("per_class") else None
            board.append({"model": label, "score": r["accuracy"], "cv": r.get("cv_mean"), "rare_class": rare and rare["class"],
                          "rare_recall": rare and rare["recall"], "rare_f1": rare and rare["f1"], "seconds": round(time.time() - t, 2), "baseline": r.get("baseline")})
        else:
            board.append({"model": label, "score": r["test"]["r2"], "cv": r.get("cv_mean"), "mae": r["test"]["mae"], "seconds": round(time.time() - t, 2)})
    key = (lambda b: (b["rare_f1"] or 0, b["score"])) if classify else (lambda b: b["score"])
    board.sort(key=key, reverse=True)
    return {"model": "compare", "task": "classify" if classify else "regress", "board": board, "best": board[0]["model"] if board else None,
            "baseline": board[0].get("baseline") if classify and board else None, "rows_used": len(X), "columns_used": names, "notes": notes,
            "seconds": round(time.time() - t0, 2)}


def describe(name, csv_text=None):
    """Columns, types, first rows and simple statistics, for the preview step."""
    ds = dataset(name, csv_text)
    stats = []
    for i, c in enumerate(ds["columns"]):
        vals = [r[i] for r in ds["rows"]]
        missing = sum(v is None or v == "" for v in vals)
        s = {"column": c, "type": ds["types"][c], "missing": missing}
        if ds["types"][c] == "number":
            nums = sorted(_num(v) for v in vals if _num(v) is not None)
            if nums:
                m = sum(nums) / len(nums)
                s.update({"min": round(nums[0], 3), "median": round(nums[len(nums) // 2], 3), "mean": round(m, 3), "max": round(nums[-1], 3),
                          "sd": round(math.sqrt(sum((v - m) ** 2 for v in nums) / len(nums)), 3)})
        else:
            lv = {}
            for v in vals:
                if v not in (None, ""):
                    lv[str(v)] = lv.get(str(v), 0) + 1
            s.update({"levels": len(lv), "top": sorted(lv.items(), key=lambda kv: -kv[1])[:3]})
        stats.append(s)
    # histograms, correlations and a sample for the explorer: enough to look before modelling
    num = [i for i, c in enumerate(ds["columns"]) if ds["types"][c] == "number"][:14]
    for s in stats:
        i = ds["columns"].index(s["column"])
        if i in num and s.get("max") is not None:
            lo, hi = s["min"], s["max"]
            w = (hi - lo) / 14 or 1
            h = [0] * 14
            for r in ds["rows"]:
                v = _num(r[i])
                if v is not None:
                    h[min(13, int((v - lo) / w))] += 1
            s["hist"] = h
    corr = []
    cols = [[_num(r[i]) for r in ds["rows"]] for i in num]
    for a in range(len(num)):
        row = []
        for b in range(len(num)):
            pairs = [(x, y) for x, y in zip(cols[a], cols[b]) if x is not None and y is not None]
            if len(pairs) < 3:
                row.append(None)
                continue
            mx, my = sum(p[0] for p in pairs) / len(pairs), sum(p[1] for p in pairs) / len(pairs)
            sx = math.sqrt(sum((p[0] - mx) ** 2 for p in pairs))
            sy = math.sqrt(sum((p[1] - my) ** 2 for p in pairs))
            row.append(round(sum((p[0] - mx) * (p[1] - my) for p in pairs) / (sx * sy), 3) if sx and sy else None)
        corr.append(row)
    step = max(1, len(ds["rows"]) // 600)
    sample = [[r[i] for i in range(len(ds["columns"]))] for r in ds["rows"][::step][:600]]
    out = {"name": name, "about": ds["about"], "columns": ds["columns"], "types": ds["types"], "count": len(ds["rows"]),
           "head": ds["rows"][:15], "stats": stats, "corr": {"columns": [ds["columns"][i] for i in num], "matrix": corr}, "sample": sample}
    if name in EXAMPLES:
        out.update({"recipe": EXAMPLES[name]["recipe"], "look": EXAMPLES[name]["look"]})
    return out
