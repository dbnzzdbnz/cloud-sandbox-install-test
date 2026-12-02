from pathlib import Path
import os, sys, json, hashlib, re
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api = SiteFilesApiClient.from_environment()
out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)
report = {"status":"running","site_files_modified":False,"database_modified":False,"credentials_emitted":False}
paths = [
 "includes/service-catalog.php",
 "includes/page-hero.php",
 "includes/head.php",
 "includes/footer.php",
 "pages/service-remont-protechek.php",
 "pages/service-placeholder.php",
 "assets/css/service-remont-protechek.css",
 "assets/js/service-remont-protechek.js",
 "uslugi/krovelnye-raboty/index.php",
 "uslugi/fundamentnye-raboty/index.php",
 "uslugi/fundamentnye-raboty/foundation-service-template.php",
 "uslugi/fundamentnye-raboty/foundation-services-data.php",
 "assets/css/service-foundation-pages-v2.css"
]
contents={}
for p in paths:
    try:
        if api.exists(p):
            raw=api.read_bytes(p)
            if len(raw) <= 500000:
                contents[p]={"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"text":raw.decode("utf-8-sig",errors="replace")}
            else:
                contents[p]={"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"text_truncated":True}
        else: contents[p]={"missing":True}
    except Exception as e: contents[p]={"error":type(e).__name__}
dirs={}
for d in ["uslugi","uslugi/krovelnye-raboty","assets/images","assets/images/portfolio/our-works","assets/images/portfolio/our-works/thumbs","assets/images/portfolio/our-works/full"]:
    try:
        r=api.list_dir(d,limit=1000)
        dirs[d]=r
    except Exception as e: dirs[d]={"error":type(e).__name__}
try:
    entries=api.walk_all("assets/images",limit=500,max_depth=6,max_entries=20000,include_hidden=False)
    imgpaths=sorted(x.get("path","") for x in entries if isinstance(x,dict) and x.get("type")=="file" and str(x.get("path","")).lower().endswith((".jpg",".jpeg",".png",".webp",".avif")))
except Exception as e:
    imgpaths=["WALK_ERROR:"+type(e).__name__]
try:
    service_catalog=contents.get("includes/service-catalog.php",{}).get("text","")
    catalog_matches=re.findall(r"['\"]([a-z0-9-]+)['\"]\s*=>\s*\[", service_catalog)
except Exception:
    catalog_matches=[]
report.update({
 "status":"success",
 "files":contents,
 "directories":dirs,
 "image_paths":imgpaths,
 "catalog_slug_matches":catalog_matches,
 "walk_image_count":len(imgpaths)
})
(out/"roof-pages-next-inventory.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps({
 "status":report["status"],
 "file_states":{k:({"size":v.get("size"),"sha256":v.get("sha256")} if isinstance(v,dict) else None) for k,v in contents.items()},
 "category_root_items":dirs.get("uslugi/krovelnye-raboty",{}).get("items",[]),
 "service_dirs":[x.get("path") for x in dirs.get("uslugi/krovelnye-raboty",{}).get("items",[]) if x.get("type")=="directory"],
 "image_count":len(imgpaths),
 "image_sample":imgpaths[:80],
 "site_files_modified":False,"database_modified":False,"credentials_emitted":False
},ensure_ascii=False,indent=2))