from __future__ import annotations
import json, os, sys
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
from playwright.sync_api import sync_playwright

SITE="https://servis-remstroi.ru"
api=SiteFilesApiClient.from_environment()
hero_source=api.read_bytes("includes/page-hero.php").decode("utf-8")
chrome=Path(os.environ.get("ProgramFiles",r"C:\Program Files"))/"Google"/"Chrome"/"Application"/"chrome.exe"
if not chrome.exists(): chrome=Path(os.environ.get("ProgramFiles(x86)",r"C:\Program Files (x86)"))/"Google"/"Chrome"/"Application"/"chrome.exe"
launch={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage"]}
if chrome.exists(): launch["executable_path"]=str(chrome)
with sync_playwright() as p:
    browser=p.chromium.launch(**launch)
    page=browser.new_page(viewport={"width":1440,"height":1000})
    response=page.goto(SITE+"/nashi-raboty/",wait_until="domcontentloaded",timeout=90000)
    if response is None or response.status!=200: raise RuntimeError("Portfolio did not return HTTP 200.")
    result={
      "http_status":response.status,
      "h1_count":page.locator("h1").count(),
      "h1_texts":page.locator("h1").all_text_contents(),
      "h2_count":page.locator("h2").count(),
      "h2_texts":page.locator("h2").all_text_contents(),
      "title":page.title(),
      "description":page.locator('meta[name="description"]').get_attribute("content"),
      "page1_photos":page.locator(".ow-card").count(),
      "primary_nav_link":page.locator('#primary-nav > a[href="/nashi-raboty/"]').count(),
      "services_dropdown_link":page.locator(".mega-menu-works-link").count(),
      "footer_nav_link":page.locator('.footer-nav a[href="/nashi-raboty/"]').count(),
      "site_files_modified":False,
      "database_modified":False,
    }
    browser.close()
result["page_hero_source"]=hero_source
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True,exist_ok=True)
(out/"portfolio-semantic-final-check.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print("PORTFOLIO_SEMANTIC_CHECK=SUCCESS")
print(json.dumps(result,ensure_ascii=False,indent=2))
