import os,sys,json,hashlib,re
from pathlib import Path
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
from playwright.sync_api import sync_playwright
api=SiteFilesApiClient.from_environment()
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']);out.mkdir(parents=True,exist_ok=True)
paths=['uslugi/krovelnye-raboty/remont-protechek/index.php','pages/service-remont-protechek.php','assets/css/service-remont-protechek.css']
report=[]
for path in paths:
 try:
  raw=api.read_bytes(path); dest=out/(path.replace('/','__')+'.txt');dest.write_bytes(raw)
  text=raw.decode('utf-8-sig',errors='replace')
  report.append({'path':path,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'artifact':dest.name,'matching_lines':[{'line':i+1,'text':line[:500]} for i,line in enumerate(text.splitlines()) if 'img' in line.lower() or 'src' in line.lower() or 'photo' in line.lower()][:60]})
 except Exception as e:report.append({'path':path,'error':str(e)[:250]})
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome',headless=True)
 page=browser.new_page(viewport={'width':1365,'height':1000})
 page.goto('https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/',wait_until='domcontentloaded',timeout=25000)
 imgs=page.locator('main img').evaluate_all("xs=>xs.map((x,i)=>({i,outer:x.outerHTML,parent:x.parentElement?.outerHTML?.slice(0,1800),grandparent:x.parentElement?.parentElement?.outerHTML?.slice(0,2500)}))")
 browser.close()
(out/'target-page-image-context.json').write_text(json.dumps(imgs,ensure_ascii=False,indent=2),encoding='utf-8')
(out/'target-page-source-inventory.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'files':report,'img_context':imgs},ensure_ascii=False,indent=2)[:25000])