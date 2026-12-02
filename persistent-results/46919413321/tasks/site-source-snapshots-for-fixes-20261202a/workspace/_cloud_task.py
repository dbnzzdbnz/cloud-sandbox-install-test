import os,sys,json,hashlib
from pathlib import Path
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
paths=[
"includes/head.php","includes/after-footer.php","includes/header.php","includes/footer.php",
"pages/contacts.php","pages/services-index-rich.php","pages/service-category-rich.php","pages/service-category-rich-data.php","pages/service-placeholder.php","pages/service-zalivka-fundamentov.php",
"assets/css/contacts.css","assets/css/service-directory-rich.css",
"assets/css/service-foundation-pages-v2.css","assets/css/service-exterior-pages-v2.css","assets/css/service-interior-pages-v2.css","assets/css/service-repair-pages-v2.css","assets/css/service-extra-pages-v2.css",
"assets/css/service-zalivka-fundamentov.css","assets/css/service-obshivka-saydingom.css","assets/css/service-remont-protechek.css",
"assets/js/service-obshivka-saydingom.js","assets/js/service-remont-protechek.js"
]
report={"status":"success","read_only":True,"database_modified":False,"site_files_modified":False,"credentials_emitted":False,"files":{}}
for path in paths:
    try:
        raw=api.read_bytes(path)
        text=raw.decode("utf-8-sig",errors="replace")
        report["files"][path]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"content":text}
    except Exception as exc:
        report["files"][path]={"error_type":type(exc).__name__,"message":str(exc)[:300]}
(out/"site-source-snapshots.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("SITE_SOURCE_SNAPSHOTS=SUCCESS")
print(json.dumps({k:({"bytes":v.get("bytes"),"sha256":v.get("sha256"),"error":v.get("error_type")} if isinstance(v,dict) else v) for k,v in report["files"].items()},ensure_ascii=False,indent=2))
