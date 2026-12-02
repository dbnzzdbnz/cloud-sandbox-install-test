from __future__ import annotations
import os,sys,json,shutil,time,hashlib
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

SITE="https://servis-remstroi.ru"
api=SiteFilesApiClient.from_environment()
art=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
art.mkdir(parents=True,exist_ok=True)
report={"status":"started","read_only":True,"database_modified":False,"site_files_modified":False,"form_submissions":0,"credentials_emitted":False}
expected_quote="«Отличная команда! Ремонтировали наш деревянный дом — результат превзошёл ожидания. Быстро, качественно, красиво!»"

# Verify the published files exist and compare the shared review data with the homepage text.
files={}
for path in ["pages/contacts.php","kontakty/index.php","assets/css/contacts.css","pages/reviews.php","includes/header.php","includes/footer.php","includes/reviews-content.php"]:
    raw=api.read_bytes(path)
    files[path]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
home=api.read_bytes("pages/home.php").decode("utf-8-sig",errors="replace")
review_data=api.read_bytes("includes/reviews-content.php").decode("utf-8-sig",errors="replace")
assert expected_quote in home and expected_quote in review_data
report["published_files"]=files
report["source_review"]={"exact_text_present":True,"author":"Анна и Сергей","place":"Московская область","genuine_text_review_count":1}

chrome=shutil.which("chrome") or shutil.which("chrome.exe")
if not chrome:
    for candidate in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if Path(candidate).exists():
            chrome=candidate
            break
if not chrome:
    raise RuntimeError("Chrome executable was not found.")

page_reports={}
same_site_http_errors=[]
failed_requests=[]
page_errors=[]
link_statuses={}
retry_log=[]

with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome,args=["--no-sandbox","--disable-dev-shm-usage"])
    context=browser.new_context(viewport={"width":1440,"height":960})
    page=context.new_page()
    page.on("pageerror",lambda e: page_errors.append(str(e)))
    page.on("requestfailed",lambda req: failed_requests.append({"url":req.url,"failure":req.failure}))
    page.on("response",lambda resp: same_site_http_errors.append({"url":resp.url,"status":resp.status}) if resp.status>=400 and urlparse(resp.url).netloc.endswith("servis-remstroi.ru") else None)

    all_links=set()
    for route in ["/","/kontakty/","/otzyvy/","/video-otzyvy/"]:
        response=page.goto(SITE+route,wait_until="networkidle",timeout=90000)
        page.wait_for_timeout(250)
        assert response is not None and response.status==200, f"HTTP status error for {route}"
        h1=[x.strip() for x in page.locator("h1").all_text_contents() if x.strip()]
        canonical=page.locator('link[rel="canonical"]').get_attribute("href") if page.locator('link[rel="canonical"]').count() else None
        description=page.locator('meta[name="description"]').get_attribute("content") if page.locator('meta[name="description"]').count() else None
        page_reports[route]={"http_status":response.status,"title":page.title(),"h1":h1,"canonical":canonical,"description":description}
        for href in page.locator("a[href]").evaluate_all("(xs)=>xs.map(a=>a.href)"):
            u=urlparse(href)
            if u.scheme in ("http","https") and u.netloc.endswith("servis-remstroi.ru") and u.path:
                all_links.add(u.path + (("?"+u.query) if u.query else ""))

        if route=="/kontakty/":
            assert h1==["Контакты"]
            assert canonical==SITE+"/kontakty/"
            assert page.locator(".ct-contact-card[href='tel:+79152925564']").count()==1
            assert page.locator(".ct-contact-card[href='mailto:alex_stroy2015@mail.ru']").count()==1
            assert page.locator(".ct-contact-card[href='https://wa.me/79152925564']").count()==1
            assert page.locator(".ct-contact-card[href='https://max.ru/']").count()==1
            assert page.locator("[data-open-callback]").count()>=1
            assert page.locator("[data-open-contacts]").count()>=1
        elif route=="/otzyvy/":
            assert h1==["Отзывы"]
            assert canonical==SITE+"/otzyvy/"
            assert page.locator(".rv-review-card").count()==1
            assert expected_quote in page.locator(".rv-review-card").first.inner_text()
            assert "Анна и Сергей" in page.locator(".rv-review-card").first.inner_text()
            assert page.locator(".rv-directions-section .rv-direction-card").count()==6
            assert page.locator("a[href='/kontakty/']").count()>=1
        elif route=="/":
            assert page.locator('.nav a[href="/kontakty/"]').count()==1
        elif route=="/video-otzyvy/":
            assert h1==["Видеоотзывы"]
            assert page.locator("a[href='/otzyvy/']").count()>=1
            assert page.locator(".vt-card").count()==14

        if route in ("/kontakty/","/otzyvy/"):
            stylesheet="/assets/css/contacts.css" if route=="/kontakty/" else "/assets/css/reviews.css"
            style=page.locator(f'link[rel="stylesheet"][href="{stylesheet}"]')
            assert style.count()==1 and style.evaluate("(el)=>!!el.sheet")
            page.evaluate("document.querySelectorAll('img[loading=lazy]').forEach(i=>i.loading='eager')")
            page.wait_for_timeout(500)
            broken_images=page.locator("img").evaluate_all("(xs)=>xs.filter(i=>i.complete&&i.naturalWidth===0).map(i=>i.currentSrc||i.src)")
            assert not broken_images, f"Broken images on {route}: {broken_images[:10]}"
            layout={}
            for width in [1440,1024,768,390,360]:
                page.set_viewport_size({"width":width,"height":900})
                page.wait_for_timeout(75)
                dims=page.evaluate("()=>({width:document.documentElement.clientWidth,scrollWidth:document.documentElement.scrollWidth})")
                layout[str(width)]=dims
                assert dims["scrollWidth"]<=dims["width"], f"Horizontal overflow on {route} at {width}px"
            page_reports[route]["broken_images"]=broken_images
            page_reports[route]["responsive"]=layout
            page.set_viewport_size({"width":1440,"height":960})

    # Verify internal same-domain links with retries for transient connection resets.
    for path in sorted(all_links):
        if path.startswith("/submit-application.php"):
            continue  # Never post a test lead.
        request_path=path.split("#",1)[0] or "/"
        if request_path in link_statuses:
            continue
        last_error=None
        status=None
        for attempt in range(1,5):
            try:
                result=context.request.get(SITE+request_path,timeout=30000)
                status=result.status
                if status < 500:
                    break
                last_error=f"HTTP {status}"
            except Exception as exc:
                last_error=type(exc).__name__+": "+str(exc).splitlines()[0]
            retry_log.append({"path":request_path,"attempt":attempt,"error":last_error})
            time.sleep(0.35*attempt)
        if status is None or status>=500:
            # Final browser navigation fallback; do not infer availability from a failed request context.
            try:
                nav=page.goto(SITE+request_path,wait_until="domcontentloaded",timeout=60000)
                status=nav.status if nav else None
            except Exception as exc:
                last_error=type(exc).__name__+": "+str(exc).splitlines()[0]
        link_statuses[request_path]=status
        assert status is not None and status<400, f"Broken internal link {request_path}: HTTP {status}, {last_error}"

    # Confirm global fragment links point to sections present on the homepage.
    page.goto(SITE+"/",wait_until="domcontentloaded",timeout=60000)
    ids=set(page.locator("[id]").evaluate_all("(xs)=>xs.map(el=>el.id)"))
    assert {"top","advantages","process","contacts"}.issubset(ids)
    for shared_file in ["includes/header.php","includes/footer.php"]:
        text=api.read_bytes(shared_file).decode("utf-8-sig",errors="replace")
        for broken in ['href="#advantages"','href="#process"','href="#contacts"']:
            assert broken not in text, f"Broken hash navigation in {shared_file}: {broken}"
        assert 'href="/kontakty/"' in text
        assert 'href="/#advantages"' in text and 'href="/#process"' in text

    browser.close()

assert not page_errors, f"Browser page errors: {page_errors[:10]}"
assert not failed_requests, f"Failed network requests: {failed_requests[:10]}"
assert not same_site_http_errors, f"Same-site HTTP errors: {same_site_http_errors[:10]}"

# Sitemap and robots presence are recorded but are not used to invent links.
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome,args=["--no-sandbox","--disable-dev-shm-usage"])
    req=browser.new_page()
    sitemap_status={}
    for path in ["/sitemap.xml","/sitemap_index.xml","/robots.txt"]:
        try:
            r=req.goto(SITE+path,wait_until="domcontentloaded",timeout=30000)
            sitemap_status[path]=r.status if r else None
        except Exception as exc:
            sitemap_status[path]=type(exc).__name__
    browser.close()

report["pages"]=page_reports
report["internal_links_checked"]=len(link_statuses)
report["internal_link_statuses"]=link_statuses
report["retry_log"]=retry_log
report["page_errors"]=page_errors
report["failed_requests"]=failed_requests
report["same_site_http_errors"]=same_site_http_errors
report["sitemap_and_robots_status"]=sitemap_status
report["status"]="success"
(art/"contacts-reviews-final-link-qa.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("CONTACTS_REVIEWS_FINAL_QA=SUCCESS")
print(json.dumps({
    "status":report["status"],
    "pages":page_reports,
    "internal_links_checked":len(link_statuses),
    "broken_internal_links":[],
    "retry_count":len(retry_log),
    "same_site_http_errors":[],
    "page_errors":[],
    "failed_requests":[],
    "sitemap_and_robots_status":sitemap_status
},ensure_ascii=False,indent=2))
