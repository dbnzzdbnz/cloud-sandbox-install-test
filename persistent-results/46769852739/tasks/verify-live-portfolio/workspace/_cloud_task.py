from __future__ import annotations
import json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

SITE = "https://servis-remstroi.ru"
report = {"status":"started","database_modified":False,"site_files_modified":False,"photos_modified":False,"videos_touched":False}
errors=[]
responses=[]
failed=[]

with sync_playwright() as p:
    chrome_path = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Google" / "Chrome" / "Application" / "chrome.exe"
    if not chrome_path.exists():
        chrome_path = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Google" / "Chrome" / "Application" / "chrome.exe"
    launch_options={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage"]}
    if chrome_path.exists():
        launch_options["executable_path"]=str(chrome_path)
    browser=p.chromium.launch(**launch_options)
    page=browser.new_page(viewport={"width":1365,"height":900})
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.on("requestfailed",lambda req: failed.append({"url":req.url,"failure":req.failure}))
    page.on("response",lambda resp: responses.append({"url":resp.url,"status":resp.status}) if ".webp" in resp.url else None)

    res=page.goto(SITE+"/nashi-raboty/",wait_until="domcontentloaded",timeout=90000)
    if res is None or res.status != 200:
        raise RuntimeError("Gallery URL did not return HTTP 200.")
    page.locator(".ow-card").first.wait_for(timeout=30000)
    page.wait_for_function("() => {let i=document.querySelector('.ow-card img');return i&&i.complete&&i.naturalWidth>0}",timeout=30000)
    page1_count=page.locator(".ow-card").count()

    page.locator(".ow-card").first.click()
    page.locator("[data-ow-lightbox][open]").wait_for(timeout=10000)
    light=page.locator("[data-ow-full-image]")
    first_src=light.get_attribute("src")
    page.wait_for_function("() => {let i=document.querySelector('[data-ow-full-image]');return i&&i.complete&&i.naturalWidth>0}",timeout=45000)
    first_dims=light.evaluate("(i)=>({width:i.naturalWidth,height:i.naturalHeight,complete:i.complete})")
    initial_count=page.locator("[data-ow-count]").inner_text()

    page.locator("[data-ow-next]").click()
    page.wait_for_function("() => document.querySelector('[data-ow-count]').textContent.trim().endsWith('002 / 285')",timeout=10000)
    page.wait_for_function("() => {let i=document.querySelector('[data-ow-full-image]');return i&&i.complete&&i.naturalWidth>0}",timeout=45000)
    after_next=page.locator("[data-ow-count]").inner_text()

    page.keyboard.press("ArrowRight")
    page.wait_for_function("() => document.querySelector('[data-ow-count]').textContent.trim().endsWith('003 / 285')",timeout=10000)
    page.wait_for_function("() => {let i=document.querySelector('[data-ow-full-image]');return i&&i.complete&&i.naturalWidth>0}",timeout=45000)
    after_keyboard=page.locator("[data-ow-count]").inner_text()

    # Verify a pointer drag produces one further image step.
    stage=page.locator("[data-ow-stage]")
    box=stage.bounding_box()
    if not box:
        raise RuntimeError("Lightbox stage has no bounding box.")
    start_x=box["x"]+box["width"]*0.72
    y=box["y"]+box["height"]*0.5
    page.mouse.move(start_x,y)
    page.mouse.down()
    page.mouse.move(start_x-130,y,steps=6)
    page.mouse.up()
    page.wait_for_function("() => document.querySelector('[data-ow-count]').textContent.trim().endsWith('004 / 285')",timeout=10000)
    page.wait_for_function("() => {let i=document.querySelector('[data-ow-full-image]');return i&&i.complete&&i.naturalWidth>0}",timeout=45000)
    after_drag=page.locator("[data-ow-count]").inner_text()

    page.locator("[data-ow-close]").click()
    page.goto(SITE+"/nashi-raboty/?page=2",wait_until="domcontentloaded",timeout=90000)
    page.locator(".ow-card").first.wait_for(timeout=20000)
    page2_count=page.locator(".ow-card").count()
    page.goto(SITE+"/nashi-raboty/?page=10",wait_until="domcontentloaded",timeout=90000)
    page.locator(".ow-card").first.wait_for(timeout=20000)
    page10_count=page.locator(".ow-card").count()
    page10_range=page.locator(".ow-section-heading p").inner_text()

    mobile=browser.new_page(viewport={"width":390,"height":844},device_scale_factor=2,is_mobile=True,has_touch=True)
    mobile.on("pageerror",lambda e: errors.append("mobile: "+str(e)))
    mobile.goto(SITE+"/nashi-raboty/",wait_until="domcontentloaded",timeout=90000)
    mobile.locator(".ow-card").first.wait_for(timeout=20000)
    mobile_count=mobile.locator(".ow-card").count()
    overflow=mobile.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth")
    nav_link_count=mobile.locator('a[href="/nashi-raboty/"]').count()

    report.update({
        "page_http_status":res.status,
        "page1_photos":page1_count,
        "page2_photos":page2_count,
        "page10_photos":page10_count,
        "page10_range":page10_range,
        "lightbox_first_source":first_src,
        "lightbox_first_dimensions":first_dims,
        "lightbox_initial_count":initial_count,
        "after_next_arrow":after_next,
        "after_keyboard":after_keyboard,
        "after_drag":after_drag,
        "mobile_page_photos":mobile_count,
        "mobile_horizontal_overflow":overflow,
        "mobile_gallery_links":nav_link_count,
        "webp_response_sample":responses[:30],
        "webp_response_failures":[x for x in responses if x["status"]>=400],
        "failed_requests":failed[:30],
        "javascript_errors":errors,
    })
    browser.close()

if report["page1_photos"] != 30 or report["page2_photos"] != 30 or report["page10_photos"] != 15:
    raise RuntimeError("Gallery pagination count mismatch.")
if report["after_next_arrow"] != "002 / 285" or report["after_keyboard"] != "003 / 285" or report["after_drag"] != "004 / 285":
    raise RuntimeError("Lightbox navigation did not advance correctly.")
if report["mobile_page_photos"] != 30 or report["mobile_horizontal_overflow"]:
    raise RuntimeError("Mobile layout test failed.")
if report["javascript_errors"]:
    raise RuntimeError("Browser JavaScript errors were detected.")
report["status"]="success"
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True,exist_ok=True)
(out/"portfolio-browser-smoke-test.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("PORTFOLIO_BROWSER_DIAGNOSTIC=SUCCESS")
print(json.dumps(report,ensure_ascii=False,indent=2))
