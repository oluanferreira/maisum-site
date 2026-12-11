"""Offline SEO audit for sitemap pages. No crawling, credentials, or publication.
Usage: python tests/seo_audit.py [--compare path/to/previous-report.json]
Outputs stable JSON containing file SHA-256, metadata issues and drift metrics.
"""
import argparse
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://appmaisum.com.br"
NS = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.h1_count = 0
        self.description = ""
        self.robots = ""
        self.canonical = ""
        self.links = []
        self.images = []
        self.schemas = []
        self._title = False
        self._body = False
        self.body_text = []
        self._json = False
        self._json_text = ""
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "body":
            self._body = True
        elif tag == "title":
            self._title = True
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "meta":
            name = a.get("name", "").lower()
            if name in ("description", "robots"):
                setattr(self, name, a.get("content", ""))
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href", "")
        elif tag == "a" and "href" in a:
            self.links.append(a["href"])
        elif tag == "img":
            self.images.append(a)
        elif tag == "script" and a.get("type") == "application/ld+json":
            self._json = True
            self._json_text = ""

    def handle_data(self, data):
        if self._title:
            self.title += data
        if self._json:
            self._json_text += data
        elif self._body:
            self.body_text.append(data)

    def handle_endtag(self, tag):
        if tag == "body":
            self._body = False
        elif tag == "title":
            self._title = False
        elif tag == "script" and self._json:
            self._json = False
            try:
                self.schemas.append(json.loads(self._json_text))
            except json.JSONDecodeError:
                self.schemas.append(None)


def route_file(url):
    p = urlsplit(url)
    assert p.scheme == "https" and p.netloc == "appmaisum.com.br" and not p.query and not p.fragment, url
    return ROOT / p.path.lstrip("/") / "index.html"


def schema_types(schemas):
    types = []
    for node in schemas:
        if isinstance(node, dict):
            for child in node.get("@graph", [node]):
                if isinstance(child, dict) and child.get("@type"):
                    types.append(child["@type"])
    return types


def route_path(link):
    u = urlsplit(link)
    if u.netloc and u.netloc != "appmaisum.com.br":
        return None
    if u.scheme and u.scheme not in ("http", "https"):
        return None
    if not u.path.startswith("/"):
        return None
    return u.path.rstrip("/") or "/"


def audit():
    sitemap = ET.parse(ROOT / "sitemap.xml")
    urls = [x.text.strip() for x in sitemap.findall("s:url/s:loc", NS)]
    errors = []
    if len(set(urls)) != len(urls):
        errors.append("duplicate sitemap URL")
    pages = []
    inbound = Counter()
    for url in urls:
        file = route_file(url)
        if not file.is_file():
            errors.append(f"{url}: source missing")
            continue
        raw = file.read_bytes()
        page = Page(raw.decode("utf-8"))
        types = schema_types(page.schemas)
        if not page.title.strip() or not page.description.strip():
            errors.append(f"{url}: title/description missing")
        if page.h1_count != 1:
            errors.append(f"{url}: expected one H1")
        if page.canonical != url:
            errors.append(f"{url}: canonical mismatch")
        if "noindex" in page.robots.lower():
            errors.append(f"{url}: sitemap contains noindex page")
        if None in page.schemas:
            errors.append(f"{url}: invalid JSON-LD")
        body = " ".join(" ".join(page.body_text).split())
        for item in page.schemas:
            if not isinstance(item, dict):
                continue
            for node in item.get("@graph", [item]):
                if node.get("@type") == "FAQPage":
                    for q in node.get("mainEntity", []):
                        question = " ".join(q.get("name", "").split())
                        answer = " ".join(q.get("acceptedAnswer", {}).get("text", "").split())
                        if not question or not answer or question not in body or answer not in body:
                            errors.append(f"{url}: FAQ markup not represented in page text")
        targets = set(filter(None, map(route_path, page.links)))
        path = urlsplit(url).path.rstrip("/") or "/"
        for target in targets - {path}:
            inbound[target] += 1
        large_images = []
        for image in page.images:
            src = image.get("src", "")
            if src.startswith("/") and not src.startswith("//"):
                local = ROOT / urlsplit(src).path.lstrip("/")
                if local.is_file() and local.stat().st_size > 500_000:
                    large_images.append({"src": src, "bytes": local.stat().st_size})
        pages.append({
            "url": url, "sha256": sha256(raw).hexdigest(),
            "title": page.title.strip(), "description": page.description,
            "canonical": page.canonical, "robots": page.robots,
            "h1_count": page.h1_count, "schema_types": types,
            "internal_routes": sorted(targets), "image_count": len(page.images),
            "large_referenced_images": large_images,
            "images_without_alt_attribute": sum("alt" not in a for a in page.images),
        })
    for key in ("title", "description"):
        vals = Counter(x[key] for x in pages if x[key])
        errors.extend(f"duplicate {key}: {v}" for v, count in vals.items() if count > 1)
    for page in pages:
        path = urlsplit(page["url"]).path.rstrip("/") or "/"
        page["inbound_pages"] = inbound[path]
    return {"sitemap_sha256": sha256((ROOT / "sitemap.xml").read_bytes()).hexdigest(),
            "sitemap_url_count": len(urls), "pages": pages, "errors": errors}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    report = audit()
    if args.compare:
        previous = json.loads(args.compare.read_text())
        old = {p["url"]: p["sha256"] for p in previous["pages"]}
        current = {p["url"]: p["sha256"] for p in report["pages"]}
        report["drift"] = {
            "added": sorted(current.keys() - old.keys()),
            "removed": sorted(old.keys() - current.keys()),
            "changed": sorted(u for u in old.keys() & current.keys() if old[u] != current[u]),
        }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return bool(report["errors"])


if __name__ == "__main__":
    raise SystemExit(main())
