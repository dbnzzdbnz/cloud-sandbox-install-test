import os,sys,json,hashlib
from pathlib import Path
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
path='includes/service-catalog.php'
raw=api.read_bytes(path)
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']);out.mkdir(parents=True,exist_ok=True)
(out/'current-service-catalog.php.txt').write_bytes(raw)
print(json.dumps({'size':len(raw),'hashlib_sha256':hashlib.sha256(raw).hexdigest(),'api_hash':api.hash(path),'first_300':raw[:300].decode('utf-8-sig',errors='replace'),'credentials_emitted':False,'site_files_modified':False,'database_modified':False},ensure_ascii=False,indent=2))