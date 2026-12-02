from __future__ import annotations
import os, sys, json, hashlib, re, html
from pathlib import Path
from html.parser import HTMLParser
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

SITE = "https://servis-remstroi.ru"
api = SiteFilesApiClient.from_environment()
out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)

class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
    def handle_data(self, data):
        if data and data.strip():
            self.parts.append(data.strip())

report = {
    "status": "started",
    "read_only": True,
    "database_modified": False,
    "database_accessed": False,
    "site_files_modified": False,
    "credentials_emitted": False,
    "files": {},
    "review_related_source_lines": {},
    "pages": {},
    "root_seo_files": {}
}

for path in ["pages/home.php", "includes/reviews-content.php", "pages/reviews.php"]:
    try:
        raw = api.read_bytes(path)
        text = raw.decode("utf-8-sig", errors="replace")
        report["files"][path] = {
            "exists": True,
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        }
        lines = text.splitlines()
        matches = []
        for i, line in enumerate(lines, 1):
            if re.search(r"review|отзыв|Анна|Сергей|Москов", line, re.I):
                matches.append({"line": i, "text": line[:1600]})
        report["review_related_source_lines"][path] = matches[:80]
    except Exception as exc:
        report["files"][path] = {"exists": False, "error_type": type(exc).__name__}
        report["review_related_source_lines"][path] = []

for path in ["robots.txt", "sitemap.xml", "sitemap_index.xml"]:
    try:
        if api.exists(path):
            meta = api.stat(path)
            report["root_seo_files"][path] = {
                "exists": True,
                "size": meta.get("size"),
                "sha256": api.hash(path).get("sha256")
            }
        else:
            report["root_seo_files"][path] = {"exists": False}
    except Exception as exc:
        report["root_seo_files"][path] = {"exists": None, "error_type": type(exc).__name__}

# Use Playwright's HTTP request client only; no Chromium executable is needed.
with sync_playwright() as p:
    request = p.request.new_context(ignore_https_errors=False, timeout=30000)
    for key, route in [
        ("homepage", "/"),
        ("contacts", "/kontakty/"),
        ("reviews", "/otzyvy/"),
        ("robots", "/robots.txt"),
        ("sitemap", "/sitemap.xml"),
        ("sitemap_index", "/sitemap_index.xml")
    ]:
        try:
            response = request.get(SITE + route)
            body = response.text()
            parser = VisibleText()
            parser.feed(body)
            text = " ".join(parser.parts)
            matches = []
            for match in re.finditer(r"Анна|Сергей|Московской области|отличн|ремонтировали", text, re.I):
                a=max(0,match.start()-220); b=min(len(text),match.end()+500)
                excerpt=text[a:b]
                if not any(excerpt in x for x in matches):
                    matches.append(excerpt)
            report["pages"][key] = {
                "route": route,
                "http": response.status,
                "title": (re.search(r"<title[^>]*>(.*?)</title>", body, re.I|re.S).group(1).strip() if re.search(r"<title[^>]*>(.*?)</title>", body, re.I|re.S) else None),
                "review_text_matches": matches[:20],
                "body_text_chars": len(text),
                "body_text_excerpt": text[:1800] if key in {"homepage","reviews"} else None,
            }
        except Exception as exc:
            report["pages"][key] = {"route": route, "error_type": type(exc).__name__, "error": str(exc)[:500]}
    request.dispose()

report["status"] = "success"
(out / "contacts-review-source-audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("CONTACTS_REVIEW_SOURCE_AUDIT=SUCCESS")
print(json.dumps(report, ensure_ascii=False, indent=2))
