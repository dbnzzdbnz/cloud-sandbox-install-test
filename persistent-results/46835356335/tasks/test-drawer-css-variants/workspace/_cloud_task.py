from pathlib import Path
import os,sys,json
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
art=Path(os.environ["CLOUD_TASK_ARTIFACTS"]);art.mkdir(parents=True,exist_ok=True)
variants={
 "baseline":"",
 "root_hidden":"html{overflow-x:hidden!important}",
 "both_hidden":"html,body{overflow-x:hidden!important}",
 "body_hidden":"body{overflow-x:hidden!important}",
 "root_clip":"html{overflow-x:clip!important}",
 "drawer_clip":"#contact-drawer{clip-path:inset(0)!important}",
 "drawer_translate100":"#contact-drawer:not(.is-open){transform:translateX(100%)!important}"
}
urls=["https://servis-remstroi.ru/","https://servis-remstroi.ru/uslugi/krovelnye-raboty/montazh-krovli-s-nulya/"]
out=[]
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,channel="chrome"); page=b.new_page()
 for url in urls:
  for w in [1280,1200,1180,1100]:
   for name,css in variants.items():
    page.goto(url,wait_until="domcontentloaded",timeout=60000)
    page.set_viewport_size({"width":w,"height":900})
    if css: page.add_style_tag(content=css)
    before=page.evaluate("""() => ({html:document.documentElement.scrollWidth,body:document.body.scrollWidth,client:document.documentElement.clientWidth,scrollX:window.scrollX,overflowX:getComputedStyle(document.documentElement).overflowX})""")
    page.evaluate("window.scrollTo(250,0)")
    page.wait_for_timeout(30)
    moved=page.evaluate("() => ({scrollX:window.scrollX,scrollY:window.scrollY,html:document.documentElement.scrollWidth,body:document.body.scrollWidth})")
    page.evaluate("""() => {window.scrollTo(0,0); const d=document.querySelector('#contact-drawer');d?.classList.add('is-open');}""")
    page.wait_for_timeout(30)
    opened=page.evaluate("""() => {const e=document.querySelector('#contact-drawer'),r=e.getBoundingClientRect();return {scrollX:window.scrollX,html:document.documentElement.scrollWidth,body:document.body.scrollWidth,left:Math.round(r.left),right:Math.round(r.right),visibility:getComputedStyle(e).visibility,transform:getComputedStyle(e).transform};}""")
    out.append({"url":url,"width":w,"variant":name,"before":before,"moved":moved,"opened":opened})
 b.close()
(art/"drawer-overflow-css-variants.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
for q in out:
 print(q["url"],q["width"],q["variant"],json.dumps(q["before"]),json.dumps(q["moved"]),json.dumps(q["opened"]))
