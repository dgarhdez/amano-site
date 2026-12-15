#!/usr/bin/env python3
"""Check the built site before it's committed. build.py runs this last.

Fails on: a page in the repo that isn't in the sitemap, or a sitemap URL with
no page; a missing title, description or canonical; JSON-LD that doesn't
parse; hreflang that isn't reciprocal; a broken internal link; an image
without width, height or alt, or a guide image over 300 KB; a store link
without its campaign, or a tagged review link (Amano's own; other apps' store
pages carry no campaign); a script from another site, or a
tool page whose Content-Security-Policy doesn't block connections (connect-src
'none'). Guides also need their
"checked" line, a related guide once their hub has two, no price words in
the title, a headline equal to the H1 and a sitemap lastmod equal to their
dateModified.
"""
import html.parser
import json
import pathlib
import re
import sys
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://getamano.app/"
PRICE_WORDS = re.compile(r"€|\$|\d+[,.]\d\d|\b(gratis|precio|free|price)\b", re.I)


class Page(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.jsonld, self.text = [], [], {}
        self._capture = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag in ("title", "h1") or (tag == "script" and attrs.get("type") == "application/ld+json"):
            self._capture = "jsonld" if tag == "script" else tag
            self.text.setdefault(self._capture, "")

    def handle_endtag(self, tag):
        if self._capture == "jsonld" and tag == "script":
            self.jsonld.append(self.text.pop("jsonld"))
            self._capture = None
        elif tag == self._capture:
            self._capture = None

    def handle_data(self, data):
        if self._capture:
            self.text[self._capture] += data

    def find(self, tag, **match):
        return [a for t, a in self.tags if t == tag and all(a.get(k) == v for k, v in match.items())]


def file_for(url):
    """The file GitHub Pages serves for a site URL or root-relative path."""
    path = urllib.parse.urlsplit(url).path.lstrip("/")
    target = ROOT / path
    return target / "index.html" if path == "" or path.endswith("/") else target


def main():
    errors = []
    sitemap = dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>",
                              (ROOT / "sitemap.xml").read_text()))
    pages = {url: file_for(url) for url in sitemap}
    built = {p for p in ROOT.rglob("index.html")
             if not {".git", "src", "__pycache__"} & set(p.relative_to(ROOT).parts)}
    for orphan in sorted(built - set(pages.values())):
        errors.append(f"{orphan.relative_to(ROOT)}: not in sitemap.xml")

    parsed = {}
    for url, path in pages.items():
        if not path.exists():
            errors.append(f"{url}: in sitemap.xml but no page")
            continue
        page = Page()
        page.feed(path.read_text())
        parsed[url] = page
        where = str(path.relative_to(ROOT))
        if not page.text.get("title", "").strip():
            errors.append(f"{where}: no title")
        if not [m for m in page.find("meta", name="description") if m.get("content", "").strip()]:
            errors.append(f"{where}: no description")
        if [c.get("href") for c in page.find("link", rel="canonical")] != [url]:
            errors.append(f"{where}: canonical isn't {url}")
        blocks = []
        for raw in page.jsonld:
            try:
                blocks.append(json.loads(raw))
            except json.JSONDecodeError as error:
                errors.append(f"{where}: JSON-LD doesn't parse ({error})")
        for tag, attrs in page.tags:
            if tag == "img":
                if not all(k in attrs for k in ("width", "height", "alt")):
                    errors.append(f"{where}: image without width, height or alt: {attrs.get('src')}")
            href = attrs.get("href") if tag in ("a", "link") else attrs.get("src") if tag == "img" else None
            if not href:
                continue
            if "apps.apple.com" in href and "id6809212902" in href:
                review = "action=write-review" in href
                if review == ("ct=" in href):
                    errors.append(f"{where}: store link {'tagged' if review else 'without ct'}: {href}")
            elif href.startswith(BASE) or not re.match(r"[a-z]+:|#|//", href):
                target = file_for(urllib.parse.urljoin(url, href))
                if not target.exists():
                    errors.append(f"{where}: broken link {href}")
                elif "/guias/" in url and tag == "img" and target.stat().st_size > 300_000:
                    errors.append(f"{where}: image over 300 KB: {href}")
        scripts = [a.get("src") for t, a in page.tags if t == "script" and a.get("src")]
        for src in scripts:
            if re.match(r"[a-z]+:|//", src):
                errors.append(f"{where}: script from another site: {src}")
        if any("assets/tools/" in src for src in scripts):
            csp = " ".join(m.get("content", "") for m in page.find("meta", **{"http-equiv": "Content-Security-Policy"}))
            if "connect-src 'none'" not in csp:
                errors.append(f"{where}: a tool page without connect-src 'none'")
        article = next((b for b in blocks if b.get("@type") == "Article"), None)
        if article:
            h1 = " ".join(page.text.get("h1", "").split())
            if article.get("headline") != h1:
                errors.append(f"{where}: JSON-LD headline isn't the H1")
            if PRICE_WORDS.search(h1) or PRICE_WORDS.search(page.text.get("title", "")):
                errors.append(f"{where}: price word in the title")
            if article.get("dateModified") != sitemap[url]:
                errors.append(f"{where}: sitemap lastmod {sitemap[url]} isn't dateModified {article.get('dateModified')}")
            if not page.find("p", **{"class": "checked"}):
                errors.append(f"{where}: no checked line")
            hub = url.rstrip("/").rsplit("/", 1)[0] + "/"
            siblings = [u for u in pages if u.startswith(hub) and u not in (hub, url)]
            related = [i for i, (t, a) in enumerate(page.tags) if t == "nav" and a.get("class") == "related"]
            if siblings and (not related or not any(t == "a" for t, _ in page.tags[related[0]:])):
                errors.append(f"{where}: no related guide")

    for url, page in parsed.items():
        for alt in page.find("link", rel="alternate"):
            target = parsed.get(alt.get("href"))
            if alt.get("hreflang") != "x-default" and (
                    not target or url not in [a.get("href") for a in target.find("link", rel="alternate")]):
                errors.append(f"{url}: hreflang {alt.get('hreflang')} → {alt.get('href')} isn't reciprocal")

    for error in errors:
        print("check-site:", error, file=sys.stderr)
    if errors:
        sys.exit(1)
    print(f"check-site: {len(parsed)} pages OK")
    # A draft held for a release says so in a comment; the build names it until it's taken out.
    for url, path in pages.items():
        if path.exists() and "<!-- PROVISIONAL" in path.read_text():
            print(f"check-site: {url} is a provisional draft, not ready to publish")


if __name__ == "__main__":
    main()
