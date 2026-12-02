import os, sys, json, re
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api = SiteFilesApiClient.from_environment()
selected = [
 "includes/head.php","includes/after-footer.php","includes/footer.php",
 "includes/bootstrap.php","index.php","pages/home.php","pages/contacts.php","pages/reviews.php"
]
files = {}
for path in selected:
    try:
        raw = api.read_bytes(path)
        files[path] = raw.decode("utf-8-sig")
    except Exception as exc:
        files[path] = "READ_ERROR: " + type(exc).__name__ + ": " + str(exc)
    if path == "includes/head.php":
        pass
search_terms = ["mc.yandex.ru","metrika","ym(114836291","googletagmanager","google-analytics"]
matches = {term: [p for p,t in files.items() if isinstance(t,str) and term.lower() in t.lower()] for term in search_terms}
pages = [
 "https://servis-remstroi.ru/",
 "https://servis-remstroi.ru/kontakty/",
 "https://servis-remstroi.ru/otzyvy/",
 "https://servis-remstroi.ru/uslugi/",
 "https://servis-remstroi.ru/privacy/",
]
browser_results = []
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width":1280,"height":900})
    for url in pages:
        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=45000)
            data = page.evaluate("""() => ({
              title: document.title,
              headScripts: Array.from(document.scripts).map(s=>s.src).filter(s=>/mc\\.yandex\\.ru|tag\\.js\\?id=114836291/i.test(s)),
              yandexNodes: document.querySelectorAll('script[src*="mc.yandex.ru"],img[src*="mc.yandex.ru/watch"],iframe[src*="mc.yandex.ru"]').length,
              counterIdText: document.documentElement.innerHTML.includes('114836291'),
              headEnd: document.head ? document.head.innerHTML.slice(-450) : ''
            })""")
            browser_results.append({"url":url,"status":response.status if response else None,**data})
        except Exception as exc:
            browser_results.append({"url":url,"error":type(exc).__name__+": "+str(exc)})
    browser.close()
out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)
report = {"selected_files":files,"matches":matches,"browser_results":browser_results}
(out/"preinstall_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
for path,text in files.items():
    if path in ("includes/head.php","includes/after-footer.php","index.php","includes/bootstrap.php"):
        print("\n===== "+path+" =====\n"+text[:18000])
print("\n===== MATCHES =====\n"+json.dumps(matches,ensure_ascii=False,indent=2))
print("\n===== BROWSER =====\n"+json.dumps(browser_results,ensure_ascii=False,indent=2))
