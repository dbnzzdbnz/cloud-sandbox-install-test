import os,sys,json,re,urllib.request,urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
source=api.read_bytes("submit-application.php").decode("utf-8-sig")
assert "'-fadmin@servis-remstroi.ru'" in source
assert "'alex_stroy2015@mail.ru, 5954399@mail.ru'" in source
assert "From: Servis-Remstroi <admin@servis-remstroi.ru>" in source

# Enumerate all current public routes and confirm which ones render a working POST form.
with urllib.request.urlopen(urllib.request.Request("https://servis-remstroi.ru/sitemap.xml",headers={"User-Agent":"Mozilla/5.0"}),timeout=30) as resp:
    sitemap=resp.read(5*1024*1024).decode("utf-8","replace")
urls=sorted(set(re.findall(r"<loc>\s*(https?://[^<]+)\s*</loc>",sitemap,re.I)))
route_checks=[]
form_instances=[]
browser_errors=[]
from pathlib import Path
chrome_path=os.path.join(os.environ.get("ProgramFiles",r"C:\\Program Files"),"Google","Chrome","Application","chrome.exe")
if not os.path.isfile(chrome_path):
    raise RuntimeError("Chrome executable missing on the Windows runner.")
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome_path)
    for url in urls:
        page=browser.new_page(viewport={"width":1280,"height":850})
        errors=[]
        page.on("pageerror",lambda exc: errors.append(str(exc)[:300]))
        item={"url":url}
        try:
            response=page.goto(url,wait_until="domcontentloaded",timeout=25000)
            forms=page.evaluate("""() => Array.from(document.forms).map(f => {
              const action = new URL(f.getAttribute('action') || location.href, location.href);
              return {
                action: action.pathname,
                method: (f.method || 'get').toLowerCase(),
                id: f.id || '',
                formType: f.querySelector('[name="form_type"]')?.value || '',
                hasName: !!f.querySelector('[name="name"]'),
                hasPhone: !!f.querySelector('[name="phone"]'),
                hasAgreement: !!f.querySelector('[name="agreement"]'),
                hasHoneypot: !!f.querySelector('[name="website"]'),
                hasServiceCategory: !!f.querySelector('[name="service_category"]'),
                hasServiceSlug: !!f.querySelector('[name="service_slug"]'),
                hasFoundation: !!f.querySelector('[name="foundation"]')
              };
            })""")
            endpoint_forms=[f for f in forms if f["action"]=="/submit-application.php"]
            item.update({
              "http_status":response.status if response else None,
              "endpoint_form_count":len(endpoint_forms),
              "form_types":sorted(set(f["formType"] for f in endpoint_forms)),
              "forms":endpoint_forms,
              "page_errors":errors,
              "ok":bool(response and response.status==200) and all(f["method"]=="post" and f["formType"] in ("callback","foundation","service") and f["hasName"] and f["hasPhone"] and f["hasAgreement"] and f["hasHoneypot"] for f in endpoint_forms)
            })
            if endpoint_forms:
                form_instances.append({"url":url,"forms":endpoint_forms})
            if errors:
                browser_errors.extend({"url":url,"error":e} for e in errors)
        except Exception as exc:
            item.update({"ok":False,"error":type(exc).__name__+": "+str(exc)})
        route_checks.append(item)
        page.close()

    # Real end-to-end submissions for the three handler variants.
    # Each uses a fresh browser context/session to avoid the 20-second per-session throttle.
    submissions=[
      {
        "kind":"callback",
        "url":"https://servis-remstroi.ru/",
        "form":"#callback-form",
        "open_modal":True,
        "fields":{"name":"ТЕСТ: обратный звонок — не заявка","phone":"+79001112231"},
        "expected_type":"callback"
      },
      {
        "kind":"foundation",
        "url":"https://servis-remstroi.ru/uslugi/fundamentnye-raboty/zalivka-fundamentov/",
        "form":"#sf-order-form-v2",
        "open_modal":False,
        "fields":{"name":"ТЕСТ: форма фундамента — не заявка","phone":"+79001112232","details":"Автоматическая проверка формы 02.12.2026. Не является заявкой."},
        "expected_type":"foundation"
      },
      {
        "kind":"service-roof",
        "url":"https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/",
        "form":"#sr-order-form",
        "open_modal":False,
        "fields":{"name":"ТЕСТ: форма кровли — не заявка","phone":"+79001112233","details":"Автоматическая проверка формы 02.12.2026. Не является заявкой."},
        "expected_type":"service"
      },
      {
        "kind":"service-siding",
        "url":"https://servis-remstroi.ru/uslugi/naruzhnaya-otdelka/obshivka-saydingom/",
        "form":"#ss-order-form",
        "open_modal":False,
        "fields":{"name":"ТЕСТ: форма фасада — не заявка","phone":"+79001112234","details":"Автоматическая проверка формы 02.12.2026. Не является заявкой."},
        "expected_type":"service"
      }
    ]
    submissions_report=[]
    for spec in submissions:
        page=browser.new_page(viewport={"width":1280,"height":900})
        item={"kind":spec["kind"],"url":spec["url"]}
        try:
            response=page.goto(spec["url"],wait_until="domcontentloaded",timeout=30000)
            if spec["open_modal"]:
                page.locator("[data-open-callback]").first.click()
                page.locator("#callback-modal").wait_for(state="visible",timeout=8000)
            form=page.locator(spec["form"])
            form.wait_for(state="attached",timeout=8000)
            form_type=form.locator('[name="form_type"]').input_value()
            item["form_type"]=form_type
            for name,value in spec["fields"].items():
                form.locator(f'[name="{name}"]').fill(value)
            if form.locator('[name="agreement"]').count():
                form.locator('[name="agreement"]').check(force=True)
            # Check the browser-side validity and ensure the honeypot remains empty.
            item["browser_validity"]=form.evaluate("(el)=>el.checkValidity()")
            item["honeypot_empty"]=(form.locator('[name="website"]').input_value()=="")
            if form_type!=spec["expected_type"] or not item["browser_validity"] or not item["honeypot_empty"]:
                raise RuntimeError("Form type, native validation, or honeypot check failed.")
            with page.expect_navigation(wait_until="domcontentloaded",timeout=30000) as nav:
                form.locator('button[type="submit"]').click()
            final_response=nav.value
            item["final_url"]=page.url
            item["final_http_status"]=final_response.status if final_response else None
            item["server_accepted"]=(urllib.parse.urlparse(page.url).path=="/spasibo/" and (final_response is None or final_response.status==200))
            item["result_excerpt"]=page.locator("body").inner_text()[:500] if not item["server_accepted"] else "Страница подтверждения /spasibo/"
            item["ok"]=item["server_accepted"]
        except Exception as exc:
            item.update({"ok":False,"error":type(exc).__name__+": "+str(exc)[:500]})
            try:
                item["final_url"]=page.url
                item["body_excerpt"]=page.locator("body").inner_text()[:500]
            except Exception:
                pass
        submissions_report.append(item)
        page.close()
    browser.close()

# Save full details in an artifact. This script sends four explicitly marked test requests
# to the user's two designated mailboxes, one for each distinct form variant/route.
report={
 "status":"success" if all(x.get("ok") for x in route_checks) and len(submissions_report)==4 and all(x.get("ok") for x in submissions_report) else "verification_incomplete",
 "sitemap_routes":len(urls),
 "routes_http_passed":sum(x.get("http_status")==200 for x in route_checks),
 "routes_with_application_forms":len(form_instances),
 "form_instances":form_instances,
 "route_failures":[x for x in route_checks if not x.get("ok")],
 "browser_errors":browser_errors[:100],
 "end_to_end_test_submissions":submissions_report,
 "test_messages_sent_to":["alex_stroy2015@mail.ru","5954399@mail.ru"],
 "test_submissions_are_marked_in_name":True,
 "sender":"admin@servis-remstroi.ru",
 "database_accessed":False,
 "database_modified":False
}
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
(out/"all_forms_email_test_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
if report["status"]!="success":
    raise RuntimeError("Some page/form checks failed; inspect all_forms_email_test_report.json.")
