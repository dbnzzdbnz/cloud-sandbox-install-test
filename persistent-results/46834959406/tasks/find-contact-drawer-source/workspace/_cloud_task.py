from pathlib import Path
import os,sys,json,re,hashlib
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
art=Path(os.environ["CLOUD_TASK_ARTIFACTS"]);art.mkdir(parents=True,exist_ok=True)
paths={}
for folder in ["assets/css","assets/js","includes","pages"]:
 try:
  entries=api.walk_all(folder,limit=500,max_depth=5,max_entries=3000,include_hidden=False)
 except Exception: entries=[]
 for item in entries:
  if item.get("type")!="file": continue
  path=item.get("path","")
  if not path.lower().endswith((".css",".js",".php")): continue
  try:
   raw=api.read_bytes(path)
   if len(raw)>1_500_000: continue
   text=raw.decode("utf-8-sig",errors="replace")
   if any(x in text for x in ["contact-drawer",".drawer-body",".drawer-phone-card","id=\"contact-drawer\""]):
    positions={x:[m.start() for m in re.finditer(re.escape(x),text)][:10] for x in ["contact-drawer",".drawer-body",".drawer-phone-card","id=\"contact-drawer\""] if x in text}
    paths[path]={"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"positions":positions}
  except Exception: pass
report={"candidate_files":paths}
(art/"contact-drawer-source-files.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
for k,v in paths.items(): print(k,v)
