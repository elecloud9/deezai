# Copyright (c) 2026 elecloud9. All rights reserved. Proprietary - see LICENSE.
"""AI-made content check: evidence only, never a guess.

What it looks for:
  Labels      C2PA Content Credentials (signed provenance; e.g. "Created by Google Generative AI") and the
              IPTC Digital Source Type "trainedAlgorithmicMedia" (made by generative AI) in images, video, audio
              and documents.
  Traces      Generation settings AI image tools leave inside files (Stable Diffusion, ComfyUI, InvokeAI,
              NovelAI, Fooocus), AI tool names in file metadata or document properties, AI tools' default file
              names, and leftovers in text copied from AI chats (ChatGPT citation markers, utm_source=chatgpt.com,
              "As an AI language model").
  Hints       Weak signs only: chatbot reply phrases, template placeholders, hidden zero-width characters.
What it never does: judge writing style, call anything "human-made", or send content anywhere.
Absent traces prove nothing: metadata is easily stripped. Invisible watermarks such as Google SynthID
can only be checked with the maker's own tool; when a C2PA label says one was added, that is reported.
"""
import os
import re
import struct
import zipfile
import zlib

from .core import add

MAX_FILE = 50 * 1024 * 1024
MAX_TEXT = 2 * 1024 * 1024
MAX_FILES = 2000
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic", ".heif", ".avif", ".tif", ".tiff", ".mp4", ".mov", ".m4v",
        ".m4a", ".mp3", ".wav", ".pdf", ".docx", ".pptx", ".xlsx", ".txt", ".md", ".html", ".htm", ".rtf", ".csv", ".json"}
TEXT_EXTS = {".txt", ".md", ".html", ".htm", ".rtf", ".csv", ".json"}

SOURCE_TYPES = {
    b"trainedAlgorithmicMedia": "made by generative AI (IPTC: trained algorithmic media)",
    b"compositeWithTrainedAlgorithmicMedia": "partly made or edited with generative AI (IPTC: composite with trained algorithmic media)",
    b"compositeSynthetic": "a composite that includes synthetic elements (IPTC: composite synthetic)",
}
AI_TOOLS = ["DALL-E", "DALL·E", "Midjourney", "Stable Diffusion", "Firefly", "Imagen", "Gemini", "ChatGPT", "OpenAI",
            "Bing Image Creator", "Microsoft Designer", "Leonardo.Ai", "NovelAI", "Ideogram", "FLUX", "ComfyUI", "AUTOMATIC1111",
            "InvokeAI", "Fooocus", "Runway", "Sora", "Kling", "Pika", "Luma Dream Machine", "ElevenLabs", "Suno", "Udio",
            "Copilot", "Grok", "Recraft", "Krea", "Playground AI", "Canva Magic", "Generative Fill", "Generative Expand",
            "Claude", "Anthropic", "Meta AI", "Imagine with Meta", "Veo", "Nano Banana"]
AI_TOOL_RE = re.compile("(?<![A-Za-z])(" + "|".join(re.escape(t) for t in AI_TOOLS) + ")(?![A-Za-z])")
FILE_NAMES = [(re.compile(r"Gemini_Generated_Image", re.I), "Google Gemini"), (re.compile(r"^DALL[··\-_ ]?E", re.I), "OpenAI DALL-E"),
              (re.compile(r"ChatGPT[ _]Image", re.I), "ChatGPT"), (re.compile(r"\bFirefly\b", re.I), "Adobe Firefly"),
              (re.compile(r"midjourney|^[a-z0-9]+_[a-z0-9_]+_[0-9a-f]{8}-[0-9a-f]{4}-", re.I), "Midjourney"),
              (re.compile(r"^(ComfyUI|00\d{3}-\d{6,})", re.I), "Stable Diffusion / ComfyUI"),
              (re.compile(r"Leonardo_|ideogram|_flux_|copilot_image|Designer \(\d+\)", re.I), "an AI image tool")]
PNG_KEYS = {"parameters": "Stable Diffusion (AUTOMATIC1111/Forge) generation settings", "prompt": "ComfyUI prompt",
            "workflow": "ComfyUI workflow", "invokeai_metadata": "InvokeAI generation settings", "sd-metadata": "Stable Diffusion settings",
            "Dream": "InvokeAI/Dream settings", "fooocus_scheme": "Fooocus settings", "generation_data": "AI generation settings"}

STRONG_TEXT = [
    (re.compile(r":?contentReference\[oaicite:\d+\]\{index=\d+\}"), "ChatGPT citation marker left in the text"),
    (re.compile(r"utm_source=chatgpt\.com"), "link copied from ChatGPT (utm_source=chatgpt.com)"),
    (re.compile(r"utm_source=(copilot\.com|perplexity|claude\.ai|gemini)", re.I), "link copied from an AI assistant"),
    (re.compile("【\\d+(?::\\d+)?†[^】]{0,60}】"), "ChatGPT file-search citation (【…†source】)"),
    (re.compile(r"\bturn\d+(?:search|news|view|fetch|image|file)\d+\b"), "ChatGPT web-search citation code"),
    (re.compile("[-]"), "ChatGPT citation control characters"),
    (re.compile(r"\bas an AI (?:language )?model\b|\bI(?:'m| am) an AI (?:language model|assistant)\b|\bmy (?:knowledge|training) cut-?off\b", re.I),
     "the writer says it is an AI"),
    (re.compile(r"\bRegenerate response\b|\bChatGPT can make mistakes\b|\bClaude can make mistakes\b|\bGemini can make mistakes\b", re.I),
     "AI chat window text copied with the answer"),
]
WEAK_TEXT = [
    (re.compile(r"^(?:Certainly|Sure|Absolutely|Of course)[!.,] (?:Here(?:'s| is| are)|I(?:'d| would| can))", re.I | re.M), "starts like a chatbot reply"),
    (re.compile(r"\bI hope this helps\b|\bLet me know if you(?:'d| would) like\b|\bFeel free to (?:ask|let me know)\b", re.I), "ends like a chatbot reply"),
    (re.compile(r"\[(?:Your|Insert|Recipient(?:'s)?|Company|Client)(?: [A-Z][a-z]+){0,3}\]"), "template placeholder left in, e.g. [Your Name]"),
]
HIDDEN = re.compile("[​‌‍⁠⁢⁣⁤﻿]")
_BASE = {"tools": list(AI_TOOLS), "strong": list(STRONG_TEXT), "weak": list(WEAK_TEXT)}


def extend(tools=(), strong=(), weak=()):
    """Add AI tool names and phrases from a signed rules update (deezai.rules_update).
    Plain text only: every entry is escaped, so an update can never inject a regular expression.
    Calling it again replaces the previous additions (built-in lists are kept)."""
    global AI_TOOL_RE
    extra = [t for t in tools if t not in _BASE["tools"]]
    AI_TOOLS[:] = _BASE["tools"] + extra
    AI_TOOL_RE = re.compile("(?<![A-Za-z])(" + "|".join(re.escape(t) for t in AI_TOOLS) + ")(?![A-Za-z])")
    STRONG_TEXT[:] = _BASE["strong"] + [(re.compile(r"(?<!\w)" + re.escape(p) + r"(?!\w)", re.I), f"AI chat text: \"{p}\" (rules update)") for p in strong]
    WEAK_TEXT[:] = _BASE["weak"] + [(re.compile(r"(?<!\w)" + re.escape(p) + r"(?!\w)", re.I), f"sounds like a chatbot: \"{p}\" (rules update)") for p in weak]
    return {"tools": len(extra), "strong": len(strong), "weak": len(weak)}


def _strings(data, minlen=6):
    return [m.group().decode("latin-1") for m in re.finditer(rb"[\x20-\x7e]{%d,}" % minlen, data)]


def _jpeg_meta(data):
    """Metadata segments of a JPEG (APP1 Exif/XMP, APP11 C2PA/JUMBF, APP13 IPTC, COM)."""
    out, i = [], 2
    while i + 4 <= len(data) and data[i] == 0xFF:
        m = data[i + 1]
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        if m == 0xDA:
            break
        n = struct.unpack(">H", data[i + 2:i + 4])[0]
        if 0xE0 <= m <= 0xEF or m == 0xFE:
            out.append(data[i + 4:i + 2 + n])
        i += 2 + n
    return b"".join(out)


def _png_chunks(data):
    """(type, text) of PNG ancillary chunks; tEXt/iTXt/zTXt decoded, caBX (C2PA) and eXIf kept raw."""
    out, i = [], 8
    while i + 8 <= len(data):
        n, typ = struct.unpack(">I4s", data[i:i + 8])
        body = data[i + 8:i + 8 + n]
        i += 12 + n
        t = typ.decode("latin-1", "replace")
        if t == "IEND":
            break
        try:
            if t == "tEXt":
                k, _, v = body.partition(b"\0"); out.append((k.decode("latin-1"), v.decode("latin-1", "replace")))
            elif t == "zTXt":
                k, _, v = body.partition(b"\0"); out.append((k.decode("latin-1"), zlib.decompress(v[1:])[:200000].decode("latin-1", "replace")))
            elif t == "iTXt":
                k, _, rest = body.partition(b"\0"); comp, _meth = rest[0], rest[1]
                _lang, _, rest = rest[2:].partition(b"\0"); _tk, _, txt = rest.partition(b"\0")
                out.append((k.decode("latin-1"), (zlib.decompress(txt)[:200000] if comp else txt).decode("utf-8", "replace")))
            elif t in ("caBX", "eXIf", "iCCP") or t[0].islower() and t not in ("pHYs", "gAMA", "cHRM", "sRGB", "bKGD", "tIME", "sBIT", "tRNS", "sPLT", "hIST"):
                out.append((t, body[:400000]))
        except (IndexError, zlib.error):
            continue
    return out


def _office_props(data):
    try:
        with zipfile.ZipFile(__import__("io").BytesIO(data)) as z:
            texts = []
            for name in ("docProps/app.xml", "docProps/core.xml", "docProps/custom.xml"):
                if name in z.namelist():
                    texts.append(z.read(name)[:200000].decode("utf-8", "replace"))
            return "\n".join(texts)
    except (zipfile.BadZipFile, OSError, KeyError):
        return ""


def _c2pa(meta):
    """Readable facts from a C2PA manifest: who signed, what tool, which actions. Signature is not verified here."""
    if b"c2pa" not in meta or b"jumb" not in meta and b"jumd" not in meta and b"caBX" not in meta:
        return None
    s = _strings(meta, 5)
    joined = "\n".join(s)
    descs = sorted(set(m.group(1).strip() for m in re.finditer(r"description.?x?.?([A-Z][^\n]{8,90}?\.)", joined)))
    gens = sorted(set(m.group(1).strip() for m in re.finditer(r"name.?x?.?\"?([A-Z][A-Za-z0-9 .\-]{3,60}?(?:Library|Generator|Firefly|Photoshop|DALL.E|OpenAI|ChatGPT|Bing|Designer|Gemini|Imagen))", joined)))
    orgs = sorted(set(m.group(1) for m in re.finditer(r"(Google LLC|Adobe Inc|OpenAI|Microsoft Corporation|Meta Platforms|Truepic|Samsung Electronics|Leica Camera|Sony|Nikon|Canon|Qualcomm|Shutterstock|Getty Images|TikTok|LinkedIn)", joined)))
    actions = sorted(set(m.group(1) for m in re.finditer(r"c2pa\.(created|edited|opened|placed|converted|cropped|resized|color_adjustments|drawing|filtered|published|removed|transcoded|watermarked)", joined)))
    return {"signers": orgs, "tools": gens, "descriptions": descs, "actions": actions,
            "synthid": bool(re.search(r"SynthI[Dd]", joined)), "verified": False}


def check_text(text, source="pasted text"):
    text = str(text)[:MAX_TEXT]
    ev = []
    for rx, what in STRONG_TEXT:
        m = rx.search(text)
        if m:
            ev.append({"strength": "trace", "what": what, "detail": "e.g. " + repr(m.group(0))[:80], "count": len(rx.findall(text))})
    for rx, what in WEAK_TEXT:
        m = rx.search(text)
        if m:
            ev.append({"strength": "hint", "what": what, "detail": "e.g. " + repr(m.group(0))[:80], "count": len(rx.findall(text))})
    hidden = HIDDEN.findall(text.lstrip("﻿"))
    if hidden:
        ev.append({"strength": "hint", "what": f"{len(hidden)} hidden zero-width character(s)",
                   "detail": "Some AI tools and copy-paste from web pages leave these; they can also be used to watermark text.", "count": len(hidden)})
    return _verdict(source, ev, kind="text")


def check_bytes(data, name="file"):
    data = data[:MAX_FILE]
    ext = os.path.splitext(name)[1].lower()
    ev = []
    if data[:2] == b"\xff\xd8":
        meta = _jpeg_meta(data)
    elif data[:8] == b"\x89PNG\r\n\x1a\n":
        chunks = _png_chunks(data)
        meta = b"".join(v if isinstance(v, bytes) else (k + "=" + v).encode("utf-8", "replace") for k, v in chunks)
        for k, v in chunks:
            if k in PNG_KEYS:
                sample = v if isinstance(v, str) else ""
                ev.append({"strength": "trace", "what": PNG_KEYS[k] + " stored in the image", "detail": sample[:160].replace("\n", " ")})
            elif isinstance(v, str) and k.lower() in ("software", "comment", "description", "source") and AI_TOOL_RE.search(v):
                ev.append({"strength": "trace", "what": f"AI tool named in the image's {k}", "detail": v[:160]})
    elif data[:2] == b"PK" and ext in (".docx", ".pptx", ".xlsx"):
        meta = _office_props(data).encode("utf-8", "replace")
    elif ext in TEXT_EXTS:
        meta = b""  # plain text has no metadata; its words are checked by check_text below
    else:
        meta = data[:512 * 1024] + data[-512 * 1024:]
    c2 = _c2pa(meta)
    if c2:
        ai_desc = [d for d in c2["descriptions"] if re.search(r"AI|artificial|generative|generated|SynthI", d, re.I)]
        ev.append({"strength": "label" if (ai_desc or any(k in meta for k in SOURCE_TYPES)) else "info",
                   "what": "Content Credentials (C2PA) found" + (" from " + ", ".join(c2["signers"]) if c2["signers"] else ""),
                   "detail": "; ".join(c2["descriptions"] + [f"tool: {t}" for t in c2["tools"]]
                                       + ([f"actions: {', '.join(c2['actions'])}"] if c2["actions"] else []))[:300]
                   + " (signature not checked by DeezAI; verify at contentcredentials.org/verify)"})
        if c2["synthid"]:
            ev.append({"strength": "label", "what": "Says an invisible SynthID watermark was added",
                       "detail": "Only Google's SynthID detector can check the watermark itself."})
    for k, what in SOURCE_TYPES.items():
        if k in meta:
            ev.append({"strength": "label", "what": "Digital source type: " + what, "detail": "IPTC/C2PA label in the file's metadata"})
    if not c2:
        for line in _strings(meta, 4):
            m = AI_TOOL_RE.search(line)
            if m and len(line) < 400:
                ev.append({"strength": "trace", "what": f"AI tool named in the file's metadata: {m.group(1)}", "detail": line[:160]})
                break
        m = re.search(rb"/(Producer|Creator)\s*\(([^)]{2,120})\)", meta)
        if m and AI_TOOL_RE.search(m.group(2).decode("latin-1")):
            ev.append({"strength": "trace", "what": "AI tool named as the PDF's " + m.group(1).decode().lower(), "detail": m.group(2).decode("latin-1")})
    base = os.path.basename(name)
    for rx, tool in FILE_NAMES:
        if rx.search(base):
            ev.append({"strength": "hint", "what": f"File name matches what {tool} uses", "detail": base + " (file names are easy to change)"})
            break
    if ext in TEXT_EXTS or ext == ".docx":
        txt = data.decode("utf-8", "replace") if ext in TEXT_EXTS else _docx_text(data)
        ev += [e for e in check_text(txt)["evidence"]]
    return _verdict(name, ev, kind="file")


def _docx_text(data):
    try:
        with zipfile.ZipFile(__import__("io").BytesIO(data)) as z:
            xml = z.read("word/document.xml")[:MAX_TEXT].decode("utf-8", "replace")
        return re.sub(r"<[^>]+>", " ", xml)
    except (zipfile.BadZipFile, KeyError, OSError):
        return ""


def _verdict(source, ev, kind):
    strengths = {e["strength"] for e in ev}
    if "label" in strengths:
        v, words = "labelled", "Labelled as AI-made"
    elif "trace" in strengths:
        v, words = "traces", "Traces of an AI tool"
    elif "hint" in strengths:
        v, words = "hints", "Weak hints only"
    else:
        v, words = "none", "No AI traces found"
    note = {"labelled": "The file itself says it was made or edited with AI.",
            "traces": "An AI tool left evidence in it. Someone may still have edited it afterwards.",
            "hints": "These can also appear in human writing or ordinary copy-paste. Not evidence on their own.",
            "none": "This does not prove a person made it: labels are easy to strip and most AI text carries no marks."}[v]
    return {"source": source, "kind": kind, "verdict": v, "words": words, "note": note, "evidence": ev}


def check_path(path, quiet=False, record=True):
    """Check one file or every supported file in a folder (read-only, nothing leaves this computer)."""
    path = os.path.abspath(os.path.expanduser(path))
    files = []
    if os.path.isfile(path):
        files = [path]
    elif os.path.isdir(path):
        for root, dirs, names in os.walk(path):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", "__pycache__", ".venv", "venv")]
            for n in names:
                if os.path.splitext(n)[1].lower() in EXTS:
                    files.append(os.path.join(root, n))
                    if len(files) >= MAX_FILES:
                        break
            if len(files) >= MAX_FILES:
                break
    results = []
    for f in files:
        try:
            if os.path.getsize(f) > MAX_FILE or os.path.islink(f):
                continue
            with open(f, "rb") as fh:
                r = check_bytes(fh.read(MAX_FILE), f)
        except OSError:
            continue
        results.append(r)
        if not quiet and r["verdict"] != "none":
            print(f"  [{r['words']}] {f}")
            for e in r["evidence"]:
                print(f"      - {e['what']}: {e['detail'][:140]}")
        if record and r["verdict"] in ("labelled", "traces"):
            add("aicontent", "LOW" if r["verdict"] == "labelled" else "INFO", f"{r['words']}: {os.path.basename(f)}",
                "; ".join(e["what"] for e in r["evidence"])[:300])
    if not quiet:
        counts = {k: sum(1 for r in results if r["verdict"] == k) for k in ("labelled", "traces", "hints", "none")}
        print(f"  Checked {len(results)} file(s): {counts['labelled']} labelled as AI-made, {counts['traces']} with AI traces, "
              f"{counts['hints']} with weak hints only, {counts['none']} with nothing found.")
    return results
