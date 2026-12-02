from __future__ import annotations
import os,sys,json,re,hashlib
from pathlib import Path
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
art=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); art.mkdir(parents=True,exist_ok=True)
items=api.walk_all("",limit=500,max_depth=16,max_entries=100000,include_hidden=False)
source_exts={".php",".phtml",".html",".htm",".js",".css"}
skip={".git",".well-known","vendor","node_modules","cache","tmp","temp","logs","backups","backup","config","private","storage"}
targets=[]
for item in items:
    if not isinstance(item,dict): continue
    path=item.get("path") or item.get("relative_path")
    if not isinstance(path,str) or not path or Path(path).suffix.lower() not in source_exts: continue
    if any(p.lower() in skip for p in path.replace("\\","/").split("/")): continue
    try:
        raw=api.read_bytes(path)
        if len(raw)>2500000: continue
        text=raw.decode("utf-8-sig",errors="replace")
    except Exception: continue
    if "nav-reviews-chevron" in text or 'aria-controls="reviews-submenu"' in text or ">⌄</span>" in text:
        lines=text.splitlines()
        hits=[{"line":i+1,"text":line[:1000]} for i,line in enumerate(lines) if "nav-reviews-chevron" in line or 'aria-controls="reviews-submenu"' in line or "⌄" in line]
        targets.append({"path":path,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"hits":hits})
report={
 "status":"success","read_only":True,"database_modified":False,"site_files_modified":False,
 "target_files":targets,
 "inventory_entries":len(items)
}
(art/"reviews-chevron-svg-audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("REVIEWS_CHEVRON_SVG_AUDIT=SUCCESS")
print(json.dumps(report,ensure_ascii=False,indent=2))
