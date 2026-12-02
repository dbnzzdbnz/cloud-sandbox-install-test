import os,sys,json
from pathlib import Path
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']); out.mkdir(parents=True,exist_ok=True)
paths=['uslugi/fundamentnye-raboty/foundation-service-template.php','uslugi/fundamentnye-raboty/foundation-services-data.php','assets/css/service-foundation-pages-v2.css','assets/js/foundation-service-form-validation.js','includes/service-category.php','pages/service-category.php']
report=[]
for path in paths:
  try:
    raw=api.read_bytes(path)
    dest=out/(path.replace('/','__')+'.txt')
    dest.write_bytes(raw)
    report.append({'path':path,'size':len(raw),'sha256':api.hash(path).get('sha256'),'artifact':dest.name})
  except Exception as e: report.append({'path':path,'error':str(e)[:300]})
(out/'source-inventory.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))