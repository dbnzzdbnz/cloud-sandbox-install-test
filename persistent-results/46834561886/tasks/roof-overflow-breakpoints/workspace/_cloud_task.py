from pathlib import Path
import os,sys,json
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
art=Path(os.environ["CLOUD_TASK_ARTIFACTS"]);art.mkdir(parents=True,exist_ok=True)
urls=["https://servis-remstroi.ru/uslugi/krovelnye-raboty/montazh-krovli-s-nulya/","https://servis-remstroi.ru/uslugi/krovelnye-raboty/polnaya-zamena-krovli/","https://servis-remstroi.ru/uslugi/krovelnye-raboty/metallocherepitsa-i-profnastil/"]
viewports=[1440,1280,1200,1180,1100,1024,1000,980,900,820,768,620,430,390,360]
out={"pages":[]}
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,channel="chrome")
 page=b.new_page(viewport={"width":1200,"height":1000})
 for url in urls:
  page.goto(url,wait_until="domcontentloaded",timeout=60000)
  page.wait_for_selector("main.sf-page",timeout=20000)
  pr={"url":url,"widths":[]}
  for w in viewports:
   page.set_viewport_size({"width":w,"height":950})
   page.wait_for_timeout(70)
   v=page.evaluate("""() => {
    const vw=document.documentElement.clientWidth, sw=document.documentElement.scrollWidth;
    const items=[...document.querySelectorAll('body *')].map(e=>{
      const r=e.getBoundingClientRect(),s=getComputedStyle(e);
      return {tag:e.tagName,id:e.id,cls:typeof e.className==='string'?e.className:'',left:Math.round(r.left),right:Math.round(r.right),width:Math.round(r.width),scrollWidth:e.scrollWidth,clientWidth:e.clientWidth,position:s.position,overflowX:s.overflowX};
    }).filter(x=>x.width>0 && (x.right>vw+1 || x.left< -2 || (x.scrollWidth>x.clientWidth+2 && x.overflowX==='visible')));
    items.sort((a,b)=>Math.max(b.right-vw,0)-Math.max(a.right-vw,0));
    return {vw,sw,delta:sw-vw,culprits:items.slice(0,18)};
   }""")
   pr["widths"].append(v)
   if v["delta"]>1:
    page.screenshot(path=str(art/f"overflow-{w}-{len(out['pages'])}.png"),full_page=False)
  out["pages"].append(pr)
 b.close()
(art/"roof-overflow-breakpoints.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
for q in out["pages"]:
 print(q["url"])
 for v in q["widths"]:
  if v["delta"]>1: print(json.dumps(v,ensure_ascii=False))
