# Copyright (c) 2026 elecloud9. Licensed under the PolyForm Noncommercial License 1.0.0 - see LICENSE.
"""Turn a saved web page into a clean article: the words and pictures only.

Used by the Reading list when the user saves an offline copy of one article. Scripts, frames, forms, adverts,
trackers, cookie banners, share buttons and "related stories" are dropped; what is left is rebuilt from an allow-list
of plain tags (paragraphs, headings, lists, quotes, tables, code, pictures, links), with every bit of text escaped.
Nothing from the page can run, and pictures are referred to by number so they can be stored and shown locally.

Standard library only, so the packaged program and the .pyz need nothing extra.
"""
import html
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

# whole elements (and everything inside them) that are never part of the article
DROP = {"script", "style", "noscript", "iframe", "frame", "frameset", "object", "embed", "applet", "svg", "math", "canvas",
        "form", "button", "input", "select", "textarea", "option", "label", "nav", "aside", "footer", "template", "dialog",
        "audio", "video", "source", "track", "map", "area", "link", "meta", "base", "head", "title", "picture-source"}
VOID = {"br", "hr", "img", "wbr", "input", "meta", "link", "source", "track", "area", "base", "col", "embed", "param"}
KEEP = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "blockquote", "pre", "code", "table", "thead", "tbody",
        "tfoot", "tr", "th", "td", "caption", "figure", "figcaption", "img", "a", "strong", "em", "b", "i", "u", "br", "hr",
        "sup", "sub", "dl", "dt", "dd", "mark", "small", "s", "q", "cite", "abbr", "time", "kbd"}
BLOCK = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "blockquote", "pre", "table", "figure", "dl", "hr"}
RENAME = {"h1": "h2", "b": "strong", "i": "em"}                       # the reader view's own title is the only h1
# class or id words that mark page furniture rather than the article
JUNK = re.compile(r"(?:^|[\s_\-])(ads?|advert\w*|sponsor\w*|promo\w*|cookie\w*|consent|gdpr|banner|newsletter|subscribe\w*|"
                  r"social|share|sharing|related|recommend\w*|comments?|popup|modal|overlay|outbrain|taboola|paywall|"
                  r"signup|sign-up|breadcrumbs?|skip-link|visually-hidden|sr-only|byline-social|most-read|trending)(?:$|[\s_\-])", re.I)
MAX_IMAGES = 30


class _Node:
    __slots__ = ("tag", "attrs", "kids", "parent")

    def __init__(self, tag, attrs, parent):
        self.tag, self.attrs, self.kids, self.parent = tag, attrs, [], parent


class _Tree(HTMLParser):
    """A small, forgiving DOM: enough to find the article and rebuild it."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = _Node("root", {}, None)
        self.cur = self.root
        self.skip = 0                       # inside a dropped element
        self.meta, self.title, self._in_title = {}, "", False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta":
            key = (a.get("property") or a.get("name") or a.get("itemprop") or "").lower()
            if key and a.get("content"):
                self.meta.setdefault(key, a["content"])
            return
        if tag == "link" and "canonical" in a.get("rel", "").lower() and a.get("href"):
            self.meta.setdefault("canonical", a["href"])
            return
        if tag == "title":
            self._in_title = True
            return
        if self.skip:
            if tag not in VOID:
                self.skip += 1
            return
        junk = tag not in ("html", "body", "main", "article") and JUNK.search(a.get("class", "") + " " + a.get("id", ""))
        if tag in DROP or junk or a.get("aria-hidden") == "true" or "hidden" in a or "display:none" in a.get("style", "").replace(" ", ""):
            if tag not in VOID:
                self.skip = 1
            return
        n = _Node(tag, a, self.cur)
        self.cur.kids.append(n)
        if tag not in VOID:
            self.cur = n

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and not self.skip and self.cur.tag == tag:
            self.cur = self.cur.parent

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
            return
        if self.skip:
            if tag not in VOID:
                self.skip -= 1
            return
        n = self.cur
        while n is not self.root and n.tag != tag:     # forgive tags that were never closed
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self.skip:
            self.cur.kids.append(data)


def _text(n):
    return "".join(k if isinstance(k, str) else _text(k) for k in n.kids)


def _walk(n):
    for k in n.kids:
        if not isinstance(k, str):
            yield k
            yield from _walk(k)


def _root(tree):
    """The part of the page that holds the article: the biggest <article>, else <main>, else the block with most text."""
    nodes = list(_walk(tree.root))
    for tag in ("article", "main"):
        found = [n for n in nodes if n.tag == tag or (n.attrs.get("role") == tag)]
        if found:
            best = max(found, key=lambda n: len(_text(n)))
            if len(_text(best).split()) >= 60:
                return best
    score = {}
    for p in (n for n in nodes if n.tag in ("p", "pre", "blockquote", "li")):
        t = len(" ".join(_text(p).split()))
        if t < 25:
            continue
        par = p.parent
        if par is not None:
            score[id(par)] = score.get(id(par), (par, 0))[0], score.get(id(par), (par, 0))[1] + t
            if par.parent is not None:
                g = par.parent
                score[id(g)] = g, score.get(id(g), (g, 0))[1] + t / 2
    if not score:
        return tree.root
    return max(score.values(), key=lambda x: x[1])[0]


def _img_src(a, base):
    src = a.get("src", "")
    for alt in ("data-src", "data-lazy-src", "data-original"):
        if a.get(alt) and (not src or src.startswith("data:")):
            src = a[alt]
    if (not src or src.startswith("data:")) and (a.get("srcset") or a.get("data-srcset")):
        src = (a.get("srcset") or a.get("data-srcset")).split(",")[0].strip().split(" ")[0]
    if not src or src.startswith("data:"):
        return None
    try:
        if int(a.get("width") or 99) <= 2 or int(a.get("height") or 99) <= 2:     # tracking pixels
            return None
    except ValueError:
        pass
    u = urljoin(base, src)
    return u if urlparse(u).scheme in ("http", "https") else None


class _Writer:
    def __init__(self, base):
        self.base, self.images, self.out = base, [], []

    def node(self, n):
        if isinstance(n, str):
            self.out.append(html.escape(n, quote=False))
            return
        tag = n.tag
        if tag == "img":
            u = _img_src(n.attrs, self.base)
            if u and len(self.images) < MAX_IMAGES:
                self.images.append(u)
                alt = html.escape(" ".join(n.attrs.get("alt", "").split())[:300])
                self.out.append(f'<img data-dz="{len(self.images) - 1}" alt="{alt}">')
            return
        if tag not in KEEP:                               # div, section, span and the like: keep what is inside
            self.kids(n)
            if tag in ("div", "section", "header", "article", "main"):
                self.out.append("\n")
            return
        if tag in BLOCK - {"hr"} and tag != "pre" and not _text(n).strip() and not any(not isinstance(k, str) and k.tag == "img" for k in _walk(n)):
            return                                        # empty paragraphs and headings
        t = RENAME.get(tag, tag)
        attrs = ""
        if tag == "a":
            href = urljoin(self.base, n.attrs.get("href", ""))
            if urlparse(href).scheme in ("http", "https"):
                attrs = f' href="{html.escape(href)}"'
            else:
                self.kids(n)
                return
        elif tag in ("td", "th"):
            for k in ("colspan", "rowspan"):
                v = n.attrs.get(k, "")
                if v.isdigit() and 1 < int(v) < 50:
                    attrs += f' {k}="{v}"'
        if tag in ("br", "hr"):
            self.out.append(f"<{t}>")
            return
        self.out.append(f"<{t}{attrs}>")
        self.kids(n)
        self.out.append(f"</{t}>")

    def kids(self, n):
        for k in n.kids:
            self.node(k)


def clean(page_html, url):
    """{title, author, publisher, published, canonical, html, text, words, images}. html uses only allow-listed tags;
    each picture is <img data-dz="N"> where N indexes images (absolute http(s) addresses to fetch)."""
    t = _Tree()
    try:
        t.feed(page_html)
        t.close()
    except (AssertionError, ValueError):
        pass
    m = t.meta
    root = _root(t)
    w = _Writer(url)
    w.kids(root)
    body = re.sub(r"\n{2,}", "\n", "".join(w.out)).strip()
    text = " ".join(_text(root).split())
    title = " ".join((m.get("og:title") or m.get("twitter:title") or t.title or "").split())[:300]
    author = m.get("author") or m.get("article:author") or m.get("parsely-author") or m.get("dc.creator") or ""
    if author.startswith(("http://", "https://")):
        author = ""                                       # some sites put a profile link here
    canon = m.get("og:url") or m.get("canonical") or ""
    canon = urljoin(url, canon) if canon else ""
    return {"title": title, "author": " ".join(author.split())[:200],
            "publisher": " ".join((m.get("og:site_name") or m.get("application-name") or "").split())[:120],
            "published": (m.get("article:published_time") or m.get("datepublished") or m.get("date") or m.get("dc.date") or "")[:40],
            "canonical": canon if urlparse(canon).scheme in ("http", "https") else "",
            "html": body, "text": text, "words": len(text.split()), "images": w.images}
