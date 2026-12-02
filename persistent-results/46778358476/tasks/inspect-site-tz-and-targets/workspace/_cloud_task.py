import os,sys,json,re,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
client=SiteFilesApiClient.from_environment()
root=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
root.mkdir(parents=True,exist_ok=True)
target="https://servis-remstroi.ru/TZ-NAPOLNENIE-STRANITS.html?utm_source=chatgpt.com"
chrome=shutil.which("chrome") or shutil.which("chrome.exe")
if not chrome:
    for c in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if Path(c).exists(): chrome=c; break
if not chrome: raise RuntimeError("Chrome not found")
report={"url":target,"browser":{},"source_inventory":{}}
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome)
    page=browser.new_page(viewport={"width":1440,"height":1200})
    responses=[]
    failed=[]
    page.on("response",lambda r: responses.append({"status":r.status,"url":r.url,"type":r.request.resource_type}) if r.status>=400 else None)
    page.on("requestfailed",lambda q: failed.append({"url":q.url,"failure":q.failure}))
    response=page.goto(target,wait_until="networkidle",timeout=60000)
    page.wait_for_timeout(1500)
    report["browser"]={
        "http":response.status if response else None,
        "final_url":page.url,
        "title":page.title(),
        "meta_description":page.locator('meta[name="description"]').get_attribute("content"),
        "h1":page.locator("h1").all_text_contents(),
        "h2":page.locator("h2").all_text_contents(),
        "body_text":page.locator("body").inner_text()[:60000],
        "links":page.locator("a[href]").evaluate_all("(xs)=>xs.map(x=>({text:(x.innerText||x.getAttribute('aria-label')||'').trim(),href:x.href})).filter(x=>x.text||x.href)"),
        "images":page.locator("img").evaluate_all("(xs)=>xs.map(x=>({src:x.currentSrc||x.src,alt:x.alt,width:x.naturalWidth,height:x.naturalHeight}))"),
        "tables":page.locator("table").evaluate_all("(xs)=>xs.map(x=>x.innerText)"),
        "screenshots":None,
        "http_errors":responses,
        "failed_requests":failed
    }
    page.screenshot(path=str(root/"technical-specification.png"),full_page=True)
    (root/"technical-specification.html").write_text(page.content(),encoding="utf-8")
    (root/"technical-specification.txt").write_text(report["browser"]["body_text"],encoding="utf-8")
    report["browser"]["screenshots"]="technical-specification.png"
    # Check current site routes and content inventory.
    for url in [
        "https://servis-remstroi.ru/uslugi/",
        "https://servis-remstroi.ru/uslugi/fundamentnye-raboty/zalivka-fundamentov/",
        "https://servis-remstroi.ru/nashi-raboty/",
        "https://servis-remstroi.ru/otzyvy/"
    ]:
        pg=browser.new_page(viewport={"width":1280,"height":900})
        r=pg.goto(url,wait_until="domcontentloaded",timeout=45000)
        report["source_inventory"][url]={
            "http":r.status if r else None,
            "title":pg.title(),
            "h1":pg.locator("h1").all_text_contents(),
            "h2":pg.locator("h2").all_text_contents()[:40],
            "body_text":pg.locator("body").inner_text()[:6000]
        }
        pg.close()
    browser.close()

# Inspect source tree folders with expected existing page/code conventions.
tree=client.walk_all("",limit=500,max_depth=5,max_entries=25000)
php=[x.get("path","") for x in tree if str(x.get("path","")).lower().endswith((".php",".html"))]
images=[x.get("path","") for x in tree if str(x.get("path","")).lower().endswith((".jpg",".jpeg",".png",".webp"))]
report["source_inventory"]["site_files"]={
    "php_html_count":len(php),
    "php_html_paths":php[:500],
    "image_count":len(images),
    "image_paths":images[:1200]
}
(root/"site-and-spec-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps({"spec":report["browser"],"source_pages":report["source_inventory"].keys(),"php_html_count":len(php),"image_count":len(images)},ensure_ascii=False,indent=2))
if report["browser"]["http"]!=200:
    raise RuntimeError("Could not retrieve technical specification page")
