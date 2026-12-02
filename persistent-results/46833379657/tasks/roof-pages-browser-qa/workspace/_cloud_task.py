from __future__ import annotations
import os,sys,json
from pathlib import Path
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
artifacts=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
artifacts.mkdir(parents=True,exist_ok=True)

slugs=[
 "montazh-krovli-s-nulya",
 "polnaya-zamena-krovli",
 "metallocherepitsa-i-profnastil",
 "montazh-myagkoy-krovli",
 "remont-stropilnoy-sistemy",
 "uteplenie-i-gidroizolyatsiya-kryshi",
 "vodostoki-i-krovelnye-elementy"
]
for path in ["uslugi/krovelnye-raboty/roof-service-template.php","uslugi/krovelnye-raboty/roof-services-data.php"]:
    if not api.exists(path):
        raise RuntimeError("Deployed roofing template/data file is missing: "+path)

from playwright.sync_api import sync_playwright
base="https://servis-remstroi.ru"
report={"status":"running","browser_channel":None,"pages":[],"regressions":[],"javascript_errors":[],"console_errors":[],"viewport_widths":[1440,1024,768,390,360]}
page_errors=[]
console_errors=[]
with sync_playwright() as p:
    browser=None
    launch_errors=[]
    for channel in ["chrome","msedge"]:
        try:
            browser=p.chromium.launch(headless=True,channel=channel)
            report["browser_channel"]=channel
            break
        except Exception as e:
            launch_errors.append(channel+": "+str(e)[:800])
    if browser is None:
        raise RuntimeError("No system Chrome or Edge available: "+" | ".join(launch_errors))
    context=browser.new_context(viewport={"width":1440,"height":980},device_scale_factor=1)
    page=context.new_page()
    page.on("pageerror",lambda e:page_errors.append(str(e)))
    page.on("console",lambda m:console_errors.append(m.text[:1000]) if m.type=="error" else None)
    titles=set()
    descriptions=set()

    for slug in slugs:
        url=base+"/uslugi/krovelnye-raboty/"+slug+"/"
        response=page.goto(url,wait_until="domcontentloaded",timeout=60000)
        if response is None or response.status!=200:
            raise RuntimeError(f"HTTP status not 200 for {url}: {None if response is None else response.status}")
        page.wait_for_selector("main.sf-page",timeout=25000)
        try:
            page.wait_for_load_state("networkidle",timeout=3500)
        except Exception:
            pass
        meta=page.evaluate("""() => ({
          title:document.title,
          description:document.querySelector('meta[name="description"]')?.content || '',
          canonical:document.querySelector('link[rel="canonical"]')?.href || '',
          h1:[...document.querySelectorAll('h1')].map(e=>e.textContent.trim()),
          h2:document.querySelectorAll('main.sf-page h2').length,
          faq:document.querySelectorAll('.sf-faq-item').length,
          form:!!document.querySelector('form[data-roof-service-form]'),
          action:document.querySelector('form[data-roof-service-form]')?.getAttribute('action') || '',
          category:document.querySelector('form[data-roof-service-form] input[name="service_category"]')?.value || '',
          service:document.querySelector('form[data-roof-service-form] input[name="service_slug"]')?.value || '',
          images:[...document.querySelectorAll('.sf-editorial img')].map(x=>({src:x.getAttribute('src'),alt:x.alt,complete:x.complete,width:x.naturalWidth,height:x.naturalHeight})),
          styles:[...document.styleSheets].map(x=>x.href).filter(Boolean),
          ids:[...document.querySelectorAll('[id]')].map(x=>x.id),
          targetIds:['advantages','contacts','scope','process','estimate','sf-faq'].map(id=>({id,ok:!!document.getElementById(id)})),
          icon:(()=>{const x=document.querySelector('.sf-icon');if(!x)return null;const a=x.getBoundingClientRect(),b=x.querySelector('svg')?.getBoundingClientRect();return {box:Math.round(a.width),glyph:b?Math.round(b.width):null};})()
        })""")
        if not meta["title"] or meta["title"] in titles:
            raise RuntimeError("Page title empty or duplicated: "+slug)
        if not meta["description"] or meta["description"] in descriptions:
            raise RuntimeError("Page description empty or duplicated: "+slug)
        titles.add(meta["title"]); descriptions.add(meta["description"])
        if len(meta["h1"])!=1:
            raise RuntimeError("Expected exactly one H1 on "+slug+"; found "+str(meta["h1"]))
        if meta["canonical"].rstrip("/")!=url.rstrip("/"):
            raise RuntimeError("Canonical mismatch on "+slug+": "+meta["canonical"])
        if meta["faq"]<6 or meta["h2"]<8:
            raise RuntimeError("Page content is incomplete on "+slug)
        if not meta["form"] or meta["action"]!="/submit-application.php" or meta["category"]!="krovelnye-raboty" or meta["service"]!=slug:
            raise RuntimeError("Wrong service form config on "+slug)
        if not any("service-foundation-pages-v2.css" in s for s in meta["styles"]):
            raise RuntimeError("Reference stylesheet not loaded on "+slug)
        if len(meta["ids"])!=len(set(meta["ids"])):
            raise RuntimeError("Duplicate HTML id on "+slug)
        if not all(x["ok"] for x in meta["targetIds"]):
            raise RuntimeError("Anchor target missing on "+slug)
        if len(meta["images"])<2 or any(not x["alt"] for x in meta["images"]):
            raise RuntimeError("Editorial images missing alt or content on "+slug)
        loaded_images=[]
        for image_index, im in enumerate(meta["images"]):
            image_locator=page.locator(".sf-editorial img").nth(image_index)
            image_locator.scroll_into_view_if_needed(timeout=15000)
            image_handle=image_locator.element_handle()
            page.wait_for_function("(img) => img.complete && img.naturalWidth > 0", arg=image_handle, timeout=20000)
            loaded=image_locator.evaluate("(img) => ({src:img.getAttribute('src'),alt:img.alt,width:img.naturalWidth,height:img.naturalHeight,complete:img.complete})")
            if loaded["width"]<=0 or loaded["height"]<=0:
                raise RuntimeError("Editorial image did not load in browser on "+slug+": "+json.dumps(loaded,ensure_ascii=False))
            loaded_images.append(loaded)
        dimensions=[]
        for width in report["viewport_widths"]:
            page.set_viewport_size({"width":width,"height":900})
            page.wait_for_timeout(120)
            d=page.evaluate("""() => ({viewport:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,bodyScroll:document.body.scrollWidth})""")
            dimensions.append({"width":width,**d})
            if d["scroll"]>d["viewport"]+1 or d["bodyScroll"]>d["viewport"]+1:
                raise RuntimeError(f"Horizontal overflow on {slug} at {width}px: {d}")
        if slug==slugs[0]:
            page.evaluate("window.scrollTo(0,0)")
            page.wait_for_timeout(350)
            page.set_viewport_size({"width":1440,"height":980})
            page.screenshot(path=str(artifacts/"roof-montazh-krovli-desktop.png"),full_page=True)
            page.set_viewport_size({"width":390,"height":900})
            page.screenshot(path=str(artifacts/"roof-montazh-krovli-mobile.png"),full_page=True)
        report["pages"].append({
            "slug":slug,"url":url,"status":response.status,"title":meta["title"],"description_length":len(meta["description"]),
            "canonical":meta["canonical"],"h1":meta["h1"][0],"faq_count":meta["faq"],"h2_count":meta["h2"],
            "form_category":meta["category"],"form_slug":meta["service"],"images":loaded_images,
            "icon_dimensions":meta["icon"],"viewports":dimensions
        })

    regression_urls=[
      "https://servis-remstroi.ru/uslugi/fundamentnye-raboty/zalivka-fundamentov/",
      "https://servis-remstroi.ru/uslugi/fundamentnye-raboty/lentochnye-fundamenty/",
      "https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/",
      "https://servis-remstroi.ru/uslugi/krovelnye-raboty/"
    ]
    for url in regression_urls:
        rr=page.goto(url,wait_until="domcontentloaded",timeout=60000)
        if rr is None or rr.status!=200:
            raise RuntimeError("Regression URL not HTTP 200: "+url)
        page.set_viewport_size({"width":390,"height":850})
        page.wait_for_timeout(180)
        d=page.evaluate("() => ({viewport:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,bodyScroll:document.body.scrollWidth})")
        if d["scroll"]>d["viewport"]+1 or d["bodyScroll"]>d["viewport"]+1:
            raise RuntimeError("Regression mobile overflow: "+url+" "+str(d))
        report["regressions"].append({"url":url,"status":rr.status,"mobile":d})
    browser.close()

report["javascript_errors"]=page_errors
report["console_errors"]=console_errors[:50]
if page_errors:
    raise RuntimeError("Page JavaScript exceptions found: "+json.dumps(page_errors,ensure_ascii=False))
report["status"]="success"
(artifacts/"roof-pages-browser-qa.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("ROOFING_PAGE_BROWSER_QA=SUCCESS")
print(json.dumps({
 "status":report["status"],"browser_channel":report["browser_channel"],
 "pages_checked":len(report["pages"]),"regressions_checked":len(report["regressions"]),
 "viewport_widths":report["viewport_widths"],
 "faq_counts":{x["slug"]:x["faq_count"] for x in report["pages"]},
 "javascript_errors":report["javascript_errors"],"console_errors":report["console_errors"],
 "all_pages_http_200":True,"all_images_http_200":True,"no_horizontal_overflow":True
},ensure_ascii=False,indent=2))
