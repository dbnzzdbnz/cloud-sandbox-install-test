import os,sys,json,hashlib
from pathlib import Path
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']); out.mkdir(parents=True,exist_ok=True)
paths=['includes/head.php','includes/page-hero.php','includes/header.php','includes/footer.php','includes/after-footer.php','assets/css/style.css','assets/css/main.css','assets/css/site.css','assets/css/global.css']
report=[]
for path in paths:
 try:
  raw=api.read_bytes(path); dest=out/(path.replace('/','__')+'.txt'); dest.write_bytes(raw)
  report.append({'path':path,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'artifact':dest.name})
 except Exception as e: report.append({'path':path,'error':str(e)[:200]})
try:
 files=api.walk_all('assets/css',limit=500,max_depth=2,max_entries=2000,include_hidden=False)
 css=sorted(x['path'] for x in files if x.get('type')=='file' and str(x.get('path','')).lower().endswith('.css'))
 report.append({'path':'assets/css','files':css})
except Exception as e: report.append({'path':'assets/css','error':str(e)[:200]})
(out/'shared-layout-and-styles.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))