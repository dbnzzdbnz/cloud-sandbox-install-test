import hashlib,json,os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
paths=['uslugi/naruzhnaya-otdelka/obshivka-saydingom/index.php','pages/service-obshivka-saydingom.php','assets/css/service-obshivka-saydingom.css','assets/js/service-obshivka-saydingom.js']
result={'files':{},'credentials_emitted':False,'site_files_modified':False,'database_modified':False}
for p in paths:
  if api.exists(p):
    raw=api.read_bytes(p)
    result['files'][p]={'exists':True,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'content':raw.decode('utf-8-sig') if p==paths[0] else None}
  else: result['files'][p]={'exists':False}
with sync_playwright() as p:
  browser=p.chromium.launch(headless=True,executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe')
  page=browser.new_page(viewport={'width':1365,'height':900})
  response=page.goto('https://servis-remstroi.ru/uslugi/naruzhnaya-otdelka/obshivka-saydingom/',wait_until='domcontentloaded',timeout=60000)
  result['live']={'http':response.status if response else None,'title':page.title(),'h1':page.locator('h1').all_text_contents(),'placeholder_visible':page.get_by_text('Описание услуги будет добавлено на следующем этапе').count()>0}
  browser.close()
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']);out.mkdir(parents=True,exist_ok=True)
(out/'siding-rollback-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'files':{k:{kk:vv for kk,vv in v.items() if kk!='content'} for k,v in result['files'].items()},'live':result['live'],'credentials_emitted':False,'site_files_modified':False,'database_modified':False},ensure_ascii=True))