from pathlib import Path
import os,sys,json
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
art=Path(os.environ["CLOUD_TASK_ARTIFACTS"]);art.mkdir(parents=True,exist_ok=True)
url="https://servis-remstroi.ru/uslugi/krovelnye-raboty/montazh-krovli-s-nulya/"
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,channel="chrome")
    page=browser.new_page(viewport={"width":1440,"height":1200})
    r=page.goto(url,wait_until="domcontentloaded",timeout=60000)
    page.wait_for_selector(".sf-order-grid-v2",timeout=30000)
    page.wait_for_timeout(300)
    out={}
    for width in [1440,1200,1024,980,768,390]:
        page.set_viewport_size({"width":width,"height":1000})
        page.wait_for_timeout(100)
        out[str(width)]=page.evaluate("""() => {
          const sels=['.sf-order-section-v2','.sf-order-form-v2','.sf-order-grid-v2','.sf-order-copy-v2','.sf-order-form-card'];
          const rect=e=>{if(!e)return null;const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {left:Math.round(r.left),right:Math.round(r.right),top:Math.round(r.top),bottom:Math.round(r.bottom),width:Math.round(r.width),height:Math.round(r.height),display:s.display,position:s.position,zIndex:s.zIndex,gridColumn:s.gridColumn,overflow:s.overflow,background:s.backgroundColor,maxWidth:s.maxWidth, minWidth:s.minWidth};};
          const o={};for(const sel of sels)o[sel]=rect(document.querySelector(sel));
          const grid=document.querySelector('.sf-order-grid-v2');
          o.children=[...(grid?.children||[])].map(e=>({tag:e.tagName,cls:e.className,text:(e.innerText||'').slice(0,40),...rect(e)}));
          const card=document.querySelector('.sf-order-form-card');
          if(card){const r=card.getBoundingClientRect(),x=Math.min(innerWidth-2,Math.max(1,r.left+r.width/2)),y=Math.min(innerHeight-2,Math.max(1,r.top+Math.min(50,r.height/2)));const top=document.elementFromPoint(x,y);o.hitTest={point:[x,y],top:top?.tagName,cls:top?.className,text:(top?.innerText||'').slice(0,80),cardIsTop:top===card||card.contains(top)};}
          o.gridTemplateColumns=getComputedStyle(grid||document.body).gridTemplateColumns;
          o.doc={width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth};
          return o;
        }""")
    page.set_viewport_size({"width":1440,"height":1200})
    page.screenshot(path=str(art/"cta-layout-diagnostic.png"),full_page=False)
    browser.close()
(art/"cta-layout-diagnostic.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(out,ensure_ascii=False,indent=2))
