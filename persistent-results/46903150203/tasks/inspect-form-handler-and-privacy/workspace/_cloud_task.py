import os,sys,json,hashlib,re
from pathlib import Path
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
from playwright.sync_api import sync_playwright
api=SiteFilesApiClient.from_environment()
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']);out.mkdir(parents=True,exist_ok=True)
paths=['submit-application.php','privacy/index.php','privacy.php','pages/privacy.php']
files=[]
for path in paths:
 try:
  raw=api.read_bytes(path); text=raw.decode('utf-8-sig',errors='replace')
  (out/(path.replace('/','__')+'.txt')).write_text(text,encoding='utf-8')
  lines=text.splitlines()
  matches=[]
  for i,line in enumerate(lines):
   if re.search(r'REQUEST_METHOD|filter_input|filter_var|validate|validation|http_response_code|mail\s*\(|smtp|PHPMailer|sendmail|submit|privacy|consent|honeypot|trap|curl_init',line,re.I):
    # Keep only safe code context, redact email-like strings and any inline secret-looking assignments.
    snippet=' '.join(lines[max(0,i-1):min(len(lines),i+2)])[:900]
    snippet=re.sub(r'[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}', '[email redacted]',snippet,flags=re.I)
    snippet=re.sub(r'(?i)(api[_-]?key|token|secret|password|smtp_pass|authorization)(\s*[=:]\s*).{1,100}',r'\1\2[redacted]',snippet)
    matches.append({'line':i+1,'context':snippet})
  files.append({'path':path,'exists':True,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'matches':matches[:80]})
 except Exception as e:files.append({'path':path,'exists':False,'error':str(e)[:200]})
privacy={}
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome',headless=True)
 page=browser.new_page(viewport={'width':1365,'height':900})
 res=page.goto('https://servis-remstroi.ru/privacy/',wait_until='domcontentloaded',timeout=25000)
 privacy={'http':res.status if res else None,'title':page.title(),'h1':page.locator('h1').all_inner_texts(),'body':page.locator('body').inner_text()[:9000],'links':page.locator('main a').evaluate_all('(xs)=>xs.map(x=>({text:(x.innerText||"").trim(),href:x.getAttribute("href")}))')}
 browser.close()
(out/'form-and-privacy-inspection.json').write_text(json.dumps({'files':files,'privacy_page':privacy,'secrets_emitted':False,'no_form_post_sent':True},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'files':files,'privacy_page':{k:v for k,v in privacy.items() if k!='body'}|{'body_excerpt':privacy.get('body','')[:5000]},'secrets_emitted':False,'no_form_post_sent':True},ensure_ascii=False,indent=2))