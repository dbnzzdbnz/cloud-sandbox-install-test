import os,sys,json,hashlib
from pathlib import Path
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
paths=["includes/service-gallery-slider.php","includes/footer.php"]
result={"exists":{},"files":{}}
for p in paths:
 result["exists"][p]=api.exists(p)
 if result["exists"][p]:
  b=api.read_bytes(p)
  result["files"][p]={"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"preview":b.decode("utf-8-sig","replace")[:12000]}
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
(out/"module_readback.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(result,ensure_ascii=False,indent=2))
