from pathlib import Path
import os,sys,json
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
art=Path(os.environ["CLOUD_TASK_ARTIFACTS"]);art.mkdir(parents=True,exist_ok=True)
urls=[
 "https://servis-remstroi.ru/",
 "https://servis-remstroi.ru/uslugi/fundamentnye-raboty/zalivka-fundamentov/",
 "https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/",
 "https://servis-remstroi.ru/uslugi/krovelnye-raboty/montazh-krovli-s-nulya/"
]
widths=[1440,1280,1200,1180,1100,1024,980,768,390]
out=[]
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,channel="chrome"); page=b.new_page(viewport={"width":1440,"height":900})
 for url in urls:
  r=page.goto(url,wait_until="domcontentloaded",timeout=60000)
  page.wait_for_timeout(150)
  vals=[]
  for width in widths:
   page.set_viewport_size({"width":width,"height":900});page.wait_for_timeout(60)
   vals.append(page.evaluate("""() => {
    const e=document.querySelector('#contact-drawer');
    const s=e?getComputedStyle(e):null, r=e?.getBoundingClientRect();
    return {width:innerWidth,scrollWidth:document.documentElement.scrollWidth,bodyScroll:document.body.scrollWidth,
     drawer:e?{left:Math.round(r.left),right:Math.round(r.right),width:Math.round(r.width),position:s.position,rightCss:s.right,transform:s.transform,display:s.display,visibility:s.visibility,opacity:s.opacity,transition:s.transition,overflow:s.overflow,classes:e.className}:null};
   }"""))
  out.append({"url":url,"status":None if r is None else r.status,"widths":vals})
 b.close()
(art/"drawer-overflow-comparison.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
for q in out:
 print(q["url"],q["status"])
 for x in q["widths"]:
  if x["scrollWidth"]>x["width"]+1: print(x)
