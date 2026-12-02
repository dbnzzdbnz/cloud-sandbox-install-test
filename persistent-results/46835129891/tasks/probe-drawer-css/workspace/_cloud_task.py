from pathlib import Path
import os,sys,json,hashlib,re
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
art=Path(os.environ["CLOUD_TASK_ARTIFACTS"]);art.mkdir(parents=True,exist_ok=True)
paths=["includes/head.php","includes/after-footer.php","includes/header.php"]
files={}
for path in paths:
 raw=api.read_bytes(path); text=raw.decode("utf-8-sig",errors="replace")
 lines=text.splitlines()
 selected=[]
 for i,line in enumerate(lines):
  if any(k in line for k in ["contact-drawer",".drawer-body",".drawer-phone-card","contactDrawer","openContactDrawer","closeContactDrawer","drawer-close"]):
   lo=max(0,i-2); hi=min(len(lines),i+4)
   selected.append({"line":i+1,"text":"\n".join(f"{j+1}: {lines[j]}" for j in range(lo,hi))})
 files[path]={"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"matches":selected[:80]}
tests=[]
urls=["https://servis-remstroi.ru/","https://servis-remstroi.ru/uslugi/fundamentnye-raboty/zalivka-fundamentov/","https://servis-remstroi.ru/uslugi/krovelnye-raboty/montazh-krovli-s-nulya/"]
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,channel="chrome"); page=b.new_page()
 for url in urls:
  page.goto(url,wait_until="domcontentloaded",timeout=60000); page.wait_for_timeout(120)
  for width in [1280,1200,1180,1100]:
   page.set_viewport_size({"width":width,"height":900});page.wait_for_timeout(60)
   before=page.evaluate("() => ({html:document.documentElement.scrollWidth,body:document.body.scrollWidth})")
   page.add_style_tag(content="html{overflow-x:clip!important}")
   clipped=page.evaluate("() => ({html:document.documentElement.scrollWidth,body:document.body.scrollWidth,overflow:getComputedStyle(document.documentElement).overflowX})")
   page.evaluate("""() => {const e=document.querySelector('#contact-drawer');if(e){e.style.transform='translateX(0)';e.style.visibility='visible';}}""")
   opened=page.evaluate("() => ({html:document.documentElement.scrollWidth,body:document.body.scrollWidth,drawer:(()=>{const e=document.querySelector('#contact-drawer');const r=e?.getBoundingClientRect();return r?{left:Math.round(r.left),right:Math.round(r.right),width:Math.round(r.width)}:null})()})")
   tests.append({"url":url,"width":width,"before":before,"clip":clipped,"opened":opened})
   page.goto(url,wait_until="domcontentloaded",timeout=60000);page.wait_for_timeout(80)
 b.close()
(art/"drawer-overflow-css-probe.json").write_text(json.dumps({"files":files,"tests":tests},ensure_ascii=False,indent=2),encoding="utf-8")
for q in files:
 print("\nFILE",q,files[q]["sha256"])
 for m in files[q]["matches"]:
  print(m["text"])
print("\nINJECTION_TEST")
for x in tests: print(json.dumps(x,ensure_ascii=False))
