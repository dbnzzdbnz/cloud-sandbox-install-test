import os, sys, json, re, hashlib, urllib.request, urllib.parse
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

api=SiteFilesApiClient.from_environment()
module=api.read_bytes("includes/service-gallery-slider.php")
footer=api.read_bytes("includes/footer.php")
module_text=module.decode("utf-8-sig")
footer_text=footer.decode("utf-8-sig")
assert 'data-service-works-gallery' in module_text
assert 'data-works-gallery' in module_text
assert 'service-gallery-slider.php' in footer_text
assert "preg_match('~^/uslugi(?:/|$)~'" in footer_text

sitemap_url="https://servis-remstroi.ru/sitemap.xml"
req=urllib.request.Request(sitemap_url,headers={"User-Agent":"Mozilla/5.0"})
with urllib.request.urlopen(req,timeout=25) as response:
    sitemap=response.read(5*1024*1024).decode("utf-8","replace")
all_urls=re.findall(r"<loc>\s*(https?://[^<]+)\s*</loc>",sitemap,re.I)
service_urls=sorted({u for u in all_urls if urllib.parse.urlparse(u).path.startswith("/uslugi/")})
if len(service_urls)<40:
    raise RuntimeError(f"Sitemap returned only {len(service_urls)} service URLs; refusing to treat incomplete set as full coverage.")

http_checks=[]
for url in service_urls:
    entry={"url":url}
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (compatible; ServiceGalleryAudit/1.0)"})
        with urllib.request.urlopen(req,timeout=12) as response:
            html=response.read(5*1024*1024).decode("utf-8","replace")
            gallery_count=len(re.findall(r'<section\b[^>]*data-service-works-gallery',html,re.I))
            legacy_static=len(re.findall(r'<section\b[^>]*class=["\'][^"\']*(?:sr|sf)-gallery-section',html,re.I))
            entry.update({"status":response.status,"gallery_count":gallery_count,"legacy_source_gallery_count":legacy_static,
                          "ok":response.status==200 and gallery_count==1 and legacy_static==0})
    except Exception as exc:
        entry.update({"error":type(exc).__name__+": "+str(exc),"ok":False})
    http_checks.append(entry)

nonservice_checks=[]
for url in ["https://servis-remstroi.ru/","https://servis-remstroi.ru/kontakty/","https://servis-remstroi.ru/otzyvy/"]:
    entry={"url":url}
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req,timeout=12) as response:
            html=response.read(5*1024*1024).decode("utf-8","replace")
            count=len(re.findall(r'<section\b[^>]*data-service-works-gallery',html,re.I))
            entry.update({"status":response.status,"service_gallery_count":count,"ok":response.status==200 and count==0})
    except Exception as exc:
        entry.update({"error":type(exc).__name__+": "+str(exc),"ok":False})
    nonservice_checks.append(entry)

browser_checks=[]
from playwright.sync_api import sync_playwright
chrome_path=os.path.join(os.environ.get("ProgramFiles",r"C:\Program Files"),"Google","Chrome","Application","chrome.exe")
if not os.path.isfile(chrome_path):
    raise RuntimeError("Installed Chrome was not found at "+chrome_path)
routes=[
 ("https://servis-remstroi.ru/uslugi/fundamentnye-raboty/zalivka-fundamentov/",{"width":1365,"height":900}),
 ("https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/",{"width":390,"height":844}),
 ("https://servis-remstroi.ru/uslugi/naruzhnaya-otdelka/obshivka-saydingom/",{"width":1365,"height":900}),
 ("https://servis-remstroi.ru/uslugi/remont-i-rekonstrukciya/remont-derevyannyh-domov/",{"width":390,"height":844}),
 ("https://servis-remstroi.ru/uslugi/vnutrennyaya-otdelka/ukladka-plitki/",{"width":1365,"height":900})
]
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome_path)
    for idx,(url,viewport) in enumerate(routes):
        page=browser.new_page(viewport=viewport)
        entry={"url":url,"viewport":viewport}
        try:
            response=page.goto(url,wait_until="domcontentloaded",timeout=30000)
            page.locator("[data-service-works-gallery]").wait_for(state="visible",timeout=10000)
            state=page.evaluate("""() => {
              const gallery=document.querySelector('[data-service-works-gallery]');
              const main=document.querySelector('main');
              const sections=Array.from(main ? main.children : []).filter(el=>el.tagName==='SECTION');
              return {
                galleryCount:document.querySelectorAll('[data-service-works-gallery]').length,
                cards:gallery ? gallery.querySelectorAll('[data-works-card]').length : 0,
                positioned:!!(gallery && gallery.dataset.positioned==='true'),
                precedingSections:sections.indexOf(gallery),
                legacyGalleryCount:main ? main.querySelectorAll('section[class*="gallery-section"]:not([data-service-works-gallery])').length : -1,
                interactiveInit:gallery ? gallery.dataset.interactiveInit==='true' : false,
                visible:!!(gallery && gallery.getBoundingClientRect().width>0),
                trackWidth:gallery ? Math.round(gallery.querySelector('[data-works-track]').clientWidth) : 0,
                trackScrollWidth:gallery ? Math.round(gallery.querySelector('[data-works-track]').scrollWidth) : 0
              };
            }""")
            entry.update(state)
            entry["http_status"]=response.status if response else None
            checks_ok=(entry["http_status"]==200 and state["galleryCount"]==1 and state["cards"]==20
                       and state["positioned"] and state["precedingSections"]==3 and state["legacyGalleryCount"]==0
                       and state["interactiveInit"] and state["visible"] and state["trackScrollWidth"]>state["trackWidth"])
            page.locator("[data-service-works-gallery] [data-works-next]").click()
            page.wait_for_timeout(250)
            scroll_after=page.locator("[data-service-works-gallery] [data-works-track]").evaluate("(el)=>el.scrollLeft")
            entry["arrow_scrolls"]=scroll_after>0
            page.locator("[data-service-works-gallery] [data-works-open-lightbox]").first.click()
            page.locator("[data-works-lightbox]").wait_for(state="visible",timeout=5000)
            entry["lightbox_opens"]=page.locator("[data-works-lightbox]").is_visible()
            # Click the visible close button, not the backdrop (the backdrop is intentionally behind the dialog).
            page.locator("button.works-lightbox-close").click()
            page.locator("[data-works-lightbox]").wait_for(state="hidden",timeout=5000)
            entry["close_button_works"]=not page.locator("[data-works-lightbox]").is_visible()
            page.locator("[data-service-works-gallery] [data-works-open-lightbox]").first.click()
            page.keyboard.press("Escape")
            page.locator("[data-works-lightbox]").wait_for(state="hidden",timeout=5000)
            entry["escape_closes"]=not page.locator("[data-works-lightbox]").is_visible()
            entry["ok"]=checks_ok and entry["arrow_scrolls"] and entry["lightbox_opens"] and entry["close_button_works"] and entry["escape_closes"]
            if viewport["width"]<500:
                page.screenshot(path=str(Path(os.environ["CLOUD_TASK_ARTIFACTS"])/f"service-gallery-mobile-{idx+1}.png"),full_page=False)
            else:
                page.screenshot(path=str(Path(os.environ["CLOUD_TASK_ARTIFACTS"])/f"service-gallery-desktop-{idx+1}.png"),full_page=False)
        except Exception as exc:
            entry.update({"ok":False,"error":type(exc).__name__+": "+str(exc)})
        browser_checks.append(entry)
        page.close()
    browser.close()

report={
 "status":"success" if all(x.get("ok") for x in http_checks) and all(x.get("ok") for x in nonservice_checks) and all(x.get("ok") for x in browser_checks) else "verification_incomplete",
 "module_sha256":hashlib.sha256(module).hexdigest(),
 "footer_sha256":hashlib.sha256(footer).hexdigest(),
 "module_bytes":len(module),
 "service_urls_in_sitemap":len(service_urls),
 "service_http_passed":sum(x.get("ok",False) for x in http_checks),
 "service_http_failed":[x for x in http_checks if not x.get("ok")],
 "nonservice_page_checks":nonservice_checks,
 "browser_checks":browser_checks,
 "database_accessed":False,
 "database_modified":False
}
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
(out/"service_gallery_full_verification.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
if report["status"]!="success":
    raise RuntimeError("Full service gallery verification had failures; see service_gallery_full_verification.json.")
