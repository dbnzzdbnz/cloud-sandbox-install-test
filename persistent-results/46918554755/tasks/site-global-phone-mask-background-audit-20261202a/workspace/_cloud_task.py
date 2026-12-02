from __future__ import annotations
import os, sys, json, re, hashlib, traceback
from pathlib import Path
from xml.etree import ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient, SiteHandlerError

SITE = "https://servis-remstroi.ru"
ART = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
ART.mkdir(parents=True, exist_ok=True)
api = SiteFilesApiClient.from_environment()

class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
    def handle_starttag(self, tag, attrs):
        if tag.lower()=="a":
            href=dict(attrs).get("href")
            if href: self.links.append(href)

report={
    "status":"started",
    "read_only":True,
    "database_accessed":False,
    "database_modified":False,
    "site_files_modified":False,
    "credentials_emitted":False,
    "inventory":{"completed":False,"item_count":0,"sample":[],"relevant_source_files":0,"source_files_scanned":0},
    "source_findings":{"phone_related_files":[],"mask_related_files":[],"background_related_files":[]},
    "browser_audit":{"completed":False,"pages_checked":0,"page_errors":[],"pages":[]},
    "summary":{"pages_with_forms":0,"pages_with_phone_candidates":0,"phone_candidates_total":0,"pages_with_no_detectable_phone_mask":0,"distinct_nontransparent_backgrounds":{}}
}

# 1. Inventory the public web root. No file writes are performed.
items=api.walk_all("",limit=500,max_depth=16,max_entries=100000,include_hidden=False)
report["inventory"]["completed"]=True
report["inventory"]["item_count"]=len(items)
report["inventory"]["sample"]=items[:20]

# Read public source files to find actual shared form/mask and page background implementation.
source_exts={".php",".phtml",".html",".htm",".js",".css"}
skip_parts={".git",".well-known","cloud-agent","vendor","node_modules","cache","tmp","temp","logs","backups","backup","config","private","storage"}
phone_pat=re.compile(r"type\s*=\s*['" + '"' + r"]tel|inputmode|name\s*=\s*['" + '"' + r"][^'" + '"' + r"]*(?:phone|tel)|id\s*=\s*['" + '"' + r"][^'" + '"' + r"]*(?:phone|tel)|placeholder\s*=\s*['" + '"' + r"][^'" + '"' + r"]*(?:тел|phone|номер)|intl[-_ ]?tel|phone[-_ ]?input|telephone",re.I)
mask_pat=re.compile(r"mask|imask|inputmask|intlTelInput|iti__|cleave|autoNumeric|phone",re.I)
bg_pat=re.compile(r"background(?:-color|-image)?\s*:|--[a-z0-9_-]*(?:bg|background)[a-z0-9_-]*\s*:",re.I)
form_pat=re.compile(r"<form\b|</form>|<input\b",re.I)
text_bytes_total=0
for item in items:
    if not isinstance(item,dict): continue
    path=item.get("path") or item.get("relative_path") or item.get("name")
    if not isinstance(path,str) or not path: continue
    parts=path.replace("\\","/").lower().split("/")
    if any(part in skip_parts for part in parts): continue
    ext=Path(path).suffix.lower()
    if ext not in source_exts: continue
    size=item.get("size") or item.get("size_bytes") or 0
    if isinstance(size,bool) or not isinstance(size,int): size=0
    if size>2_500_000 or text_bytes_total+size>24_000_000: continue
    try:
        raw=api.read_bytes(path)
        text=raw.decode("utf-8-sig",errors="replace")
    except Exception:
        continue
    text_bytes_total+=len(raw)
    report["inventory"]["source_files_scanned"]+=1
    lines=text.splitlines()
    def matches(pattern, limit=35):
        found=[]
        for i,line in enumerate(lines):
            if pattern.search(line):
                found.append({"line":i+1,"text":line.strip()[:500]})
                if len(found)>=limit: break
        return found
    phone=matches(phone_pat)
    masks=matches(mask_pat,45)
    bgs=matches(bg_pat,45) if ext==".css" or path.lower().endswith(".php") else []
    forms=matches(form_pat,20)
    if phone or forms:
        report["source_findings"]["phone_related_files"].append({"path":path,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"phone_lines":phone,"form_lines":forms})
    if masks:
        report["source_findings"]["mask_related_files"].append({"path":path,"lines":masks})
    if bgs:
        report["source_findings"]["background_related_files"].append({"path":path,"lines":bgs})
report["inventory"]["relevant_source_files"]=sum(len(x) for x in report["source_findings"].values())
report["inventory"]["source_bytes_read"]=text_bytes_total

# 2. Derive every service/category URL from the published sitemap and scrape /uslugi/ for any additional links.
routes={"/kontakty/","/uslugi/fundamentnye-raboty/zalivka-fundamentov/"}
try:
    sitemap=api.read_bytes("sitemap.xml")
    root=ET.fromstring(sitemap)
    for el in root.iter():
        if el.tag.endswith("loc") and el.text:
            u=urlparse(el.text.strip())
            if u.netloc.lower()=="servis-remstroi.ru":
                routes.add(u.path or "/")
except Exception as exc:
    report["browser_audit"]["sitemap_error"]=type(exc).__name__

# Gather links from top-level service categories; include service detail pages even if absent from sitemap.
with sync_playwright() as p:
    browser=p.chromium.launch(channel="chrome",headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
    context=browser.new_context(viewport={"width":1365,"height":900},is_mobile=False)
    for seed in ["/uslugi/","/uslugi/fundamentnye-raboty/","/uslugi/krovelnye-raboty/","/uslugi/naruzhnaya-otdelka/","/uslugi/pristroiki-i-dop-raboty/","/uslugi/remont-i-rekonstrukciya/","/uslugi/vnutrennyaya-otdelka/"]:
        try:
            resp=context.request.get(SITE+seed,timeout=30000)
            if resp.status!=200: continue
            parser=LinkParser(); parser.feed(resp.text())
            for href in parser.links:
                parsed=urlparse(href)
                if parsed.netloc and parsed.netloc.lower() not in {"servis-remstroi.ru","www.servis-remstroi.ru"}: continue
                path=parsed.path or "/"
                if path.startswith("/uslugi/"): routes.add(path)
        except Exception:
            pass

    # Audit all categories and individual service pages. Also inspect forms on the general site pages.
    audit_routes=sorted(routes)
    for route in audit_routes:
        page=context.new_page()
        page_result={"route":route,"http":None,"form_count":0,"forms":[],"backgrounds":{}}
        try:
            response=page.goto(SITE+route,wait_until="domcontentloaded",timeout=25000)
            page_result["http"]=response.status if response else None
            if response and response.status==200:
                page_result["title"]=page.title()
                page_result["backgrounds"]=page.evaluate("""() => {
                  const sels=['html','body','header','main','footer','#app','.page','.page-wrapper',
                    '.content','.main-content','.site-content','.service-page','.service-detail',
                    '.category-page','.container','.wrapper','.main','.content-wrapper'];
                  const out={};
                  for(const sel of sels){
                    const el=document.querySelector(sel);
                    if(!el) continue;
                    const st=getComputedStyle(el), r=el.getBoundingClientRect();
                    out[sel]={tag:el.tagName,className:String(el.className||'').slice(0,180),
                      backgroundColor:st.backgroundColor,backgroundImage:st.backgroundImage,
                      color:st.color,visible:r.width>0&&r.height>0,top:Math.round(r.top),
                      height:Math.round(r.height)};
                  }
                  return {bodyBg:getComputedStyle(document.body).backgroundColor,
                    htmlBg:getComputedStyle(document.documentElement).backgroundColor,
                    elements:out,
                    bodyClass:document.body.className,
                    bodyDataTheme:document.body.getAttribute('data-theme')};
                }""")
                forms=page.locator("form")
                page_result["form_count"]=forms.count()
                for fi in range(min(forms.count(),20)):
                    form=forms.nth(fi)
                    info=form.evaluate("""el => ({
                      action:el.getAttribute('action'),method:el.getAttribute('method'),
                      id:el.id,className:String(el.className||'').slice(0,200),
                      fields:[...el.querySelectorAll('input,textarea,select,button')].map(x=>({
                        tag:x.tagName,type:x.getAttribute('type'),name:x.getAttribute('name'),
                        id:x.id,placeholder:x.getAttribute('placeholder'),
                        value:x.value||'',inputMode:x.getAttribute('inputmode'),
                        pattern:x.getAttribute('pattern'),maxLength:x.maxLength,
                        dataMask:x.getAttribute('data-mask'),
                        dataInputmask:x.getAttribute('data-inputmask'),
                        autocomplete:x.getAttribute('autocomplete')
                      }))
                    })""")
                    form_candidates=[]
                    for field in info["fields"]:
                        label=" ".join(str(field.get(k) or "") for k in ["type","name","id","placeholder","dataMask","dataInputmask"]).lower()
                        if any(x in label for x in ["phone","tel","тел","номер","mobile","мобил"]):
                            form_candidates.append(field)
                    # Test the mask by typing, never submitting the form.
                    test_results=[]
                    for field in form_candidates[:5]:
                        selectors=[]
                        if field.get("id"): selectors.append(f'#{field["id"]}')
                        elif field.get("name"): selectors.append(f'[name="{field["name"]}"]')
                        elif field.get("placeholder"): selectors.append(f'input[placeholder="{field["placeholder"]}"]')
                        if not selectors: continue
                        try:
                            loc=form.locator(selectors[0]).first
                            awaitable=loc.is_visible()
                            if awaitable:
                                loc.click(timeout=1000)
                                loc.fill("")
                                loc.press_sequentially("89991234567",delay=25)
                                test_results.append({"field":field,"typed_test_value":loc.input_value(),"mask_changed_value":loc.input_value()!="89991234567"})
                        except Exception as exc:
                            test_results.append({"field":field,"test_error":type(exc).__name__})
                    page_result["forms"].append({"form":info,"phone_candidates":form_candidates,"typing_tests":test_results})
                if page_result["form_count"]:
                    report["summary"]["pages_with_forms"]+=1
                phone_count=sum(len(f["phone_candidates"]) for f in page_result["forms"])
                report["summary"]["phone_candidates_total"]+=phone_count
                if phone_count:
                    report["summary"]["pages_with_phone_candidates"]+=1
                if phone_count and not any(t.get("mask_changed_value") for f in page_result["forms"] for t in f["typing_tests"]):
                    report["summary"]["pages_with_no_detectable_phone_mask"]+=1
        except Exception as exc:
            page_result["error"]=type(exc).__name__+": "+str(exc)[:300]
            report["browser_audit"]["page_errors"].append({"route":route,"error":page_result["error"]})
        report["browser_audit"]["pages"].append(page_result)
        page.close()
    browser.close()

report["browser_audit"]["pages_checked"]=len(report["browser_audit"]["pages"])
report["browser_audit"]["route_count"]=len(routes)
# Summarize backgrounds for fast comparison by exact CSS values.
bg_summary={}
for page in report["browser_audit"]["pages"]:
    for selector,info in page.get("backgrounds",{}).get("elements",{}).items():
        if not info.get("visible"): continue
        key=(selector,info.get("backgroundColor"),info.get("backgroundImage"))
        bg_summary.setdefault(str(key),[]).append(page["route"])
report["summary"]["distinct_nontransparent_backgrounds"]={k:v[:12] for k,v in bg_summary.items()}
report["status"]="success" if not report["browser_audit"]["page_errors"] else "partial"
(ART/"site-global-phone-background-audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("SITE_GLOBAL_PHONE_BACKGROUND_AUDIT="+report["status"].upper())
print(json.dumps(report,ensure_ascii=False,indent=2))
