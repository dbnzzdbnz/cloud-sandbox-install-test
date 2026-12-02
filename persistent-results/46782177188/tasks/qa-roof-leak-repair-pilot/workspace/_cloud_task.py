import os,sys,shutil,json
from pathlib import Path
from playwright.sync_api import sync_playwright
base="https://servis-remstroi.ru"
path="/uslugi/krovelnye-raboty/remont-protechek/"
root=Path(os.environ["CLOUD_TASK_ARTIFACTS"]);root.mkdir(parents=True,exist_ok=True)
chrome=shutil.which("chrome") or shutil.which("chrome.exe")
if not chrome:
    for x in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if Path(x).exists():chrome=x;break
if not chrome:raise RuntimeError("Chrome not found")
report={"status":"running","desktop":{},"mobile":{},"errors":[],"failed_requests":[],"http_errors":[]}
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome)
    page=browser.new_page(viewport={"width":1440,"height":1200},device_scale_factor=1)
    page.on("pageerror",lambda e:report["errors"].append("pageerror: "+str(e)))
    page.on("console",lambda m:report["errors"].append("console: "+m.text) if m.type=="error" else None)
    page.on("requestfailed",lambda q:report["failed_requests"].append({"url":q.url,"failure":q.failure}))
    page.on("response",lambda r:report["http_errors"].append({"url":r.url,"status":r.status}) if r.status>=400 else None)
    response=page.goto(base+path,wait_until="networkidle",timeout=60000)
    page.wait_for_timeout(500)

    title=page.title()
    description=page.locator('meta[name="description"]').get_attribute("content")
    canonical=page.locator('link[rel="canonical"]').get_attribute("href")
    h1=page.locator("main h1").all_text_contents()
    h2=page.locator("main h2").all_text_contents()
    hero_h1_count=page.locator("main h1").count()

    # Force below-the-fold native lazy images to load before validating their dimensions.
    page.evaluate("""async()=>{
      const images=Array.from(document.querySelectorAll('main img')).filter(i=>i.getAttribute('src'));
      await Promise.all(images.map(async img=>{
        img.loading='eager';
        try { await img.decode(); } catch(e) {}
      }));
      window.scrollTo(0,0);
    }""")
    images=page.locator("main img").evaluate_all("""xs=>xs.filter(i=>i.getAttribute('src')).map(i=>({
      src:i.getAttribute('src'),
      alt:i.alt,
      widthAttr:i.getAttribute('width'),
      heightAttr:i.getAttribute('height'),
      width:i.naturalWidth,
      height:i.naturalHeight,
      loading:i.loading
    }))""")
    loaded_images=[i for i in images if i["width"]>0 and i["height"]>0]
    broken_images=[i for i in images if not i["width"] or not i["height"]]

    anchors=page.locator('main a[href*="#"]').evaluate_all("(xs)=>xs.map(a=>a.getAttribute('href'))")
    anchor_check=[]
    for href in anchors:
        fragment=href.split("#",1)[1] if "#" in href else ""
        anchor_check.append({"href":href,"exists":bool(fragment and page.locator("#"+fragment).count()==1)})

    form=page.locator("#sr-order-form")
    form_info={
      "count":form.count(),
      "action":form.get_attribute("action"),
      "method":form.get_attribute("method"),
      "form_type":form.locator('input[name="form_type"]').get_attribute("value"),
      "service_category":form.locator('input[name="service_category"]').get_attribute("value"),
      "service_slug":form.locator('input[name="service_slug"]').get_attribute("value"),
      "name_required":form.locator('input[name="name"]').get_attribute("required") is not None,
      "phone_required":form.locator('input[name="phone"]').get_attribute("required") is not None,
      "agreement_required":form.locator('input[name="agreement"]').get_attribute("required") is not None,
      "privacy_link":form.locator('input[name="agreement"] + span a').get_attribute("href"),
      "honeypot_present":form.locator('input[name="website"]').count()==1
    }
    # Invalid service slug with otherwise complete fields: should fail server-side
    # catalog validation (422) before any mail delivery is attempted. This is not a real lead.
    validation=page.request.post(base+"/submit-application.php",
      form={
        "form_type":"service",
        "service_category":"krovelnye-raboty",
        "service_slug":"__invalid-test-service__",
        "website":"",
        "name":"QA Test",
        "phone":"+7 (999) 000-00-00",
        "details":"Synthetic negative validation test; do not process.",
        "agreement":"1"
      },
      headers={"Origin":base,"Referer":base+path}
    )
    validation_body=validation.text()[:2500]

    gallery_count=page.locator("[data-sr-open]").count()
    gallery_first=page.locator("[data-sr-open]").first
    gallery_first.click()
    dialog=page.locator("[data-sr-lightbox]")
    dialog_open=dialog.evaluate("(d)=>d.open")
    initial_count=page.locator("[data-sr-light-count]").inner_text()
    page.locator("[data-sr-light-next]").click()
    next_count=page.locator("[data-sr-light-count]").inner_text()
    page.keyboard.press("ArrowRight")
    keyboard_count=page.locator("[data-sr-light-count]").inner_text()
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)
    dialog_closed=not dialog.evaluate("(d)=>d.open")

    page.screenshot(path=str(root/"roof-leaks-desktop.png"),full_page=True)

    report["desktop"]={
      "http":response.status if response else None,
      "title":title,"description":description,"canonical":canonical,
      "h1":h1,"h1_count":hero_h1_count,"h2_count":len(h2),"h2":h2,
      "image_count":len(images),"loaded_image_count":len(loaded_images),"broken_images":broken_images,
      "anchor_count":len(anchor_check),"bad_anchors":[x for x in anchor_check if not x["exists"]],
      "form":form_info,
      "invalid_catalog_post":{"http":validation.status,"body":validation_body},
      "gallery_cards":gallery_count,"dialog_open":dialog_open,
      "lightbox_initial":initial_count,"lightbox_after_next":next_count,
      "lightbox_after_keyboard":keyboard_count,"dialog_closes_on_escape":dialog_closed
    }

    # Mobile and tablet breakpoints: check document width and core controls.
    mobile_results=[]
    for width,height in [(390,844),(360,800),(768,1024),(1024,900)]:
        page.set_viewport_size({"width":width,"height":height})
        page.reload(wait_until="networkidle",timeout=60000)
        page.wait_for_timeout(200)
        sizes=page.evaluate("""()=>({
          viewport:document.documentElement.clientWidth,
          document:document.documentElement.scrollWidth,
          body:document.body.scrollWidth
        })""")
        mobile_results.append({
          "width":width,"height":height,**sizes,
          "no_horizontal_overflow":sizes["document"]<=sizes["viewport"]+1 and sizes["body"]<=sizes["viewport"]+1,
          "gallery_cards":page.locator("[data-sr-open]").count(),
          "form_visible_in_dom":page.locator("#sr-order-form").count()==1
        })
        if width==390:
            page.screenshot(path=str(root/"roof-leaks-mobile.png"),full_page=True)
            page.locator("[data-sr-open]").first.click()
            mobile_dialog=page.locator("[data-sr-lightbox]").evaluate("(d)=>d.open")
            page.locator("[data-sr-close]").click()
            mobile_close=not page.locator("[data-sr-lightbox]").evaluate("(d)=>d.open")
            report["mobile_dialog"]={"opens":mobile_dialog,"closes":mobile_close}

    report["mobile"]={"breakpoints":mobile_results}
    report["network"]={"http_errors":report["http_errors"],"failed_requests":report["failed_requests"]}
    checks=[
      response is not None and response.status==200,
      bool(title) and "Ремонт протечек" in title,
      bool(description) and len(description)>=90,
      canonical==base+path,
      h1==["Ремонт протечек"],
      len(h2)>=10,
      len(images)>=8,
      len(loaded_images)==len(images),
      len(anchor_check)>=5 and not [x for x in anchor_check if not x["exists"]],
      form_info["count"]==1 and form_info["action"]=="/submit-application.php" and form_info["method"].lower()=="post",
      form_info["form_type"]=="service" and form_info["service_category"]=="krovelnye-raboty" and form_info["service_slug"]=="remont-protechek",
      form_info["name_required"] and form_info["phone_required"] and form_info["agreement_required"] and form_info["honeypot_present"] and form_info["privacy_link"]=="/privacy/",
      validation.status==422,
      gallery_count==5 and dialog_open and initial_count=="01 / 05" and next_count=="02 / 05" and keyboard_count=="03 / 05" and dialog_closed,
      all(x["no_horizontal_overflow"] for x in mobile_results),
      len(report["errors"])==0,
      len(report["http_errors"])==0
    ]
    report["checks_passed"]=sum(bool(x) for x in checks)
    report["checks_total"]=len(checks)
    report["status"]="success" if all(checks) else "failed"
    (root/"roof-leaks-browser-qa.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))
    browser.close()
if report["status"]!="success":
    raise RuntimeError(f"Pilot QA failed {report['checks_passed']}/{report['checks_total']} checks.")
