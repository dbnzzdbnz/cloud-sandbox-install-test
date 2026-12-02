import os,sys,json
from pathlib import Path
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
paths=["","pages","includes","assets","assets/css","assets/js","css","js","scripts","templates","components","partials"]
report={"status":"success","read_only":True,"database_modified":False,"site_files_modified":False,"credentials_emitted":False,"directories":{}}
for path in paths:
    try:
        result=api.list_dir(path,limit=500,cursor=0)
        report["directories"][path]={
            "count":len(result.get("items",[])),
            "has_more":result.get("has_more"),
            "items":result.get("items",[])[:500]
        }
    except Exception as exc:
        report["directories"][path]={"error_type":type(exc).__name__,"message":str(exc)[:300]}
(out/"site-source-directory-map.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("SITE_SOURCE_DIRECTORY_MAP=SUCCESS")
print(json.dumps(report,ensure_ascii=False,indent=2))
