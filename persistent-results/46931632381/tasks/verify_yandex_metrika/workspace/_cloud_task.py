import os, sys, json, hashlib, urllib.request
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api = SiteFilesApiClient.from_environment()
head = api.read_bytes("includes/head.php")
header = api.read_bytes("includes/header.php")
head_text = head.decode("utf-8-sig")
header_text = header.decode("utf-8-sig")
paths = [
 "https://servis-remstroi.ru/",
 "https://servis-remstroi.ru/kontakty/",
 "https://servis-remstroi.ru/otzyvy/",
 "https://servis-remstroi.ru/uslugi/",
 "https://servis-remstroi.ru/privacy/",
 "https://servis-remstroi.ru/spasibo/",
]
checks=[]
for url in paths:
    item={"url":url}
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req,timeout=12) as response:
            html=response.read(4*1024*1024).decode("utf-8","replace")
            head_at=html.lower().find("</head>")
            body_at=html.lower().find("<body")
            script_at=html.find("ym(114836291, 'init'")
            noscript_at=html.find("https://mc.yandex.ru/watch/114836291")
            item.update({
              "http_status":response.status,
              "init_count":html.count("ym(114836291, 'init'"),
              "pixel_count":html.count("https://mc.yandex.ru/watch/114836291"),
              "script_in_head":script_at>=0 and head_at>=0 and script_at<head_at,
              "noscript_in_body":noscript_at>=0 and body_at>=0 and noscript_at>body_at
            })
            item["ok"]=item["http_status"]==200 and item["init_count"]==1 and item["pixel_count"]==1 and item["script_in_head"] and item["noscript_in_body"]
    except Exception as exc:
        item.update({"error":type(exc).__name__+": "+str(exc),"ok":False})
    checks.append(item)
report={
 "head_init_count":head_text.count("ym(114836291, 'init'"),
 "head_inside_marker":head_text.find("<!-- Yandex.Metrika counter -->")<head_text.find("</head>"),
 "header_pixel_count":header_text.count("https://mc.yandex.ru/watch/114836291"),
 "head_sha256":hashlib.sha256(head).hexdigest(),
 "header_sha256":hashlib.sha256(header).hexdigest(),
 "checks_passed":sum(x.get("ok",False) for x in checks),
 "checks":checks,
 "database_accessed":False,
 "database_modified":False
}
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
(out/"yandex_metrika_short_verification.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
if report["head_init_count"]!=1 or report["header_pixel_count"]!=1 or not all(x.get("ok") for x in checks):
    raise RuntimeError("Shared-template or live-page verification failed; see report artifact.")
