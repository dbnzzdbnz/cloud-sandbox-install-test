from __future__ import annotations
import os, sys, json, hashlib, re
from pathlib import Path
from xml.etree import ElementTree as ET
from html.parser import HTMLParser
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

SITE = "https://servis-remstroi.ru"
ROUTES = ["/","/kontakty/","/nashi-raboty/","/otzyvy/","/privacy/","/uslugi/","/uslugi/fundamentnye-raboty/","/uslugi/fundamentnye-raboty/gidroizolyatsiya-fundamenta/","/uslugi/fundamentnye-raboty/lentochnye-fundamenty/","/uslugi/fundamentnye-raboty/monolitnye-osnovaniya/","/uslugi/fundamentnye-raboty/otmostka-vokrug-doma/","/uslugi/fundamentnye-raboty/remont-staryh-fundamentov/","/uslugi/fundamentnye-raboty/usilenie-i-ukreplenie/","/uslugi/fundamentnye-raboty/uteplenie-tsokolya/","/uslugi/fundamentnye-raboty/zalivka-fundamentov/","/uslugi/krovelnye-raboty/","/uslugi/krovelnye-raboty/metallocherepitsa-i-profnastil/","/uslugi/krovelnye-raboty/montazh-krovli-s-nulya/","/uslugi/krovelnye-raboty/montazh-myagkoy-krovli/","/uslugi/krovelnye-raboty/polnaya-zamena-krovli/","/uslugi/krovelnye-raboty/remont-protechek/","/uslugi/krovelnye-raboty/remont-stropilnoy-sistemy/","/uslugi/krovelnye-raboty/uteplenie-i-gidroizolyatsiya-kryshi/","/uslugi/krovelnye-raboty/vodostoki-i-krovelnye-elementy/","/uslugi/naruzhnaya-otdelka/","/uslugi/naruzhnaya-otdelka/kompleksnaya-otdelka-fasada/","/uslugi/naruzhnaya-otdelka/obnovlenie-vneshnego-vida-doma/","/uslugi/naruzhnaya-otdelka/obshivka-saydingom/","/uslugi/naruzhnaya-otdelka/otdelka-blok-hausom-i-derevom/","/uslugi/naruzhnaya-otdelka/otdelka-tsokolya/","/uslugi/naruzhnaya-otdelka/pokraska-i-zaschita-dereva/","/uslugi/naruzhnaya-otdelka/remont-i-vosstanovlenie-fasada/","/uslugi/naruzhnaya-otdelka/uteplenie-fasada/","/uslugi/pristroiki-i-dop-raboty/","/uslugi/pristroiki-i-dop-raboty/betonnye-raboty/","/uslugi/pristroiki-i-dop-raboty/naruzhnye-lestnitsy/","/uslugi/pristroiki-i-dop-raboty/navesy/","/uslugi/pristroiki-i-dop-raboty/podgotovka-osnovaniya/","/uslugi/pristroiki-i-dop-raboty/remont-kryltsa-i-vhodnoy-gruppy/","/uslugi/pristroiki-i-dop-raboty/stroitelstvo-pristroek/","/uslugi/pristroiki-i-dop-raboty/terrasy-i-verandy/","/uslugi/remont-i-rekonstrukciya/","/uslugi/remont-i-rekonstrukciya/kapitalnyy-remont/","/uslugi/remont-i-rekonstrukciya/kompleksnyy-remont-domov/","/uslugi/remont-i-rekonstrukciya/rekonstruktsiya-zdaniy/","/uslugi/remont-i-rekonstrukciya/remont-derevyannyh-domov/","/uslugi/remont-i-rekonstrukciya/remont-otdelnyh-pomescheniy/","/uslugi/remont-i-rekonstrukciya/remont-pristroek/","/uslugi/remont-i-rekonstrukciya/vosstanovlenie-konstruktsiy/","/uslugi/remont-i-rekonstrukciya/zamena-povrezhdyonnyh-elementov/","/uslugi/vnutrennyaya-otdelka/","/uslugi/vnutrennyaya-otdelka/chernovaya-i-chistovaya-otdelka/","/uslugi/vnutrennyaya-otdelka/montazh-gipsokartona/","/uslugi/vnutrennyaya-otdelka/otdelka-panelyami-i-derevom/","/uslugi/vnutrennyaya-otdelka/otdelka-potolkov/","/uslugi/vnutrennyaya-otdelka/pokraska-sten-i-potolkov/","/uslugi/vnutrennyaya-otdelka/shtukaturka-i-shpaklyovka/","/uslugi/vnutrennyaya-otdelka/ukladka-laminata-i-napolnyh-pokrytiy/","/uslugi/vnutrennyaya-otdelka/ukladka-plitki/","/video-otzyvy/"]
ART = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
ART.mkdir(parents=True, exist_ok=True)
api = SiteFilesApiClient.from_environment()

class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
        self.skip=0
    def handle_starttag(self, tag, attrs):
        if tag in {"script","style","noscript"}:
            self.skip += 1
    def handle_endtag(self, tag):
        if tag in {"script","style","noscript"} and self.skip:
            self.skip -= 1
    def handle_data(self, data):
        if not self.skip and data and data.strip():
            self.parts.append(data.strip())

def page_text(body):
    parser=VisibleText()
    parser.feed(body)
    return re.sub(r"\\s+", " ", " ".join(parser.parts))

report = {
    "status":"started",
    "routes_expected":len(ROUTES),
    "routes_unique":len(set(ROUTES)),
    "routes_checked":0,
    "http_errors":[],
    "review_verification":{},
    "root_files_before":{},
    "created_files":[],
    "preexisting_files_preserved":[],
    "database_accessed":False,
    "database_modified":False,
    "credentials_emitted":False,
    "site_files_modified":False
}
assert len(ROUTES)==60 and len(set(ROUTES))==60

# Validate the actual published review without assuming exact HTML quote entities.
with sync_playwright() as p:
    request=p.request.new_context(timeout=30000)
    for key, route in [("homepage","/"),("reviews","/otzyvy/")]:
        response=request.get(SITE+route)
        assert response.status==200, f"{route} returned HTTP {response.status}"
        text=page_text(response.text())
        assert "Отличная команда" in text and "Анна и Сергей" in text, f"Published review is missing from {route}"
        report["review_verification"][key]={"http":response.status,"review_phrase_present":True,"authors_present":True,"visible_text_chars":len(text)}

    # Check every public URL just before producing the sitemap.
    statuses={}
    for route in ROUTES:
        try:
            response=request.get(SITE+route)
            status=response.status
        except Exception as exc:
            status=None
            report["http_errors"].append({"route":route,"error_type":type(exc).__name__})
        statuses[route]=status
        if status != 200:
            report["http_errors"].append({"route":route,"status":status})
    report["routes_checked"]=len(statuses)
    report["route_statuses"]=statuses
    request.dispose()

assert not report["http_errors"], "At least one URL failed; no write performed."

# Confirm absence. Do not overwrite any pre-existing file.
for path in ["sitemap.xml","robots.txt"]:
    if api.exists(path):
        meta=api.stat(path)
        report["root_files_before"][path]={"exists":True,"size":meta.get("size"),"sha256":api.hash(path).get("sha256")}
        report["preexisting_files_preserved"].append(path)
    else:
        report["root_files_before"][path]={"exists":False}

ns="http://www.sitemaps.org/schemas/sitemap/0.9"
ET.register_namespace("",ns)
urlset=ET.Element(f"{{{ns}}}urlset")
for route in ROUTES:
    node=ET.SubElement(urlset,f"{{{ns}}}url")
    ET.SubElement(node,f"{{{ns}}}loc").text=SITE+route
sitemap_bytes=ET.tostring(urlset,encoding="utf-8",xml_declaration=True)
parsed=ET.fromstring(sitemap_bytes)
locs=[node.text for node in parsed.findall(f"{{{ns}}}url/{{{ns}}}loc")]
assert len(locs)==60 and len(set(locs))==60
robots_bytes=("User-agent: *\\nAllow: /\\n\\nSitemap: https://servis-remstroi.ru/sitemap.xml\\n").encode("utf-8")

to_create=[]
if not report["root_files_before"]["sitemap.xml"]["exists"]:
    to_create.append(("sitemap.xml",sitemap_bytes))
if not report["root_files_before"]["robots.txt"]["exists"]:
    to_create.append(("robots.txt",robots_bytes))

created=[]
try:
    for path, content in to_create:
        if api.exists(path):
            raise RuntimeError(f"{path} appeared after preflight; refusing overwrite.")
        if len(content)>1024*1024:
            raise RuntimeError(f"{path} exceeds single-request write limit.")
        result=api.write_bytes(path,content,create_parents=False)
        created.append(path)
        report["created_files"].append({"path":path,"bytes":len(content),"sha256":hashlib.sha256(content).hexdigest(),"handler_result":result})
        actual=api.read_bytes(path)
        assert actual==content, f"Read-back mismatch for {path}"
        assert api.hash(path).get("sha256")==hashlib.sha256(content).hexdigest(), f"SHA mismatch for {path}"

    with sync_playwright() as p:
        request=p.request.new_context(timeout=30000)
        sm=request.get(SITE+"/sitemap.xml")
        rb=request.get(SITE+"/robots.txt")
        assert sm.status==200, f"sitemap.xml HTTP {sm.status}"
        assert rb.status==200, f"robots.txt HTTP {rb.status}"
        final_xml=ET.fromstring(sm.body())
        final_locs=[node.text for node in final_xml.findall(f"{{{ns}}}url/{{{ns}}}loc")]
        assert len(final_locs)==60 and len(set(final_locs))==60
        assert set(final_locs)=={SITE+route for route in ROUTES}
        assert "Sitemap: https://servis-remstroi.ru/sitemap.xml" in rb.text()
        request.dispose()
    report["final_checks"]={"sitemap_http":sm.status,"robots_http":rb.status,"sitemap_urls":len(final_locs),"sitemap_urls_unique":True,"robots_sitemap_directive":True}
    report["site_files_modified"]=bool(created)
    report["status"]="success"
except Exception:
    rollback_errors=[]
    for path in reversed(created):
        try:
            api.delete(path)
        except Exception as exc:
            rollback_errors.append({"path":path,"error_type":type(exc).__name__})
    report["rollback_errors"]=rollback_errors
    report["rolled_back_created_files"]=created
    raise
finally:
    (ART/"sitemap-robots-publication-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")

print("ROOT_SITEMAP_ROBOTS=SUCCESS")
print(json.dumps(report,ensure_ascii=False,indent=2))
