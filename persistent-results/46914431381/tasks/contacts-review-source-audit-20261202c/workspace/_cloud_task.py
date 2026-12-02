from __future__ import annotations
import os, sys, json, hashlib, re
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient, SiteFileNotFoundError

SITE = "https://servis-remstroi.ru"
api = SiteFilesApiClient.from_environment()
out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)

report = {
    "status": "success",
    "read_only": True,
    "database_modified": False,
    "database_accessed": False,
    "site_files_modified": False,
    "credentials_emitted": False,
    "files": {},
    "review_related_source_lines": {},
    "homepage_dom": {},
    "reviews_dom": {},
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
                matches.append({"line": i, "text": line[:1200]})
        report["review_related_source_lines"][path] = matches[:80]
    except SiteFileNotFoundError:
        report["files"][path] = {"exists": False}
        report["review_related_source_lines"][path] = []

for path in ["robots.txt", "sitemap.xml", "sitemap_index.xml"]:
    try:
        meta = api.stat(path)
        report["root_seo_files"][path] = {
            "exists": True,
            "size": meta.get("size"),
            "sha256": api.hash(path).get("sha256")
        }
    except SiteFileNotFoundError:
        report["root_seo_files"][path] = {"exists": False}

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    for key, route in [("homepage", "/"), ("reviews", "/otzyvy/")]:
        response = page.goto(SITE + route, wait_until="domcontentloaded", timeout=30000)
        data = page.evaluate("""() => {
          const body = document.body ? document.body.innerText : '';
          const nodes = [...document.querySelectorAll('article, section, li, div, blockquote')]
            .filter(el => /отзыв|Анна|Сергей|Московской области/i.test(el.innerText || ''))
            .filter(el => (el.innerText || '').trim().length > 30)
            .map(el => ({tag:el.tagName, cls:String(el.className || '').slice(0,180), text:(el.innerText || '').trim().slice(0,1800)}))
            .slice(0,40);
          return {title:document.title, h1:[...document.querySelectorAll('h1')].map(x=>x.innerText), reviewNodes:nodes, bodyText:body.slice(0,12000)};
        }""")
        report[key + "_dom"] = {"http": response.status if response else None, **data}
    browser.close()

(out / "contacts-review-source-audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("CONTACTS_REVIEW_SOURCE_AUDIT=SUCCESS")
print(json.dumps(report, ensure_ascii=False, indent=2))
