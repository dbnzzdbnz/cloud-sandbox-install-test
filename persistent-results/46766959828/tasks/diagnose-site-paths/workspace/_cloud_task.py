from __future__ import annotations
import json, os, sys
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient, SiteHandlerError, SiteFileNotFoundError
api = SiteFilesApiClient.from_environment()
result = {"status":"success","paths":{},"directories":{},"reads":{},"credentials_emitted":False,"site_files_modified":False,"database_modified":False}
def err(e):
    return {"status":"error","exception_type":type(e).__name__,"http_status":getattr(e,"http_status",None),"error_code":getattr(e,"error_code",None)}
paths=[
"nashi-raboty/index.php",
"pages/our-works.php",
"includes/our-works-gallery.php",
"assets/css/our-works.css",
"assets/js/our-works.js",
"assets/images/portfolio",
"assets/images/portfolio/our-works",
"assets/images/portfolio/our-works-import.zip",
]
for path in paths:
    try:
        v=api.stat(path)
        result["paths"][path]={"status":"exists","type":v.get("type"),"size":v.get("size")}
    except SiteFileNotFoundError as e:
        result["paths"][path]={"status":"not_found","http_status":e.http_status,"error_code":e.error_code}
    except Exception as e:
        result["paths"][path]=err(e)
for path in ["","assets","assets/images","assets/css","assets/js","pages","includes","001"]:
    try:
        v=api.list_dir(path,limit=500,cursor=0)
        result["directories"][path]={"status":"success","total":v.get("total"),"sample":[{"name":x.get("name"),"type":x.get("type")} for x in v.get("items",[])[:15]]}
    except Exception as e:
        result["directories"][path]=err(e)
for path in ["includes/header.php","includes/footer.php"]:
    try:
        raw=api.read_bytes(path)
        text=raw.decode("utf-8")
        result["reads"][path]={"status":"success","bytes":len(raw),"has_main_link":'<a href="#about">Наши работы</a>' in text,"has_footer_about":'<a href="#about">О компании</a>' in text}
    except Exception as e:
        result["reads"][path]=err(e)
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True,exist_ok=True)
(out/"path-diagnostic.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print("SITE_PATH_DIAGNOSTIC=SUCCESS")
print(json.dumps(result,ensure_ascii=False,indent=2))
