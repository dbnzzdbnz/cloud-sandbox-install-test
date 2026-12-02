import os, sys, json, re, urllib.request
from pathlib import Path
from html.parser import HTMLParser
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api = SiteFilesApiClient.from_environment()
selected = [
 "pages/home.php",
 "includes/our-works-gallery.php",
 "includes/after-footer.php",
 "includes/footer.php",
 "includes/header.php",
 "includes/bootstrap.php",
 "pages/service-category-rich.php",
 "pages/service-category-rich-data.php",
 "pages/services-index-rich.php",
 "pages/service-placeholder.php",
 "pages/service-obshivka-saydingom.php",
 "pages/service-remont-protechek.php",
 "pages/service-zalivka-fundamentov.php",
 "uslugi/fundamentnye-raboty/foundation-service-template.php",
 "uslugi/fundamentnye-raboty/foundation-services-data.php",
 "uslugi/krovelnye-raboty/roof-service-template.php",
 "uslugi/krovelnye-raboty/roof-services-data.php",
 "uslugi/naruzhnaya-otdelka/exterior-service-template.php",
 "uslugi/naruzhnaya-otdelka/exterior-services-data.php",
 "uslugi/pristroiki-i-dop-raboty/extra-service-template.php",
 "uslugi/pristroiki-i-dop-raboty/extra-services-data.php",
 "uslugi/remont-i-rekonstrukciya/repair-service-template.php",
 "uslugi/remont-i-rekonstrukciya/repair-services-data.php",
 "uslugi/vnutrennyaya-otdelka/interior-service-template.php",
 "uslugi/vnutrennyaya-otdelka/interior-services-data.php",
 "uslugi/fundamentnye-raboty/zalivka-fundamentov/index.php",
 "uslugi/krovelnye-raboty/remont-protechek/index.php",
 "uslugi/naruzhnaya-otdelka/obshivka-saydingom/index.php",
 "uslugi/remont-i-rekonstrukciya/remont-derevyannyh-domov/index.php",
 "uslugi/vnutrennyaya-otdelka/ukladka-plitki/index.php",
 "uslugi/index.php"
]
files={}
for path in selected:
    try: files[path]=api.read_bytes(path).decode("utf-8-sig")
    except Exception as exc: files[path]="READ_ERROR: "+type(exc).__name__+": "+str(exc)
items=api.walk_all("",limit=500,max_depth=20,max_entries=40000,include_hidden=False)
paths=[]
for item in items:
    if isinstance(item,dict):
        p=item.get("path") or item.get("relative_path")
        if isinstance(p,str): paths.append(p)
service_pages=sorted(p for p in paths if p.startswith("uslugi/") and p.endswith("/index.php"))
assets=sorted(p for p in paths if p.startswith("assets/") and any(k in p.lower() for k in ("gallery","slider","home","portfolio","our-works")))
# Fetch a small representative set of live pages to inspect their rendered section order.
urls=[
 "https://servis-remstroi.ru/",
 "https://servis-remstroi.ru/uslugi/fundamentnye-raboty/zalivka-fundamentov/",
 "https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/",
 "https://servis-remstroi.ru/uslugi/naruzhnaya-otdelka/obshivka-saydingom/",
 "https://servis-remstroi.ru/uslugi/remont-i-rekonstrukciya/remont-derevyannyh-domov/",
 "https://servis-remstroi.ru/uslugi/vnutrennyaya-otdelka/ukladka-plitki/"
]
class Outline(HTMLParser):
    def __init__(self):
        super().__init__(); self.depth=0; self.sect=0; self.curr=None; self.head=None; self.out=[]; self.capture=None; self.txt=""
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="section":
            self.sect+=1; self.curr={"index":self.sect,"id":a.get("id"),"class":a.get("class"),"headings":[]}
            self.out.append(self.curr)
        if tag in ("h1","h2","h3") and self.curr is not None:
            self.capture=tag; self.txt=""
    def handle_data(self,data):
        if self.capture: self.txt+=data
    def handle_endtag(self,tag):
        if tag==self.capture and self.curr is not None:
            self.curr["headings"].append(self.txt.strip()[:160]); self.capture=None; self.txt=""
        if tag=="section": self.curr=None
url_data=[]
for url in urls:
    entry={"url":url}
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req,timeout=25) as resp:
            body=resp.read(6*1024*1024).decode("utf-8","replace")
            parser=Outline(); parser.feed(body)
            entry.update({"status":resp.status,"title":(re.search(r"<title[^>]*>(.*?)</title>",body,re.I|re.S).group(1).strip() if re.search(r"<title[^>]*>(.*?)</title>",body,re.I|re.S) else None),"sections":parser.out[:20],"main_classes":re.findall(r"<main[^>]*class=[\"']([^\"']+)",body,re.I)[:2]})
    except Exception as exc: entry["error"]=type(exc).__name__+": "+str(exc)
    url_data.append(entry)
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
report={"selected_files":files,"service_pages":service_pages,"service_page_count":len(service_pages),"relevant_assets":assets[:400],"live_outline":url_data}
(out/"service_gallery_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
for path,text in files.items():
    print("\n========== "+path+" ==========")
    print(text[:22000])
print("\n========== SERVICE PAGE COUNT/PATHS ==========")
print(len(service_pages)); print("\n".join(service_pages))
print("\n========== LIVE OUTLINE ==========")
print(json.dumps(url_data,ensure_ascii=False,indent=2))
print("\n========== ASSETS ==========")
print("\n".join(assets[:400]))
