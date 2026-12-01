from __future__ import annotations
import json, os, sys
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient, SiteFileNotFoundError
api = SiteFilesApiClient.from_environment()
result = {"status":"success","paths":{},"directories":{},"credentials_emitted":False,"site_files_modified":False,"database_modified":False}
def stat(path):
    try:
        v=api.stat(path)
        return {"status":"exists","type":v.get("type"),"size_bytes":v.get("size")}
    except SiteFileNotFoundError:
        return {"status":"not_found"}
    except Exception as e:
        return {"status":"error","http_status":getattr(e,"http_status",None),"error_code":getattr(e,"error_code",None)}
def listing(path):
    try:
        v=api.list_dir(path,limit=1000,cursor=0)
        return {"status":"success","total":v.get("total"),"sample":[{"name":x.get("name"),"type":x.get("type")} for x in v.get("items",[])[:20]]}
    except Exception as e:
        return {"status":"error","http_status":getattr(e,"http_status",None),"error_code":getattr(e,"error_code",None)}
for path in ["assets/images/portfolio","assets/images/portfolio/our-works","assets/images/portfolio/our-works/thumbs","assets/images/portfolio/our-works/full","nashi-raboty","pages/our-works.php","includes/our-works-gallery.php","assets/css/our-works.css","assets/js"]:
    result["paths"][path]=stat(path)
for path in ["assets/images","assets/images/portfolio","assets/images/portfolio/our-works","pages","includes","assets/css"]:
    result["directories"][path]=listing(path)
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True,exist_ok=True)
(out/"portfolio-deployment-progress.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print("PORTFOLIO_PROGRESS_CHECK=SUCCESS")
print(json.dumps(result,ensure_ascii=False,indent=2))
