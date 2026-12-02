import os,sys,json,hashlib
from pathlib import Path
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']); out.mkdir(parents=True,exist_ok=True)
paths=['pages/service-category.php','pages/service-placeholder.php','pages/services.php','pages/services-index.php','uslugi/index.php','includes/service-catalog.php','assets/css/service-category.css','assets/css/category-pages.css']
report=[]
for path in paths:
 try:
  raw=api.read_bytes(path); target=out/(path.replace('/','__')+'.txt'); target.write_bytes(raw)
  report.append({'path':path,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'artifact':target.name})
 except Exception as e: report.append({'path':path,'error':str(e)[:250]})
for slug in ['fundamentnye-raboty','krovelnye-raboty','naruzhnaya-otdelka','vnutrennyaya-otdelka','remont-i-rekonstrukciya','pristroiki-i-dop-raboty']:
 path='uslugi/'+slug+'/index.php'
 try:
  raw=api.read_bytes(path); target=out/(path.replace('/','__')+'.txt'); target.write_bytes(raw)
  report.append({'path':path,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'artifact':target.name})
 except Exception as e: report.append({'path':path,'error':str(e)[:250]})
try:
 raw=api.read_bytes('uslugi/index.php'); target=out/'uslugi__index.php.txt'; target.write_bytes(raw)
 report.append({'path':'uslugi/index.php','size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'artifact':target.name})
except Exception as e: report.append({'path':'uslugi/index.php','error':str(e)[:250]})
(out/'category-template-inventory.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))