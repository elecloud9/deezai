# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""LookyAI content test bed: builds a folder of sample files whose right answer is known,
runs DeezAI's "Is it AI-made?" check over them and prints PASS/FAIL for each.

    python lookyai/content/testbed.py              # build in a temp folder, check, tidy up
    python lookyai/content/testbed.py --keep DIR   # leave the samples in DIR to try in the app
    python lookyai/content/testbed.py --speed 2000 # also time a folder of 2000 files

Standard library only. The samples are synthetic: they copy the *labels and traces* real AI tools
leave (C2PA, IPTC, PNG settings, ChatGPT markers), not real AI output. Nothing leaves this computer.
"""
import argparse
import base64
import io
import os
import shutil
import struct
import sys
import tempfile
import time
import zipfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
from deezai import aicontent  # noqa: E402

# An ordinary 8x8 photo-style JPEG with no metadata.
PLAIN_JPEG = base64.b64decode("/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAA0JCgsKCA0LCgsODg0PEyAVExISEyccHhcgLikxMC4pLSwzOko+MzZGNywtQFdBRkxOUlNSMj5aYVpQYEpRUk//2wBDAQ4ODhMREyYVFSZPNS01T09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT09PT0//wAARCAAIAAgDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwB1FFFesecf/9k=")


# ---------- builders ----------
def png(chunks=()):
    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xffffffff)
    out = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0))
    for t, b in chunks:
        out += chunk(t, b)
    return out + chunk(b"IDAT", zlib.compress(b"\0" + b"\x40\x80\xc0" * 2 + b"\0" + b"\x40\x80\xc0" * 2)) + chunk(b"IEND", b"")


def text_chunk(key, value):
    return (b"tEXt", key.encode("latin-1") + b"\0" + value.encode("latin-1"))


def ztxt_chunk(key, value):
    return (b"zTXt", key.encode("latin-1") + b"\0\0" + zlib.compress(value.encode("latin-1")))


def itxt_chunk(key, value, compress=False):
    body = value.encode("utf-8")
    return (b"iTXt", key.encode("latin-1") + b"\0" + bytes([1 if compress else 0, 0]) + b"\0\0"
            + (zlib.compress(body) if compress else body))


def jpeg_with(segments):
    """Insert metadata segments (marker, payload) right after SOI of the plain JPEG."""
    seg = b"".join(b"\xff" + bytes([m]) + struct.pack(">H", len(p) + 2) + p for m, p in segments)
    return PLAIN_JPEG[:2] + seg + PLAIN_JPEG[2:]


def xmp(inner):
    return (b"http://ns.adobe.com/xap/1.0/\0<x:xmpmeta xmlns:x='adobe:ns:meta/'><rdf:RDF "
            b"xmlns:rdf='http://www.w3.org/1999/02/22-rdf-syntax-ns#'><rdf:Description " + inner
            + b"/></rdf:RDF></x:xmpmeta>")


def c2pa_box(description, signer=b"Example Org", source_type=b"", synthid=False):
    body = (b"JP\0\x01\0\0\0\x01jumb\0\0\0\x18jumdc2pa\0\x11\0\x10\x80\0\xaa\08\x9bq" + b"c2pa.assertions "
            + b"c2pa.actions action c2pa.created description " + description + b" "
            + (b"digitalSourceType http://cv.iptc.org/newscodes/digitalsourcetype/" + source_type + b" " if source_type else b"")
            + (b"SynthID watermark applied. " if synthid else b"") + b"c2pa.signature issuer " + signer)
    return body


def pdf(producer):
    return (b"%PDF-1.4\n1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n2 0 obj << /Type /Pages /Kids [] /Count 0 >> endobj\n"
            b"3 0 obj << /Producer (" + producer + b") /Creator (" + producer + b") >> endobj\ntrailer << /Root 1 0 R /Info 3 0 R >>\n%%EOF\n")


def docx(body_text, app="Microsoft Office Word"):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("docProps/app.xml", f"<Properties><Application>{app}</Application></Properties>")
        z.writestr("docProps/core.xml", "<cp:coreProperties><dc:creator>Sam</dc:creator></cp:coreProperties>")
        z.writestr("word/document.xml", f"<w:document><w:body><w:p><w:r><w:t>{body_text}</w:t></w:r></w:p></w:body></w:document>")
    return b.getvalue()


# ---------- the cases: (file name, bytes, expected verdict, what it tests) ----------
def cases():
    T = lambda s: s.encode("utf-8")  # noqa: E731
    return [
        # labelled: the file itself says AI made it
        ("labelled/c2pa_generative.jpg", jpeg_with([(0xEB, c2pa_box(b"Created by Example Generative AI.", b"Google LLC",
                                                                    b"trainedAlgorithmicMedia", synthid=True))]),
         "labelled", "C2PA Content Credentials + IPTC source type + SynthID note"),
        ("labelled/iptc_xmp_trained.jpg", jpeg_with([(0xE1, xmp(b"Iptc4xmpExt:DigitalSourceType='http://cv.iptc.org/newscodes/"
                                                                 b"digitalsourcetype/trainedAlgorithmicMedia'"))]),
         "labelled", "IPTC digital source type in XMP (no C2PA)"),
        ("labelled/iptc_composite.jpg", jpeg_with([(0xE1, xmp(b"Iptc4xmpExt:DigitalSourceType='http://cv.iptc.org/newscodes/"
                                                               b"digitalsourcetype/compositeWithTrainedAlgorithmicMedia'"))]),
         "labelled", "Photo edited with generative fill (composite)"),
        ("labelled/c2pa_png.png", png([(b"caBX", c2pa_box(b"Generated with an AI image model.", b"OpenAI"))]),
         "labelled", "C2PA in a PNG caBX chunk"),
        # traces: an AI tool left evidence
        ("traces/sd_parameters.png", png([text_chunk("parameters", "a cat on a sofa\nSteps: 20, Sampler: Euler a, Seed: 1234")]),
         "traces", "Stable Diffusion settings (tEXt)"),
        ("traces/comfyui_prompt.png", png([ztxt_chunk("prompt", '{"3": {"class_type": "KSampler"}}')]),
         "traces", "ComfyUI prompt (zTXt, compressed)"),
        ("traces/comfyui_workflow.png", png([itxt_chunk("workflow", '{"nodes": []}', compress=True)]),
         "traces", "ComfyUI workflow (iTXt, compressed)"),
        ("traces/invokeai.png", png([itxt_chunk("invokeai_metadata", '{"model": "sdxl"}')]),
         "traces", "InvokeAI settings (iTXt)"),
        ("traces/software_firefly.png", png([text_chunk("Software", "Adobe Firefly")]),
         "traces", "AI tool named as the PNG's software"),
        ("traces/exif_software.jpg", jpeg_with([(0xE1, xmp(b"xmp:CreatorTool='Midjourney v6'"))]),
         "traces", "AI tool named in a JPEG's XMP"),
        ("traces/chatgpt_pdf.pdf", pdf(b"ChatGPT"), "traces", "AI tool named as a PDF's producer"),
        ("traces/oaicite.txt", T("The bridge opened in 1932.:contentReference[oaicite:0]{index=0}"), "traces", "ChatGPT citation marker"),
        ("traces/utm.md", T("Read more: https://example.org/report?utm_source=chatgpt.com"), "traces", "Link copied from ChatGPT"),
        ("traces/filesearch.txt", T("Revenue rose 4%【4:2†annual_report.pdf】."), "traces", "ChatGPT file-search citation"),
        ("traces/turnsearch.txt", T("See the timeline turn0search3 for details."), "traces", "ChatGPT web-search code"),
        ("traces/private_use.txt", T("Prices fell citeturn0news1 last month."), "traces", "ChatGPT citation control characters"),
        ("traces/says_ai.txt", T("As an AI language model, I can't give legal advice."), "traces", "Writer says it is an AI"),
        ("traces/chat_footer.html", T("<p>Here you go.</p><p>ChatGPT can make mistakes. Check important info.</p>"), "traces",
         "Chat window footer copied with the answer"),
        ("traces/oaicite_in_word.docx", docx("Paris is the capital.:contentReference[oaicite:2]{index=2}"), "traces",
         "ChatGPT marker inside a Word document"),
        # hints: weak, could be a person
        ("hints/chatbot_opener.txt", T("Certainly! Here is a summary of the meeting."), "hints", "Opens like a chatbot"),
        ("hints/chatbot_closer.txt", T("The rota is attached. I hope this helps!"), "hints", "Closes like a chatbot"),
        ("hints/placeholder.txt", T("Dear [Recipient Name], thanks for your time. [Your Name]"), "hints", "Template placeholder left in"),
        ("hints/zero_width.txt", T("Meet at ten​ tomorrow‍."), "hints", "Hidden zero-width characters"),
        ("hints/Gemini_Generated_Image_ab12cd.jpg", PLAIN_JPEG, "hints", "Only the file name points to Gemini"),
        # none: must NOT be flagged (false-positive guards)
        ("none/plain_photo.jpg", PLAIN_JPEG, "none", "Ordinary photo, no metadata"),
        ("none/camera_photo.jpg", jpeg_with([(0xE1, xmp(b"xmp:CreatorTool='Canon EOS R6' tiff:Make='Canon'"))]), "none",
         "Camera photo"),
        ("none/photoshop.jpg", jpeg_with([(0xE1, xmp(b"xmp:CreatorTool='Adobe Photoshop 25.0 (Windows)'"))]), "none",
         "Edited in Photoshop, no AI label"),
        ("none/affinity_designer.png", png([text_chunk("Software", "Affinity Designer 2")]), "none",
         "Design app whose name contains 'Designer'"),
        ("none/plain.png", png(), "none", "Plain PNG"),
        ("none/word_plain.docx", docx("Agenda: budget, rota, AOB."), "none", "Ordinary Word document"),
        ("none/writer_pdf.pdf", pdf(b"LibreOffice 7.6"), "none", "Ordinary PDF"),
        ("none/shopping.txt", T("Milk, eggs, bread. Call Gran on Sunday."), "none", "Ordinary note"),
        ("none/talks_about_ai.txt", T("We compared ChatGPT, Claude and Gemini for the school project."), "none",
         "Text that only mentions AI tools"),
        ("none/certainly_mid.txt", T("We are certainly going. Sure, it might rain."), "none", "Chatbot words used normally"),
        ("none/bom.txt", "﻿Hello from Notepad.".encode("utf-8"), "none", "Text file with a byte-order mark"),
        ("none/brackets.txt", T("Array access: items[0] and dict[key]."), "none", "Square brackets that are not placeholders"),
        # robustness: broken files must not crash the check
        ("none/broken.png", b"\x89PNG\r\n\x1a\n\0\0\xff\xffIHDR", "none", "Truncated PNG"),
        ("none/broken.jpg", b"\xff\xd8\xff\xe1\x00", "none", "Truncated JPEG"),
        ("none/empty.txt", b"", "none", "Empty file"),
        ("none/not_really.docx", b"PK\x03\x04garbage", "none", "Corrupt Word file"),
    ]


# ---------- running ----------
def build(folder):
    for name, data, _exp, _why in cases():
        p = os.path.join(folder, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)


def run(folder, show=True):
    """Check every sample one by one (so one crash can't hide the others). Returns a list of failures."""
    fails, rows = [], []
    for name, _data, expected, why in cases():
        p = os.path.join(folder, name)
        try:
            got = aicontent.check_path(p, quiet=True, record=False)
            got = got[0]["verdict"] if got else "skipped"
        except Exception as e:  # a crash is a failure, not a stop
            got = f"crash: {type(e).__name__}: {e}"[:60]
        ok = got == expected
        rows.append((ok, name, expected, got, why))
        if not ok:
            fails.append((name, expected, got, why))
    if show:
        w = max(len(r[1]) for r in rows)
        for ok, name, exp, got, why in rows:
            print(f"  {'PASS' if ok else 'FAIL'}  {name.ljust(w)}  want {exp:<8} got {got:<8}  {why}")
        by = {}
        for ok, name, exp, *_ in rows:
            by.setdefault(exp, [0, 0])[0 if ok else 1] += 1
        print("\n  " + "   ".join(f"{k}: {v[0]}/{v[0] + v[1]}" for k, v in by.items()))
        fp = sum(1 for r in rows if r[2] == "none" and r[3] in ("labelled", "traces"))
        print(f"  False alarms (ordinary files called labelled/traces): {fp}")
        print(f"\n  {'ALL PASS' if not fails else f'{len(fails)} FAIL(S)'} - {len(rows)} samples")
    return fails


def speed(n):
    tmp = tempfile.mkdtemp(prefix="lookyai-speed-")
    try:
        cs = cases()
        for i in range(n):
            name, data, *_ = cs[i % len(cs)]
            with open(os.path.join(tmp, f"{i:05d}_{os.path.basename(name)}"), "wb") as f:
                f.write(data)
        t = time.perf_counter()
        res = aicontent.check_path(tmp, quiet=True, record=False)
        dt = time.perf_counter() - t
        print(f"  Speed: {len(res)} files in {dt:.2f} s ({len(res) / max(dt, 1e-9):.0f} files/s)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description="LookyAI test bed for DeezAI's AI-content check")
    ap.add_argument("--keep", metavar="DIR", help="build the samples in DIR and leave them there")
    ap.add_argument("--speed", type=int, metavar="N", help="also time a folder of N files")
    a = ap.parse_args(argv)
    folder = os.path.abspath(a.keep) if a.keep else tempfile.mkdtemp(prefix="lookyai-content-")
    print(f"LookyAI content test bed: {len(cases())} samples in {folder}\n")
    build(folder)
    try:
        fails = run(folder)
        if a.speed:
            speed(a.speed)
    finally:
        if not a.keep:
            shutil.rmtree(folder, ignore_errors=True)
    if a.keep:
        print(f"\n  Samples kept in {folder}. Try them in the app's \"Is it AI-made?\" card or:\n"
              f"  python -m deezai --ai-content \"{folder}\"")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
