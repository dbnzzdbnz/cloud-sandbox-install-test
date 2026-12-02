import os,sys,shutil,json
from pathlib import Path
from playwright.sync_api import sync_playwright
base="https://servis-remstroi.ru"
chrome=shutil.which("chrome") or shutil.which("chrome.exe")
if not chrome:
    for pth in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if Path(pth).exists(): chrome=pth; break
if not chrome: raise RuntimeError("Chrome not found")
report={"paths":{},"all_404":[],"request_failures":[],"page_errors":[]}
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome)
    page=browser.new_page(viewport={"width":1440,"height":900})
    current={"path":"/"}
    page.on("response",lambda r: report["all_404"].append({"page":current["path"],"status":r.status,"url":r.url,"type":r.request.resource_type}) if r.status>=400 else None)
    page.on("requestfailed",lambda req: report["request_failures"].append({"page":current["path"],"url":req.url,"failure":req.failure}))
    page.on("pageerror",lambda e: report["page_errors"].append({"page":current["path"],"error":str(e)}))
    for path in ["/","/otzyvy/","/video-otzyvy/","/nashi-raboty/"]:
        current["path"]=path
        response=page.goto(base+path,wait_until="networkidle",timeout=60000)
        page.wait_for_timeout(600)
        report["paths"][path]={"http":response.status if response else None,"title":page.title(),"stylesheets":page.locator('link[rel="stylesheet"]').evaluate_all("(xs)=>xs.map(x=>({href:x.href,sheet:!!x.sheet}))")}
        if path=="/video-otzyvy/":
            imgs=page.locator(".vt-card-visual img").evaluate_all("(xs)=>xs.map(x=>({src:x.src,complete:x.complete,width:x.naturalWidth}))")
            report["paths"][path]["poster_count"]=len(imgs)
            report["paths"][path]["posters_loaded"]=sum(1 for x in imgs if x["width"]>0)
    browser.close()
report["status"]="success" if not report["page_errors"] else "failed"
print(json.dumps(report,ensure_ascii=False,indent=2))
