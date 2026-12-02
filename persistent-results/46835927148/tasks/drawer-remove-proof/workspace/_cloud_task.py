from pathlib import Path
import os,sys,json
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
art=Path(os.environ["CLOUD_TASK_ARTIFACTS"]);art.mkdir(parents=True,exist_ok=True)
urls=["https://servis-remstroi.ru/","https://servis-remstroi.ru/uslugi/krovelnye-raboty/montazh-krovli-s-nulya/"]
results=[]
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,channel="chrome"); page=b.new_page()
 for url in urls:
  for w in [1280,1200,1180]:
   page.goto(url,wait_until="domcontentloaded",timeout=60000);page.set_viewport_size({"width":w,"height":900})
   base=page.evaluate("""()=>({html:document.documentElement.scrollWidth,body:document.body.scrollWidth,client:innerWidth,scrollX:window.scrollX})""")
   cases={}
   for mode,js in [
    ("display_none","document.querySelector('#contact-drawer').style.display='none'"),
    ("remove_node","document.querySelector('#contact-drawer').remove()"),
    ("visibility_hidden","document.querySelector('#contact-drawer').style.visibility='hidden'"),
    ("position_static","document.querySelector('#contact-drawer').style.position='static'"),
    ("transform_none","document.querySelector('#contact-drawer').style.transform='none'"),
    ("absolute_outside","Object.assign(document.querySelector('#contact-drawer').style,{position:'absolute',left:'100%',right:'auto',transform:'none'})")
   ]:
    page.goto(url,wait_until="domcontentloaded",timeout=60000);page.set_viewport_size({"width":w,"height":900})
    before=page.evaluate("() => ({html:document.documentElement.scrollWidth,body:document.body.scrollWidth})")
    page.evaluate(js)
    after=page.evaluate("() => ({html:document.documentElement.scrollWidth,body:document.body.scrollWidth,scrollX:window.scrollX})")
    cases[mode]={"before":before,"after":after}
   results.append({"url":url,"width":w,"base":base,"cases":cases})
 b.close()
(art/"drawer-overflow-remove-proof.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf-8")
for q in results: print(json.dumps(q,ensure_ascii=False))
