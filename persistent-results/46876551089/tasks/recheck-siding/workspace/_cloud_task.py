import hashlib,json,os,sys
from pathlib import Path
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
paths=['uslugi/naruzhnaya-otdelka/obshivka-saydingom/index.php','pages/service-obshivka-saydingom.php','assets/css/service-obshivka-saydingom.css','assets/js/service-obshivka-saydingom.js']
result={'status':'success','files':{},'credentials_emitted':False,'site_files_modified':False,'database_modified':False}
for p in paths:
  if api.exists(p):
    raw=api.read_bytes(p)
    result['files'][p]={'exists':True,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'content':raw.decode('utf-8-sig') if p.endswith('.php') and p.endswith('index.php') else None}
  else: result['files'][p]={'exists':False}
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']); out.mkdir(parents=True,exist_ok=True)
(out/'siding-current-route.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({p:{k:v for k,v in x.items() if k!='content'} for p,x in result['files'].items()},ensure_ascii=True))