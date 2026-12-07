# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Security analytics: data-mining uses in cyber security, run on your own data (Security lab).

Each function is explainable and runs on this computer:
- Domain reputation / botnet DGA detection: lexical features + a decision tree trained on known-real
  names and DGA-style names made here (no download), with precision, recall and F1.
- URL classification and phishing / spam email features.
- Behaviour analytics (UEBA) and data-exfiltration hints from what AI programs take.
- Security alert prioritisation and log analysis (bursts) from DeezAI's findings.
- Vulnerability prioritisation from the CVE watch.
Metadata only. Not a replacement for an antivirus or a mail filter: it explains, it does not block.
"""
import math
import random
import re
import statistics
import string
import time

from . import analysis

VOWELS = set("aeiou")
SUFFIXES = ("co.uk", "org.uk", "ac.uk", "gov.uk", "com.au", "co.jp", "co.nz", "com.br", "co.in")

# Well-known real registrable names (the part before the suffix), used as "real" examples.
REAL = """google youtube facebook amazon wikipedia twitter instagram linkedin reddit netflix microsoft apple yahoo bing whatsapp
tiktok pinterest ebay paypal github stackoverflow adobe dropbox spotify zoom slack salesforce office live outlook icloud
bbc theguardian telegraph independent dailymail thetimes sky itv channel4 nhs gov hmrc dvla ons parliament police metoffice
tesco sainsburys asda morrisons waitrose argos currys johnlewis boots superdrug next marksandspencer primark halfords ikea
barclays hsbc lloydsbank natwest santander nationwide monzo starlingbank revolut virginmoney tsb halifax rbs firstdirect
bt virginmedia talktalk plus vodafone ee three o2 giffgaff skybroadband openreach ofcom ofgem bupa aviva admiral directline
rightmove zoopla autotrader gumtree deliveroo justeat ubereats uber trainline nationalrail tfl easyjet ryanair britishairways
booking expedia tripadvisor airbnb hotels skyscanner rgu abdn ed gla strath ox cam ucl imperial manchester leeds bristol
openai anthropic claude chatgpt gemini perplexity mistral huggingface kaggle arxiv nature sciencedirect springer ieee acm
python npmjs pypi rust-lang golang nodejs mozilla firefox chrome opera brave duckduckgo protonmail proton signal telegram
discord twitch steam epicgames playstation xbox nintendo roblox minecraft unity unrealengine nvidia amd intel arm qualcomm
samsung sony lg dell hp lenovo asus acer logitech canon nikon gopro garmin fitbit strava nike adidas puma reebok asos zara
hm uniqlo shein etsy wayfair costco walmart target bestbuy homedepot ikea lidl aldi ocado iceland coop sainsbury wise
xkcd medium substack wordpress blogger tumblr quora imdb rottentomatoes goodreads audible kindle bbcgoodfood allrecipes
weather accuweather timeanddate speedtest cloudflare akamai fastly digitalocean linode vultr heroku vercel netlify notion
trello asana atlassian jira confluence figma canva miro calendly docusign mailchimp hubspot zendesk intercom shopify stripe
klarna clearpay squareup sumup coinbase binance kraken etoro trading212 hargreaveslansdown vanguard fidelity moneysavingexpert
which citizensadvice gov ncsc actionfraud reportfraud victimsupport samaritans mind shelter oxfam redcross unicef savethechildren
""".split()

WORDS = """cloud secure update login account mail data net web online service sys host server micro soft tech info
news shop store pay bank home fast smart link app portal centre center global prime alpha beta delta omega blue red green
""".split()


def registrable(host):
    """'https://www.mail.google.co.uk/x' -> ('google', 'co.uk')."""
    h = re.sub(r"^[a-z]+://", "", str(host).strip().lower()).split("/")[0].split(":")[0].strip(".")
    if not h:
        return "", ""
    for suf in SUFFIXES:
        if h.endswith("." + suf):
            name = h[: -len(suf) - 1].split(".")[-1]
            return name, suf
    parts = h.split(".")
    if len(parts) == 1:
        return parts[0], ""
    return parts[-2], parts[-1]


def entropy(s):
    if not s:
        return 0.0
    c = {}
    for ch in s:
        c[ch] = c.get(ch, 0) + 1
    return -sum(v / len(s) * math.log2(v / len(s)) for v in c.values())


_BIGRAMS = None


def _bigram_table():
    global _BIGRAMS
    if _BIGRAMS is None:
        c = {}
        for w in REAL + WORDS + "the and ing ion ent her for tha nth int ere tio ter est ers ati hat ate all eth hes ver his oft ith fth sth oth res ont".split():
            w = re.sub(r"[^a-z]", "", w)
            for a, b in zip(w, w[1:]):
                c[a + b] = c.get(a + b, 0) + 1
        _BIGRAMS = c
    return _BIGRAMS


def lexical(name):
    """The lecture's lexical features, plus entropy and how word-like the letter pairs are."""
    n = name.lower()
    letters = [ch for ch in n if ch.isalpha()]
    v = sum(ch in VOWELS for ch in letters)
    cons = len(letters) - v
    run = best = 0
    for ch in n:
        if ch.isalpha() and ch not in VOWELS:
            run += 1
            best = max(best, run)
        else:
            run = 0
    big = _bigram_table()
    pairs = [n[i:i + 2] for i in range(len(n) - 1) if n[i:i + 2].isalpha()]
    common = sum(1 for p in pairs if big.get(p, 0) >= 2) / len(pairs) if pairs else 0.0
    return {"length": len(n), "digits": sum(ch.isdigit() for ch in n), "special": sum(ch in "-_" for ch in n),
            "vowel_ratio": round(v / cons, 3) if cons else float(v > 0), "longest_consonant_run": best,
            "entropy": round(entropy(n), 3), "word_like_pairs": round(common, 3)}


FEATURES = ["length", "digits", "special", "vowel_ratio", "longest_consonant_run", "entropy", "word_like_pairs"]


def dga_names(n, seed=1):
    """DGA-style names in several families seen in real malware: random letters, letters+digits,
    hex, consonant-heavy, and dictionary-word mashes (the hardest kind)."""
    r = random.Random(seed)
    out = []
    for i in range(n):
        kind = i % 5
        L = r.randint(8, 20)
        if kind == 0:
            s = "".join(r.choice(string.ascii_lowercase) for _ in range(L))
        elif kind == 1:
            s = "".join(r.choice(string.ascii_lowercase + string.digits) for _ in range(L))
        elif kind == 2:
            s = "".join(r.choice("0123456789abcdef") for _ in range(r.randint(10, 24)))
        elif kind == 3:
            s = "".join(r.choice("bcdfghjklmnpqrstvwxz") if r.random() < .85 else r.choice("aeiou") for _ in range(L))
        else:
            s = "".join(r.choice(WORDS) for _ in range(r.randint(2, 3)))
        out.append((s, kind))
    return out


FAMILIES = ["random letters", "letters and digits", "hex", "consonant-heavy", "word mash"]
_MODEL = {}


def train_dga(seed=7, depth=5, balance="none"):
    """Train and evaluate a decision tree; balance shows the lecture's imbalanced-data fixes."""
    rows = [(n, "real") for n in REAL]
    rows += [(n, "dga") for n, _ in dga_names(len(REAL) if balance != "imbalanced" else len(REAL) // 10, seed)]
    X = [[lexical(n)[f] for f in FEATURES] for n, _ in rows]
    y = [lab for _, lab in rows]
    tr, te = analysis.split(len(X), 0.25, seed)
    tree = analysis.build_tree([X[i] for i in tr], [y[i] for i in tr], True, 0, depth, 3, [0.0] * len(FEATURES))
    pred = [analysis.tree_predict(tree, X[i]) for i in te]
    yt = [y[i] for i in te]
    m = analysis.class_metrics(yt, pred, positive="dga")
    _MODEL["tree"] = tree
    _MODEL["trained"] = time.time()
    return {"rows": len(rows), "real": y.count("real"), "dga": y.count("dga"), "metrics": m,
            "rules": analysis.tree_rules(tree, FEATURES)[:80],
            "examples": [{"name": n, **lexical(n), "label": lab} for n, lab in rows[:4] + rows[-6:]]}


def classify_domains(hosts):
    if "tree" not in _MODEL:
        train_dga()
    out, seen = [], set()
    for h in hosts[:500]:
        name, suf = registrable(h)
        if not name or name in seen:
            continue
        seen.add(name)
        f = lexical(name)
        guess = analysis.tree_predict(_MODEL["tree"], [f[k] for k in FEATURES])
        why = []
        if f["longest_consonant_run"] >= 5:
            why.append(f"{f['longest_consonant_run']} consonants in a row")
        if f["digits"] >= 3:
            why.append(f"{f['digits']} digits")
        if f["entropy"] >= 3.6:
            why.append("very mixed characters")
        if f["word_like_pairs"] < 0.4:
            why.append("letter pairs unlike real words")
        out.append({"host": h, "name": name, "suffix": suf, "verdict": "looks generated" if guess == "dga" else "looks real",
                    "why": why, **f})
    out.sort(key=lambda r: (r["verdict"] != "looks generated", -r["entropy"]))
    return out


# ---------------------------------------------------------------- URLs and email
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "is.gd", "cutt.ly", "ow.ly", "rb.gy", "shorturl.at", "t.ly", "qrco.de", "goo.gl"}
BRANDS = ["paypal", "amazon", "apple", "microsoft", "google", "netflix", "hmrc", "royalmail", "dvla", "barclays", "hsbc",
          "lloyds", "natwest", "santander", "nationwide", "monzo", "evri", "dpd", "nhs", "facebook", "instagram", "whatsapp"]


def url_features(u):
    u = u.strip()
    host = re.sub(r"^[a-z]+://", "", u, flags=re.I).split("/")[0].split("?")[0]
    userinfo = "@" in host
    host = host.split("@")[-1].split(":")[0].lower()
    name, suf = registrable(host)
    f = {"url": u[:300], "host": host, "length": len(u), "https": u.lower().startswith("https://"), "ip_host": bool(re.fullmatch(r"[\d.]+", host)),
         "subdomains": max(0, host.count(".") - (2 if suf in SUFFIXES else 1)), "hyphens": host.count("-"), "at_sign": userinfo,
         "punycode": "xn--" in host, "shortener": host in SHORTENERS, "digits_in_host": sum(ch.isdigit() for ch in host),
         "brand_not_owner": [b for b in BRANDS if b in host and b != name], "words": [w for w in ("login", "verify", "secure", "account", "update", "wallet", "support", "refund") if w in u.lower()]}
    score, why = 0, []
    for cond, pts, text in [(f["ip_host"], 3, "uses a bare IP address"), (f["at_sign"], 3, "has an @ that hides the real address"),
                            (f["punycode"], 3, "uses look-alike letters (punycode)"), (bool(f["brand_not_owner"]), 3, f"mentions {', '.join(f['brand_not_owner'])} but is not their site"),
                            (f["shortener"], 2, "is a shortened link"), (not f["https"], 1, "not https"), (f["subdomains"] >= 3, 1, "many sub-parts"),
                            (f["hyphens"] >= 2, 1, "several hyphens"), (len(f["words"]) >= 1, 1, "words like " + ", ".join(f["words"])), (f["length"] > 90, 1, "very long")]:
        if cond:
            score += pts
            why.append(text)
    f.update({"score": score, "verdict": "likely phishing" if score >= 4 else "be careful" if score >= 2 else "no common signs", "why": why,
              "dga": classify_domains([host])[0]["verdict"] if name else ""})
    return f


def email_features(text):
    """The lecture's spam table, built from one pasted email (headers optional)."""
    t = text[:200000]
    low = t.lower()
    m_from = re.search(r"^from:\s*(.+)$", t, re.I | re.M)
    m_to = re.search(r"^to:\s*(.+)$", t, re.I | re.M)
    m_subj = re.search(r"^subject:\s*(.+)$", t, re.I | re.M)
    links = re.findall(r"https?://[^\s<>\"')]+", t)
    feats = {
        "from_free_mail": bool(m_from and re.search(r"@(gmail|gmai|outlook|hotmail|yahoo|aol|proton)\.", m_from.group(1), re.I)),
        "from_lookalike": bool(m_from and re.search(r"@(gmai|g00gle|paypa1|rnicrosoft|amaz0n|app1e)\.", m_from.group(1), re.I)),
        "contains_link": bool(links), "links": len(links), "recipients": len(re.findall(r"@", m_to.group(1))) if m_to else 0,
        "mentions_password": bool(re.search(r"\b(password|passcode|pin|one[- ]time code|verification code)\b", low)),
        "money_sign": bool(re.search(r"[$£€]\s?\d", t)), "subject_important": bool(m_subj and re.search(r"important|urgent|action required|final", m_subj.group(1), re.I)),
        "urgency": bool(re.search(r"\b(urgent|immediately|within \d+ hours|suspend|act now|expires)\b", low)),
        "gift_cards_crypto": bool(re.search(r"\b(gift ?cards?|bitcoin|crypto|usdt)\b", low)),
        "html": bool(re.search(r"<(html|a |table|div)", low)), "attachment_words": bool(re.search(r"\.(zip|exe|iso|html?|scr|js)\b", low)),
        "generic_greeting": bool(re.search(r"\bdear (customer|user|client|sir|madam)\b", low)),
    }
    weights = {"from_lookalike": 3, "mentions_password": 2, "gift_cards_crypto": 3, "urgency": 2, "attachment_words": 2, "subject_important": 1,
               "generic_greeting": 1, "money_sign": 1, "from_free_mail": 1, "contains_link": 1}
    score = sum(w for k, w in weights.items() if feats.get(k))
    url_checks = [url_features(u) for u in links[:15]]
    score += sum(2 for u in url_checks if u["score"] >= 4)
    return {"features": feats, "score": score, "links": url_checks,
            "verdict": "likely phishing or spam" if score >= 6 else "suspicious" if score >= 3 else "no strong signs"}


# ---------------------------------------------------------------- behaviour, exfiltration
def _robust(vals):
    med = statistics.median(vals)
    mad = statistics.median([abs(v - med) for v in vals]) or (statistics.pstdev(vals) or 1.0) / 1.4826
    return med, mad * 1.4826 or 1.0


def behaviour(days=7):
    """UEBA: learn each AI program's normal (median and spread per measure, usual hours) and flag what is unusual."""
    from . import datawatch
    rows = datawatch.load(days)
    by = {}
    for r in rows:
        by.setdefault(r["program"], []).append(r)
    out, flags = [], []
    for prog, rs in by.items():
        prof = {"program": prog, "samples": len(rs), "hours": sorted({r["hour"] for r in rs})}
        if len(rs) < 12:
            prof["note"] = "Still learning what is normal (needs about 6 minutes of watching)."
            out.append(prof)
            continue
        base = {}
        for k in ("cpu", "mem_mb", "read_kb", "write_kb", "connections", "internet_addresses", "sensitive_files"):
            vals = [float(r.get(k, 0) or 0) for r in rs]
            med, sd = _robust(vals)
            base[k] = {"normal": round(med, 1), "spread": round(sd, 1)}
            for r in rs[-120:]:
                z = (float(r.get(k, 0) or 0) - med) / sd
                if z > 6 and float(r.get(k, 0) or 0) > {"cpu": 30, "mem_mb": 300, "read_kb": 20000, "write_kb": 20000,
                                                         "connections": 10, "internet_addresses": 5, "sensitive_files": 0}[k]:
                    flags.append({"time": r["time"], "program": prog, "what": k, "value": r.get(k), "normal": round(med, 1),
                                  "how_unusual": round(z, 1), "kind": "spike"})
        hour_counts = {}
        for r in rs:
            hour_counts[r["hour"]] = hour_counts.get(r["hour"], 0) + 1
        for r in rs[-60:]:
            if hour_counts.get(r["hour"], 0) <= 2 and len(rs) > 100:
                flags.append({"time": r["time"], "program": prog, "what": "active at an unusual hour", "value": f"{r['hour']}:00",
                              "normal": ", ".join(f"{h}:00" for h, _ in sorted(hour_counts.items(), key=lambda kv: -kv[1])[:3]), "how_unusual": None, "kind": "hour"})
                break
        # exfiltration hint: sensitive files open at the same time as talking to the internet, or an outbound burst
        for r in rs[-240:]:
            if r.get("sensitive_files", 0) and r.get("internet_addresses", 0) >= 3:
                kinds = [k for k in r.get("folders", {}) if k in datawatch.SENSITIVE]
                flags.append({"time": r["time"], "program": prog, "what": "sensitive files open while talking to the internet",
                              "value": f"{', '.join(kinds)} + {r['internet_addresses']} internet addresses", "normal": "", "how_unusual": None, "kind": "exfil"})
                break
        prof["baseline"] = base
        out.append(prof)
    flags.sort(key=lambda f: f["time"], reverse=True)
    return {"programs": out, "flags": flags[:100], "rows": len(rows),
            "note": "Learned from up to 7 days of 30-second looks at each AI program. A flag means 'unlike its usual self', not 'malicious'."}


# ---------------------------------------------------------------- alerts and logs
LEVEL_W = {"HIGH": 8, "MEDIUM": 4, "LOW": 2, "INFO": 1}


def prioritise_alerts(limit=25):
    """Rank findings: level x novelty x recency, with repeats damped (alert fatigue)."""
    from . import core
    logs = core.load_logs(core.LOG_DIR) if core.LOG_DIR else []
    now = time.time()
    seen, counts = {}, {}
    for e in logs:
        key = (e.get("section"), re.sub(r"\d+", "#", e.get("title", ""))[:80])
        counts[key] = counts.get(key, 0) + 1
        seen.setdefault(key, e.get("time", ""))
    out = {}
    for e in logs[-3000:]:
        key = (e.get("section"), re.sub(r"\d+", "#", e.get("title", ""))[:80])
        try:
            age_h = (now - time.mktime(time.strptime(e.get("time", "")[:19], "%Y-%m-%d %H:%M:%S"))) / 3600
        except ValueError:
            age_h = 999
        novelty = 2.0 if counts[key] == 1 else 1.0 / math.log2(counts[key] + 1)
        score = LEVEL_W.get(e.get("risk"), 1) * novelty * (1 / (1 + age_h / 24))
        if key not in out or out[key]["score"] < score:
            out[key] = {"time": e.get("time", ""), "area": e.get("section"), "level": e.get("risk"), "title": e.get("title", ""),
                        "detail": e.get("detail", "")[:200], "times_seen": counts[key], "first_seen": seen[key], "score": round(score, 2)}
    ranked = sorted(out.values(), key=lambda a: -a["score"])[:limit]
    return {"alerts": ranked, "total_findings": len(logs), "distinct": len(out)}


def log_bursts(hours=48):
    """Findings per area per hour, and hours that are far busier than usual (bursts)."""
    from . import core
    logs = core.load_logs(core.LOG_DIR) if core.LOG_DIR else []
    cutoff = time.strftime("%Y-%m-%d %H", time.localtime(time.time() - hours * 3600))
    grid = {}
    for e in logs:
        h = e.get("time", "")[:13]
        if h >= cutoff:
            grid.setdefault(e.get("section", "?"), {}).setdefault(h, 0)
            grid[e.get("section", "?")][h] += 1
    hours_list = [time.strftime("%Y-%m-%d %H", time.localtime(time.time() - i * 3600)) for i in range(hours - 1, -1, -1)]
    series, bursts = [], []
    for area, g in grid.items():
        vals = [g.get(h, 0) for h in hours_list]
        med, sd = _robust(vals)
        for h, v in zip(hours_list, vals):
            if v >= 5 and (v - med) / sd > 4:
                bursts.append({"area": area, "hour": h + ":00", "count": v, "usual": round(med, 1)})
        series.append({"area": area, "counts": vals, "total": sum(vals)})
    series.sort(key=lambda s: -s["total"])
    return {"hours": [h[11:] for h in hours_list], "series": series[:12], "bursts": bursts[-30:]}


def prioritise_vulns():
    """Order CVEs for installed AI software: known exploited first, then severity and age."""
    from . import online
    d = online.last_cve_watch()
    if not d:
        return {"checked": None, "items": [], "note": "Run the CVE watch in the Security lab first (online lookups must be on)."}
    kev = set(d.get("kev", []))
    items = []
    for prod, p in d.get("products", {}).items():
        for it in p.get("items", []):
            try:
                age_days = (time.time() - time.mktime(time.strptime(it.get("published", "")[:10], "%Y-%m-%d"))) / 86400
            except ValueError:
                age_days = 9999
            sev = it.get("score") or 5.0
            score = sev * (3 if it["id"] in kev else 1) * (1.3 if age_days < 90 else 1.0)
            why = (["known to be exploited (CISA KEV)"] if it["id"] in kev else []) + ([f"severity {sev}"] if it.get("score") else ["no severity score yet"]) + (["published in the last 90 days"] if age_days < 90 else [])
            items.append({**it, "product": prod, "priority": round(score, 1), "why": why})
    items.sort(key=lambda i: -i["priority"])
    return {"checked": d.get("checked"), "items": items[:60]}


# ---------------------------------------------------------------- the map of uses, and ideas
WHY = [
    ("Security data is enormous", "Networks, computers, cloud services and apps make millions of events; nobody can read them all."),
    ("The patterns are too subtle", "An attack hides inside a lot of normal activity; it takes automatic pattern-finding to see it."),
    ("Threats keep changing", "Fixed rules (signatures) miss anything new; learned models can pick up new patterns."),
    ("People are stretched", "Alerts arrive faster than anyone can look at them; ranking them saves the attention for what matters."),
]

# status: built (works here), partly (some of it), idea (not built yet). tab: where it lives.
USES = [
    ("Malware detection", "partly", "File inspector: real file type, hidden files, randomness, program protections.", "/ctf#file"),
    ("Phishing detection", "built", "Message checker, link check and email features.", "#web"),
    ("Spam filtering", "built", "The lecture's spam table, built from a pasted email, with a score.", "#web"),
    ("Intrusion detection", "partly", "Tripwires and Fingerprints show who touched this computer.", "/#touched"),
    ("Network anomaly detection", "partly", "Unusual connection counts per AI program; network scan.", "#behaviour"),
    ("Insider threat detection", "idea", "Would need sign-in records for several people; see ideas.", "#ideas"),
    ("User behaviour analytics (UBA)", "partly", "What's normal: usual agents, connections and hours, then what is new.", "/#normal"),
    ("Entity behaviour analytics (UEBA)", "built", "Each AI program's normal, and what is unlike it.", "#behaviour"),
    ("Fraud detection", "partly", "Scam signs (gift cards, safe accounts); outliers in your own bank CSV in the Data lab.", "/lab"),
    ("Botnet detection", "built", "Generated (DGA) domain names, the lecture's example.", "#domains"),
    ("Ransomware detection", "partly", "Disk-write spikes per AI program. Canary files are an idea.", "#behaviour"),
    ("Domain reputation analysis", "built", "Lexical features of names, including the sites in your browsers' cookies.", "#domains"),
    ("URL classification", "built", "Look-alike, IP address, shortener, punycode, brand-in-wrong-place checks.", "#web"),
    ("Threat intelligence analysis", "partly", "CVE watch with CISA's known-exploited list; cloud status.", "/security#s-cve"),
    ("Vulnerability prioritisation", "built", "CVEs ordered: exploited first, then severity and age.", "#vulns"),
    ("Security alert prioritisation", "built", "Findings ranked by level, novelty and recency; repeats damped.", "#alerts"),
    ("Log analysis", "built", "Findings per area per hour and bursts.", "#alerts"),
    ("Malware classification", "idea", "Sort files into families from their features (labelled CSV in the Data lab).", "/lab"),
    ("Data exfiltration detection", "built", "Sensitive files open while talking to the internet.", "#behaviour"),
    ("Automated response (SOAR)", "partly", "Holding area and Freeze. DeezAI never acts by itself: you press the button.", "/#holding"),
]

ETHICS = [
    ("Privacy", "Security data is about how people use computers. DeezAI keeps metadata only (folder kinds, counts, names of sites), keeps it on this computer and lets you delete it."),
    ("Bias", "A model only knows what it was shown. The domain model learned from big-brand names, so a small real site with an odd name can look 'generated'. Treat a flag as a question."),
    ("Misuse", "A detector can be used to tune an attack until it slips past. That is why these tools sit behind the Security lab passcode and explain rather than publish."),
]
AI_RISKS = [
    ("Data poisoning", "Changing the data a model learns from, so it learns the wrong thing (Microsoft Tay, 2016). Check where training data came from; look for duplicates and labels that disagree with their neighbours."),
    ("Adversarial attacks", "Tiny changes that fool a model (stickers on a stop sign; a few extra words in spam). Test how much a small change flips a prediction."),
    ("Data leakage", "Training data and prompts can leak (Samsung staff pasting code into ChatGPT; Bing Chat revealing its instructions). Use Safe paste before sharing; watch what AI programs open."),
]

IDEAS = [
    {"name": "Family Scam Shield", "uses": ["Phishing detection", "URL classification", "Domain reputation analysis", "User behaviour analytics (UBA)"],
     "what": "A weekly plain-English note for a parent or grandparent: scam messages checked and risky links found on their own computer.", "effort": "small"},
    {"name": "AI Data Diary", "uses": ["Entity behaviour analytics (UEBA)", "Data exfiltration detection"],
     "what": "A daily digest of what each AI program read, wrote and talked to, with anything unlike its usual self at the top.", "effort": "small"},
    {"name": "Botnet Bouncer", "uses": ["Botnet detection", "Domain reputation analysis"],
     "what": "Run the DGA model over your router's DNS log (UniFi can export it) and name the device that looks up generated names.", "effort": "medium"},
    {"name": "Phishing Coach", "uses": ["Phishing detection", "Spam filtering"],
     "what": "Practice emails where, after each answer, you see which features gave it away: training people, not just filtering.", "effort": "small"},
    {"name": "Five-a-day Triage", "uses": ["Security alert prioritisation", "Log analysis"],
     "what": "Each morning, the five findings most worth a look, each with the helper's explanation and one action.", "effort": "small"},
    {"name": "Patch Priority Board", "uses": ["Vulnerability prioritisation", "Threat intelligence analysis"],
     "what": "An ordered update list for the AI software you have, with 'exploited in the wild' at the top.", "effort": "small"},
    {"name": "Small-office Starter SOC", "uses": ["Intrusion detection", "Network anomaly detection", "Security alert prioritisation", "Automated response (SOAR)"],
     "what": "Household hub pairing for a 5-person office: tripwires, behaviour baselines and one ranked alert list for everyone's machines.", "effort": "large"},
    {"name": "Model Guard (cyber of AI)", "uses": ["Data poisoning", "Data leakage"],
     "what": "Before you train or share a dataset: duplicates, labels that disagree with their neighbours, and secrets or personal data inside it.", "effort": "medium"},
    {"name": "CTF Data-mining Pack", "uses": ["Botnet detection", "Spam filtering", "Network anomaly detection"],
     "what": "Export practice datasets (domains, emails, behaviour) from your own lab for CTF and coursework, labelled and imbalanced on purpose.", "effort": "small"},
]
MORE = [
    ("Beaconing detection", "Connections at very regular intervals are a sign of a bot checking in with its controller.", "Botnet detection"),
    ("Canary files", "Decoy files in Documents; any change to them is an early ransomware warning (needs your permission to create them).", "Ransomware detection"),
    ("Breached-password check", "Check a password against known breaches without sending it: only the first 5 characters of its hash leave the computer.", "Fraud detection"),
    ("Typosquat watch", "List look-alike names for sites you care about (your bank, your own domain) and see which exist.", "Domain reputation analysis"),
    ("Sign-in anomaly", "Failed and unusual sign-ins from the Windows Security log or Linux auth log.", "Insider threat detection"),
    ("Start-up and scheduled-task changes", "What new things start with the computer: a classic way malware stays.", "Malware detection"),
    ("Browser extension risk", "Extensions that can read every site you visit, and when they were added.", "Data exfiltration detection"),
    ("Secrets scanner before AI upload", "Keys, passwords and personal data in files before they are given to an AI tool.", "Data leakage"),
    ("Poisoning check for your own datasets", "kNN label disagreement and near-duplicates in a CSV.", "Data poisoning"),
    ("Robustness check", "How small a change flips a Data lab prediction (adversarial thinking for your own models).", "Adversarial attacks"),
    ("Why this verdict", "Show the exact decision-tree path behind each flag, so people can argue with it.", "Explainability"),
]


def uses():
    return {"why": WHY, "uses": [{"use": u, "status": st, "how": how, "where": w} for u, st, how, w in USES],
            "ethics": ETHICS, "ai_risks": AI_RISKS, "ideas": IDEAS, "more": [{"name": n, "what": w, "helps": h} for n, w, h in MORE]}
