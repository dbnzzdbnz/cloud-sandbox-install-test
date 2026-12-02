import os,sys,shutil,json
from pathlib import Path
from playwright.sync_api import sync_playwright
base="https://servis-remstroi.ru"
chrome=shutil.which("chrome") or shutil.which("chrome.exe")
if not chrome:
    for x in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if Path(x).exists():chrome=x;break
report={"desktop":{"http":None,"responses":[],"console":[],"failed":[],"player":None,"after_close":None},"mobile":{"http":None,"responses":[],"console":[],"failed":[],"player":None,"after_close":None}}
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome)
    for name,viewport in [("desktop",{"width":1440,"height":900}),("mobile",{"width":390,"height":844})]:
        page=browser.new_page(viewport=viewport)
        page.on("response",lambda r,n=name:report[n]["responses"].append({"status":r.status,"url":r.url,"type":r.request.resource_type}) if r.status>=400 else None)
        page.on("console",lambda m,n=name:report[n]["console"].append(m.text) if m.type=="error" else None)
        page.on("requestfailed",lambda q,n=name:report[n]["failed"].append({"url":q.url,"failure":q.failure}))
        res=page.goto(base+"/video-otzyvy/",wait_until="networkidle",timeout=60000)
        report[name]["http"]=res.status if res else None
        page.locator("[data-vt-open]").first.click()
        page.wait_for_function("() => {let v=document.querySelector('[data-vt-player]');return v&&(v.readyState>=2||v.error)}",timeout=45000)
        page.wait_for_timeout(1200)
        report[name]["player"]=page.locator("[data-vt-player]").evaluate("(v)=>({readyState:v.readyState,currentTime:v.currentTime,paused:v.paused,error:v.error?{code:v.error.code,message:v.error.message}:null})")
        page.locator("[data-vt-close]").click()
        page.wait_for_timeout(500)
        report[name]["after_close"]=page.locator("[data-vt-player]").evaluate("(v)=>({paused:v.paused,src:v.getAttribute('src'),poster:v.getAttribute('poster'),readyState:v.readyState})")
        page.close()
    browser.close()
report["status"]="success" if all(x["http"]==200 and x["player"] and x["player"]["currentTime"]>.2 and x["player"]["paused"] is False and x["after_close"]["paused"] is True and x["after_close"]["src"] is None for x in report.values() if isinstance(x,dict) and "http" in x) else "failed"
print(json.dumps(report,ensure_ascii=False,indent=2))
if report["status"]!="success":raise RuntimeError("Player-specific diagnostics show a failed state")
