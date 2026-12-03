# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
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


# ---------------------------------------------------------------- data sets
def dataset(name, csv_text=None):
    rows, about = [], SETS.get(name, "")
    if name == "ai_activity":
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


def run_tree(X, y, names, max_depth=4, min_leaf=5, test=0.25, seed=7, info=None):
    classify = any(isinstance(v, str) for v in y)
    if classify and len(set(y)) > 30:
        raise ValueError("Too many different answers to sort into (30 at most)")
    tr, te = split(len(X), test, seed)
    imp = [0.0] * len(names)
    tree = build_tree([X[i] for i in tr], [y[i] for i in tr], classify, 0, max_depth, min_leaf, imp)
    pred = [tree_predict(tree, X[i]) for i in te]
    yt = [y[i] for i in te]
    out = {"model": "tree", "task": "classify" if classify else "regress", "train_rows": len(tr), "test_rows": len(te),
           "rules": tree_rules(tree, names, info)[:200]}
    tot = sum(imp) or 1.0
    out["importance"] = sorted(({"column": n, "share": round(v / tot, 3)} for n, v in zip(names, imp) if v > 0), key=lambda d: -d["share"])
    cv = []
    for f in folds(len(X), 5, seed):
        fs = set(f)
        tri = [i for i in range(len(X)) if i not in fs]
        tf = build_tree([X[i] for i in tri], [y[i] for i in tri], classify, 0, max_depth, min_leaf, [0.0] * len(names))
        pf = [tree_predict(tf, X[i]) for i in f]
        yf = [y[i] for i in f]
        cv.append(sum(a == b for a, b in zip(yf, pf)) / len(f) if classify else reg_metrics(yf, pf)["r2"])
    out["cv"] = [round(v, 3) for v in cv]
    out["cv_mean"] = round(sum(cv) / len(cv), 3)
    if classify:
        labels = sorted(set(y))[:15]
        out["accuracy"] = round(sum(a == b for a, b in zip(yt, pred)) / len(yt), 4)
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
def run(cfg, csv_text=None):
    t0 = time.time()
    ds = dataset(cfg.get("set", ""), csv_text)
    model = cfg.get("model", "kmeans")
    target = cfg.get("target") if model in ("linear", "tree") else None
    if model in ("linear", "tree") and not target:
        raise ValueError("Pick the column to predict")
    if model == "linear" and ds["types"].get(target) != "number":
        raise ValueError("Linear regression predicts a number: pick a number column, or use a decision tree")
    seed = int(cfg.get("seed") or 7)
    X, y, names, notes, info = prepare(ds, cfg.get("features") or [], target, cfg.get("missing", "drop"),
                                       cfg.get("scale", "standard"), bool(cfg.get("outliers")), seed)
    test = min(0.5, max(0.1, float(cfg.get("test") or 0.25)))
    if model == "kmeans":
        r = run_kmeans(X, names, int(cfg.get("k") or 3), info, seed)
    elif model == "linear":
        r = run_linear(X, y, names, test, seed, info)
    elif model == "tree":
        r = run_tree(X, y, names, int(cfg.get("depth") or 4), int(cfg.get("min_leaf") or 5), test, seed, info)
    else:
        raise ValueError("Unknown model")
    r.update({"rows_used": len(X), "columns_used": names, "notes": notes, "seconds": round(time.time() - t0, 2)})
    return r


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
    return {"name": name, "about": ds["about"], "columns": ds["columns"], "types": ds["types"], "count": len(ds["rows"]),
            "head": ds["rows"][:15], "stats": stats}
