from __future__ import annotations
import json, os, sys
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
from playwright.sync_api import sync_playwright

SITE="https://servis-remstroi.ru"
api=SiteFilesApiClient.from_environment()
head=api.read_bytes("includes/head.php").decode("utf-8").splitlines()
css_matches=[]
for i,line in enumerate(head):
    if any(key in line for key in [".nav", "primary-nav", "mobile-menu-toggle", "mega-menu-foot"]):
        css_matches.append({"line":i+1,"text":line.strip()[:500]})

chrome_path=Path(os.environ.get("ProgramFiles",r"C:\Program Files"))/"Google"/"Chrome"/"Application"/"chrome.exe"
if not chrome_path.exists():
    chrome_path=Path(os.environ.get("ProgramFiles(x86)",r"C:\Program Files (x86)"))/"Google"/"Chrome"/"Application"/"chrome.exe"
launch={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage"]}
if chrome_path.exists(): launch["executable_path"]=str(chrome_path)

measurements=[]
with sync_playwright() as p:
    browser=p.chromium.launch(**launch)
    page=browser.new_page(viewport={"width":1920,"height":1080})
    response=page.goto(SITE+"/",wait_until="domcontentloaded",timeout=90000)
    if response is None or response.status!=200: raise RuntimeError("Homepage did not return HTTP 200.")
    for width in [1024,1180,1280,1365,1440,1600,1920]:
        page.set_viewport_size({"width":width,"height":1080})
        data=page.evaluate("""() => {
            const nav=document.querySelector('#primary-nav');
            const main=[...document.querySelectorAll('#primary-nav a')].find(a=>a.textContent.trim()==='Наши работы' && a.getAttribute('href')==='#about');
            const toggle=document.querySelector('.mobile-menu-toggle');
            const info=(el)=> {
              if(!el)return null;
              const r=el.getBoundingClientRect(),s=getComputedStyle(el);
              return {x:r.x,y:r.y,width:r.width,height:r.height,display:s.display,visibility:s.visibility,opacity:s.opacity,position:s.position,transform:s.transform,overflow:s.overflow,insideViewport:r.right>0&&r.left<innerWidth&&r.bottom>0&&r.top<innerHeight};
            };
            return {viewport:innerWidth,documentWidth:document.documentElement.scrollWidth,nav:info(nav),mainLink:info(main),toggle:info(toggle)};
        }""")
        measurements.append(data)
    browser.close()

result={"http_status":response.status,"measurements":measurements,"header_css_matches":css_matches,"site_files_modified":False,"database_modified":False}
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True,exist_ok=True)
(out/"navigation-responsive-diagnostic.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print("NAVIGATION_RESPONSIVE_DIAGNOSTIC=SUCCESS")
print(json.dumps(result,ensure_ascii=False,indent=2))
