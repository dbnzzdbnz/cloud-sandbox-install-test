import os,sys,json,shutil,base64
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(os.environ["CLOUD_TASK_ARTIFACTS"]);root.mkdir(parents=True,exist_ok=True)
chrome=shutil.which("chrome") or shutil.which("chrome.exe")
if not chrome:
    for x in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if Path(x).exists():chrome=x;break
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome)
    page=browser.new_page(viewport={"width":1400,"height":1200})
    page.goto("https://servis-remstroi.ru/nashi-raboty/",wait_until="domcontentloaded",timeout=60000)
    js=r"""async () => {
      const ids=[27,55,59,67,68,107,108,113,114,117,131,132,174,175,176,179,224,225,236,237,238,239,240,241,243,244,249,250,251,252,253];
      const cols=4,cw=300,ch=240,rows=Math.ceil(ids.length/cols);
      const canvas=document.createElement('canvas');canvas.width=cols*cw;canvas.height=rows*ch;
      const ctx=canvas.getContext('2d');ctx.fillStyle='#f8f7ef';ctx.fillRect(0,0,canvas.width,canvas.height);
      const results=new Array(ids.length);let next=0;
      async function worker(){while(true){const k=next++;if(k>=ids.length)return;const id=ids[k],img=new Image();results[k]=await new Promise(resolve=>{img.onload=()=>resolve({ok:true,img});img.onerror=()=>resolve({ok:false});img.src='/assets/images/portfolio/our-works/full/photo-'+String(id).padStart(3,'0')+'.webp';});if(results[k].ok){const x=(k%cols)*cw,y=Math.floor(k/cols)*ch,im=results[k].img,scale=Math.min(280/im.naturalWidth,198/im.naturalHeight),w=im.naturalWidth*scale,h=im.naturalHeight*scale;ctx.drawImage(im,x+(cw-w)/2,y+5+(198-h)/2,w,h);ctx.fillStyle='#264b16';ctx.font='16px Arial';ctx.fillText('Фото №'+id,x+10,y+222);}}}
      await Promise.all(Array.from({length:8},worker));
      const failed=results.map((r,i)=>!r.ok?ids[i]:null).filter(Boolean);
      return {data:canvas.toDataURL('image/jpeg',.9),loaded:ids.length-failed.length,failed,ids};
    }"""
    result=page.evaluate(js)
    (root/"roof-photo-selection.jpg").write_bytes(base64.b64decode(result["data"].split(",",1)[1]))
    report={"loaded":result["loaded"],"failed":result["failed"],"ids":result["ids"]}
    (root/"roof-photo-selection.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2))
    browser.close()
