import os,sys,json,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
chrome=shutil.which("chrome") or shutil.which("chrome.exe")
if not chrome:
    for x in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if Path(x).exists():chrome=x;break
ids=[27,68,174,179,240,249,252]
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome)
    page=browser.new_page()
    page.goto("https://servis-remstroi.ru/nashi-raboty/",wait_until="domcontentloaded",timeout=60000)
    result=page.evaluate("""async ids=>Promise.all(ids.map(n=>new Promise(resolve=>{const i=new Image();i.onload=()=>resolve({n,width:i.naturalWidth,height:i.naturalHeight});i.onerror=()=>resolve({n,error:true});i.src='/assets/images/portfolio/our-works/full/photo-'+String(n).padStart(3,'0')+'.webp';})))""",ids)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    browser.close()
