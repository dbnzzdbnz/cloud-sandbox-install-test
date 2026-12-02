from pathlib import Path
import os,sys,json
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
art=Path(os.environ["CLOUD_TASK_ARTIFACTS"]);art.mkdir(parents=True,exist_ok=True)
url="https://servis-remstroi.ru/uslugi/krovelnye-raboty/montazh-krovli-s-nulya/"
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,channel="chrome")
 page=b.new_page(viewport={"width":1440,"height":1200})
 page.goto(url,wait_until="domcontentloaded",timeout=60000)
 page.wait_for_selector(".sf-order-form-card",timeout=30000)
 card=page.locator(".sf-order-form-card")
 card.scroll_into_view_if_needed()
 page.wait_for_timeout(250)
 d=page.evaluate("""() => {
 const card=document.querySelector('.sf-order-form-card'), parent=document.querySelector('.sf-order-form-v2'), copy=document.querySelector('.sf-order-copy-v2'), grid=document.querySelector('.sf-order-grid-v2');
 const rect=e=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height,right:r.right,bottom:r.bottom}};
 const r=card.getBoundingClientRect(), x=r.x+r.width*.5,y=r.y+r.height*.5;
 const path=e=>{const a=[];while(e&&a.length<8){const s=getComputedStyle(e),q=e.getBoundingClientRect();a.push({tag:e.tagName,id:e.id,cls:typeof e.className==='string'?e.className:'',rect:{x:q.x,y:q.y,w:q.width,h:q.height},z:s.zIndex,pos:s.position,pe:s.pointerEvents,opacity:s.opacity,visibility:s.visibility,bg:s.background,transform:s.transform,overflow:s.overflow});e=e.parentElement;}return a;};
 const stack=document.elementsFromPoint(x,y).slice(0,15).map(e=>path(e)[0]);
 const pseudos={};
 for(const [name,e] of [['parent',parent],['grid',grid],['copy',copy],['card',card]]){
  for(const pseudo of ['::before','::after']){
    const s=getComputedStyle(e,pseudo);pseudos[name+pseudo]={content:s.content,zIndex:s.zIndex,position:s.position,inset:s.inset,width:s.width,height:s.height,background:s.background,opacity:s.opacity,pointerEvents:s.pointerEvents,transform:s.transform};
  }
 }
 return {viewport:{w:innerWidth,h:innerHeight,scrollY},card:rect(card),copy:rect(copy),parent:rect(parent),grid:rect(grid),cardHitPoint:{x,y},stack,pseudos,cardStyle:{background:getComputedStyle(card).background,boxShadow:getComputedStyle(card).boxShadow}};
 }""")
 page.screenshot(path=str(art/"cta-overlap-viewport.png"),full_page=False)
 (art/"cta-overlap-diagnostic.json").write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")
 b.close()
print(json.dumps(d,ensure_ascii=False,indent=2))
