import os,sys,shutil,json
from pathlib import Path
from playwright.sync_api import sync_playwright
base="https://servis-remstroi.ru"
chrome=shutil.which("chrome") or shutil.which("chrome.exe")
if not chrome:
    for x in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if Path(x).exists():chrome=x;break
report={"desktop":{},"mobile":{}}
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome)
    for name,vp in [("desktop",{"width":1440,"height":900}),("mobile",{"width":390,"height":844})]:
        page=browser.new_page(viewport=vp)
        cdp=page.context.new_cdp_session(page)
        cdp.send("Network.enable")
        pending={}
        events={"requests":[],"responses":[],"failures":[],"console":[]}
        cdp.on("Network.requestWillBeSent",lambda e:pending.__setitem__(e["requestId"],{"url":e["request"]["url"],"type":e["type"]}))
        cdp.on("Network.responseReceived",lambda e:events["responses"].append({"url":e["response"]["url"],"status":e["response"]["status"],"type":e["type"]}) if e["response"]["status"]>=400 else None)
        cdp.on("Network.loadingFailed",lambda e:events["failures"].append({"request":pending.get(e["requestId"]), "error":e.get("errorText"),"canceled":e.get("canceled")}))
        page.on("console",lambda m:events["console"].append({"text":m.text,"location":m.location}))
        page.goto(base+"/video-otzyvy/",wait_until="networkidle",timeout=60000)
        page.locator("[data-vt-open]").first.click()
        page.wait_for_function("() => {let v=document.querySelector('[data-vt-player]');return v&&(v.readyState>=2||v.error)}",timeout=45000)
        page.wait_for_timeout(900)
        page.locator("[data-vt-close]").click()
        page.wait_for_timeout(400)
        report[name]=events
        page.close()
    browser.close()
print(json.dumps(report,ensure_ascii=False,indent=2))
