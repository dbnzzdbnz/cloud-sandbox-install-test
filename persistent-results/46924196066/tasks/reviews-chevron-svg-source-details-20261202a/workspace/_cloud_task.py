import os,sys,json,hashlib
from pathlib import Path
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
paths=["includes/header.php","assets/css/reviews-navigation.css","assets/js/reviews-navigation.js"]
report={"status":"success","read_only":True,"database_modified":False,"site_files_modified":False,"files":{}}
for path in paths:
    try:
        raw=api.read_bytes(path); text=raw.decode("utf-8-sig",errors="replace")
        report["files"][path]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"content":text}
        if path.endswith("header.php"):
            token='<span class="nav-reviews-chevron" aria-hidden="true">⌄</span>'
            report["files"][path]["exact_glyph_count"]=text.count(token)
            report["files"][path]["total_chevron_refs"]=text.count("nav-reviews-chevron")
        else:
            report["files"][path]["relevant_lines"]=[{"line":i+1,"text":line[:900]} for i,line in enumerate(text.splitlines()) if "nav-reviews" in line or "chevron" in line]
    except Exception as exc:
        report["files"][path]={"error_type":type(exc).__name__,"message":str(exc)[:300]}
(out/"reviews-chevron-svg-source-details.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
# Print source content for targeted files only; this output is part of the task logs.
for path,v in report["files"].items():
    print("\\n### "+path)
    if "content" in v:
        if path.endswith(".css"): print(v["content"])
        else:
            token='<span class="nav-reviews-chevron" aria-hidden="true">⌄</span>'
            print("sha256="+v["sha256"]+" exact_count="+str(v.get("exact_glyph_count")))
            for m in [i for i in range(len(v["content"])) if v["content"].startswith(token,i)]:
                print(v["content"][max(0,m-250):m+len(token)+250])
    else: print(v)
