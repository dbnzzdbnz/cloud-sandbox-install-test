import os,sys,json,shutil,base64
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); root.mkdir(parents=True,exist_ok=True)
chrome=shutil.which("chrome") or shutil.which("chrome.exe")
if not chrome:
    for x in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if Path(x).exists():chrome=x;break
if not chrome:raise RuntimeError("Chrome missing")
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome)
    page=browser.new_page(viewport={"width":1400,"height":1200})
    page.goto("https://servis-remstroi.ru/nashi-raboty/",wait_until="domcontentloaded",timeout=60000)
    js=r"""async () => {
      const urls = Array.from({length:285},(_,i)=>'/assets/images/portfolio/our-works/thumbs/photo-'+String(i+1).padStart(3,'0')+'.webp');
      const cols=15, cw=86, ch=112, rows=Math.ceil(urls.length/cols);
      const canvas=document.createElement('canvas');canvas.width=cols*cw;canvas.height=rows*ch;
      const ctx=canvas.getContext('2d');ctx.fillStyle='#f8f7ef';ctx.fillRect(0,0,canvas.width,canvas.height);
      const results=new Array(urls.length);let next=0;
      async function worker(){
        while(true){
          const index=next++;if(index>=urls.length)return;
          const img=new Image();
          results[index]=await new Promise(resolve=>{
            img.onload=()=>resolve({ok:true,img});
            img.onerror=()=>resolve({ok:false});
            img.src=urls[index];
          });
          if(results[index].ok){
            const x=(index%cols)*cw, y=Math.floor(index/cols)*ch;
            const im=results[index].img, scale=Math.min(74/im.naturalWidth,86/im.naturalHeight);
            const w=im.naturalWidth*scale,h=im.naturalHeight*scale;
            ctx.drawImage(im,x+(cw-w)/2,y+4+(86-h)/2,w,h);
            ctx.fillStyle='#264b16';ctx.font='12px Arial';ctx.fillText(String(index+1).padStart(3,'0'),x+32,y+103);
          }
        }
      }
      await Promise.all(Array.from({length:12},worker));
      const failed=results.map((r,i)=>!r.ok?i+1:null).filter(Boolean);
      return {data:canvas.toDataURL('image/jpeg',0.9),loaded:285-failed.length,failed};
    }"""
    result=page.evaluate(js)
    if result["loaded"]==0:raise RuntimeError("No portfolio images loaded")
    (root/"portfolio-contact-sheet.jpg").write_bytes(base64.b64decode(result["data"].split(",",1)[1]))
    report={"loaded":result["loaded"],"failed":result["failed"],"image":"portfolio-contact-sheet.jpg","dimensions":[canvas for canvas in [1290,Math.ceil(285/15)*112]]}
    (root/"contact-sheet-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
    browser.close()
