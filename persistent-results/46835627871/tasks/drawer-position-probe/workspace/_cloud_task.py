from pathlib import Path
import os,sys,json
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
art=Path(os.environ["CLOUD_TASK_ARTIFACTS"]);art.mkdir(parents=True,exist_ok=True)
css="""#contact-drawer{right:calc(-1 * min(470px,100vw))!important;transform:none!important;transition:none!important}#contact-drawer.is-open{right:0!important;transform:none!important}"""
urls=["https://servis-remstroi.ru/","https://servis-remstroi.ru/uslugi/fundamentnye-raboty/zalivka-fundamentov/","https://servis-remstroi.ru/uslugi/krovelnye-raboty/montazh-krovli-s-nulya/"]
out=[]
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,channel="chrome");page=b.new_page()
 for url in urls:
  for w in [1440,1280,1200,1180,1100,1024,768,390]:
   page.goto(url,wait_until="domcontentloaded",timeout=60000)
   page.set_viewport_size({"width":w,"height":900})
   page.add_style_tag(content=css)
   page.wait_for_timeout(80)
   closed=page.evaluate("""()=>{const e=document.querySelector('#contact-drawer'),r=e.getBoundingClientRect();return {html:document.documentElement.scrollWidth,body:document.body.scrollWidth,client:document.documentElement.clientWidth,left:Math.round(r.left),right:Math.round(r.right),width:Math.round(r.width),transform:getComputedStyle(e).transform,visibility:getComputedStyle(e).visibility}}""")
   page.locator("#contact-drawer").evaluate("(e)=>e.classList.add('is-open')")
   page.wait_for_timeout(60)
   opened=page.evaluate("""()=>{const e=document.querySelector('#contact-drawer'),r=e.getBoundingClientRect();return {html:document.documentElement.scrollWidth,body:document.body.scrollWidth,client:document.documentElement.clientWidth,left:Math.round(r.left),right:Math.round(r.right),width:Math.round(r.width),transform:getComputedStyle(e).transform,visibility:getComputedStyle(e).visibility}}""")
   out.append({"url":url,"width":w,"closed":closed,"opened":opened})
 b.close()
(art/"drawer-position-probe.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
for q in out:
 print(q["width"],q["url"],"closed",json.dumps(q["closed"]),"opened",json.dumps(q["opened"]))
