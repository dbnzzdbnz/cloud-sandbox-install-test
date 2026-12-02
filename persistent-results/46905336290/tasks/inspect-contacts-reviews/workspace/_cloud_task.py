from __future__ import annotations
import json, os, re, sys, shutil
from pathlib import Path
from urllib.parse import urlparse
import requests
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

SITE = "https://servis-remstroi.ru"
api = SiteFilesApiClient.from_environment()
art = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
art.mkdir(parents=True, exist_ok=True)
report = {
    "status": "started",
    "read_only": True,
    "database_modified": False,
    "site_files_modified": False,
    "credentials_emitted": False,
}
def read_text(path):
    try:
        raw = api.read_bytes(path)
        return raw.decode("utf-8-sig", errors="replace")
    except Exception as exc:
        return None

# Read-only API preflight
caps = api.handler_capabilities()
ping = api.ping()
features = api.capabilities(refresh=True).get("features", {})
report["site_handler"] = {
    "reachable": bool(ping),
    "features": sorted(k for k, v in features.items() if v is True),
    "database_feature_enabled": features.get("database") is True,
}

# Inventory only relevant existing site files; no filesystem writes.
relevant = {}
for folder in ["pages", "includes", "assets/css", "assets/js", "otzyvy", "video-otzyvy", "kontakty", "contacts"]:
    try:
        entries = api.walk_all(folder, limit=500, max_depth=4, max_entries=3000, include_hidden=False)
    except Exception:
        entries = []
    for item in entries:
        path = item.get("path", "")
        if item.get("type") == "file" and path.lower().endswith((".php", ".css", ".js")):
            relevant[path] = {"size": item.get("size")}
report["relevant_files"] = sorted(relevant)

targets = [
    "pages/home.php", "pages/reviews.php", "pages/contacts.php", "pages/contact.php",
    "pages/contacts-page.php", "pages/video-testimonials.php",
    "includes/header.php", "includes/footer.php", "includes/head.php",
    "includes/after-footer.php", "includes/page-hero.php",
    "otzyvy/index.php", "kontakty/index.php", "contacts/index.php"
]
source = {}
for path in targets:
    txt = read_text(path)
    if txt is not None:
        source[path] = {
            "bytes": len(txt.encode("utf-8")),
            "text": txt[:45000] if path in ["pages/home.php", "pages/reviews.php", "pages/contacts.php", "pages/contact.php", "includes/header.php", "includes/footer.php"] else txt[:12000],
        }
report["source_files"] = source

# Browser: capture all visible review text blocks on the homepage and inspect existing routes.
chrome = shutil.which("chrome") or shutil.which("chrome.exe")
if not chrome:
    for candidate in [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
    ]:
        if Path(candidate).exists():
            chrome = candidate
            break
if not chrome:
    raise RuntimeError("Chrome executable was not found for browser QA.")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, executable_path=chrome, args=["--no-sandbox", "--disable-dev-shm-usage"])
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    errors, failures, bad_responses = [], [], []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("requestfailed", lambda req: failures.append({"url": req.url, "failure": req.failure}))
    page.on("response", lambda resp: bad_responses.append({"url": resp.url, "status": resp.status}) if resp.status >= 400 and urlparse(resp.url).netloc.endswith("servis-remstroi.ru") else None)

    home_response = page.goto(SITE + "/", wait_until="networkidle", timeout=90000)
    page.wait_for_timeout(300)
    home_data = page.evaluate("""() => {
      const norm = s => (s || '').replace(/\\\\s+/g, ' ').trim();
      const anchors = [...document.querySelectorAll('a[href]')].map(a => ({
        text: norm(a.innerText || a.getAttribute('aria-label') || ''),
        href: a.getAttribute('href'),
        absolute: a.href
      }));
      const candidates = [...document.querySelectorAll('section, article, [class], [id]')].filter(el => {
        const key = ((el.id || '') + ' ' + (typeof el.className === 'string' ? el.className : '')).toLowerCase();
        return /review|testimonial|otzyv|отзыв/.test(key);
      });
      const blocks = [];
      const seen = new Set();
      for (const el of candidates) {
        const text = norm(el.innerText);
        if (!text || text.length < 25 || text.length > 7000) continue;
        const key = text.slice(0, 500);
        if (seen.has(key)) continue;
        seen.add(key);
        blocks.push({tag: el.tagName, id: el.id || '', className: typeof el.className === 'string' ? el.className : '', text});
      }
      const headings = [...document.querySelectorAll('h1,h2,h3,h4')].filter(h => /отзыв/i.test(h.innerText)).map(h => ({
        text: norm(h.innerText),
        parentText: norm(h.parentElement?.parentElement?.innerText || h.parentElement?.innerText || '')
      }));
      return {
        title: document.title,
        h1: [...document.querySelectorAll('h1')].map(x => norm(x.innerText)),
        anchors,
        reviewBlocks: blocks.slice(0,80),
        reviewHeadings: headings,
        bodyText: norm(document.body.innerText).slice(0,30000)
      };
    }""")
    route_results = {}
    routes = ["/kontakty/", "/contacts/", "/otzyvy/", "/video-otzyvy/"]
    for route in routes:
        r = page.goto(SITE + route, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(250)
        route_results[route] = {
            "http_status": r.status if r else None,
            "title": page.title(),
            "h1": page.locator("h1").all_text_contents()[:5],
            "canonical": page.locator('link[rel="canonical"]').get_attribute("href") if page.locator('link[rel="canonical"]').count() else None,
            "forms": page.locator("form").count(),
            "body_excerpt": page.locator("body").inner_text()[:2500],
            "links": page.locator("a[href]").evaluate_all("(xs) => xs.map(a => ({text:(a.innerText||a.getAttribute('aria-label')||'').trim(), href:a.getAttribute('href')}))")
        }
    browser.close()

report["homepage"] = {
    "http_status": home_response.status if home_response else None,
    "data": home_data
}
report["routes"] = route_results
report["browser_errors"] = errors
report["request_failures"] = failures[:100]
report["http_errors"] = bad_responses[:100]

# Save the full report only as a task artifact, not into the website.
(art / "contacts-reviews-readonly-inventory.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("CONTACTS_REVIEWS_READ_ONLY_INVENTORY=SUCCESS")
print(json.dumps({
    "homepage_http": report["homepage"]["http_status"],
    "homepage_review_heading_count": len(home_data.get("reviewHeadings", [])),
    "homepage_review_blocks": len(home_data.get("reviewBlocks", [])),
    "routes": {k: {"http_status": v["http_status"], "h1": v["h1"]} for k, v in route_results.items()},
    "relevant_file_count": len(relevant),
    "browser_errors": errors,
    "same_site_http_errors": bad_responses[:30],
    "read_only": True
}, ensure_ascii=False, indent=2))
if report["homepage"]["http_status"] != 200:
    raise RuntimeError("Homepage did not return HTTP 200.")
if errors:
    raise RuntimeError("Browser JavaScript errors were detected during read-only inspection.")
