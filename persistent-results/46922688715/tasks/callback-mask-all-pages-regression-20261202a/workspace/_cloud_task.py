from __future__ import annotations
import os,sys,json
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

SITE="https://servis-remstroi.ru"
EXPECTED="+7 (999) 123-45-67"
api=SiteFilesApiClient.from_environment()
art=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); art.mkdir(parents=True,exist_ok=True)
root=ET.fromstring(api.read_bytes("sitemap.xml"))
routes=sorted({
    (urlparse(el.text.strip()).path or "/")
    for el in root.iter()
    if el.tag.endswith("loc") and el.text
    and urlparse(el.text.strip()).netloc.lower() in {"servis-remstroi.ru","www.servis-remstroi.ru"}
})
report={
 "status":"started","routes_expected":len(routes),"pages_checked":0,
 "http_errors":[],"missing_callback_fields":[],"mask_failures":[],
 "callback_masks_tested":0,"expected_format":EXPECTED,
 "forms_submitted":0,"database_accessed":False,"database_modified":False,
 "site_files_modified":False,"credentials_emitted":False
}
with sync_playwright() as p:
    browser=p.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
    context=browser.new_context(viewport={"width":1280,"height":900})
    for route in routes:
        page=context.new_page()
        try:
            response=page.goto(SITE+route,wait_until="domcontentloaded",timeout=30000)
            if not response or response.status!=200:
                report["http_errors"].append({"route":route,"status":response.status if response else None})
            else:
                # The shared callback modal is in the DOM on every page. Trigger only its
                # phone input event directly, without submitting or opening the modal.
                result=page.evaluate("""() => {
                  const input=document.querySelector('#callback-form input[data-phone-mask]');
                  if(!input) return {found:false};
                  input.value='89991234567';
                  input.dispatchEvent(new Event('input',{bubbles:true}));
                  return {found:true,value:input.value};
                }""")
                if not result.get("found"):
                    report["missing_callback_fields"].append(route)
                else:
                    report["callback_masks_tested"]+=1
                    if result.get("value")!=EXPECTED:
                        report["mask_failures"].append({"route":route,"actual":result.get("value"),"expected":EXPECTED})
        except Exception as exc:
            report["http_errors"].append({"route":route,"error_type":type(exc).__name__,"message":str(exc)[:300]})
        report["pages_checked"]+=1
        page.close()
    browser.close()

report["status"]="success" if (
    report["pages_checked"]==len(routes)
    and not report["http_errors"]
    and not report["missing_callback_fields"]
    and not report["mask_failures"]
    and report["callback_masks_tested"]==len(routes)
) else "partial"
(art/"callback-mask-all-pages-regression.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("CALLBACK_MASK_ALL_PAGES="+report["status"].upper())
print(json.dumps(report,ensure_ascii=False,indent=2))
