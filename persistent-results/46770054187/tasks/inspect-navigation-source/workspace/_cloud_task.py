from __future__ import annotations
import json, os, sys
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
result={}
for path in ["includes/header.php","includes/footer.php"]:
    raw=api.read_bytes(path)
    text=raw.decode("utf-8")
    lines=text.splitlines()
    hits=[]
    for i,line in enumerate(lines):
        if any(term in line for term in ["#about","#contacts","<nav","</nav>","mega-menu-foot","footer-nav","primary-nav","Наши работы","О компании"]):
            hits.append({"line":i+1,"text":line})
    result[path]={"bytes":len(raw),"sha256":__import__("hashlib").sha256(raw).hexdigest(),"matches":hits}
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True,exist_ok=True)
(out/"navigation-current-source.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print("NAVIGATION_SOURCE_INSPECTION=SUCCESS")
print(json.dumps(result,ensure_ascii=False,indent=2))
