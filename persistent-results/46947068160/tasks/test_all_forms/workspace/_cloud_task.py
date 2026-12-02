import os,sys,json,re,urllib.request,urllib.parse
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
source=api.read_bytes("submit-application.php").decode("utf-8-sig")
assert "From: Servis-Remstroi <admin@servis-remstroi.ru>" in source
assert "'-fadmin@servis-remstroi.ru'" in source
assert "'alex_stroy2015@mail.ru, 5954399@mail.ru'" in source

with urllib.request.urlopen(urllib.request.Request("https://servis-remstroi.ru/sitemap.xml",headers={"User-Agent":"Mozilla/5.0"}),timeout=30) as resp:
    sitemap=resp.read(5*1024*1024).decode("utf-8","replace")
urls=sorted(set(re.findall(r"<loc>\\s*(https?://[^<]+)\\s*</loc>",sitemap,re.I)))
route_checks=[]
form_instances=[]
form_type_counts={}
for url in urls:
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"})
    item={"url":url}
    try:
        with urllib.request.urlopen(req,timeout=15) as response:
            html=response.read(5*1024*1024).decode("utf-8","replace")
        forms=[]
        for m in re.finditer(r"<form\\b[^>]*>.*?</form>",html,re.I|re.S):
            form=m.group(0)
            action_m=re.search(r"""action\\s*=\\s*["']([^"']*)["']""",form,re.I)
            method_m=re.search(r"""method\\s*=\\s*["']([^"']*)["']""",form,re.I)
            action=urllib.parse.urlparse(urllib.parse.urljoin(url,action_m.group(1) if action_m else url)).path
            if action!="/submit-application.php":
                continue
            type_m=re.search(r"""name\\s*=\\s*["']form_type["'][^>]*value\\s*=\\s*["']([^"']+)""",form,re.I)
            if not type_m:
                type_m=re.search(r"""name\\s*=\\s*["']form_type["']\\s+value\\s*=\\s*["']([^"']+)""",form,re.I)
            ftype=type_m.group(1) if type_m else ""
            names=set(re.findall(r"""name\\s*=\\s*["']([^"']+)""",form,re.I))
            forms.append({"method":(method_m.group(1).lower() if method_m else "get"),"type":ftype,
              "has_name":"name" in names,"has_phone":"phone" in names,"has_agreement":"agreement" in names,
              "has_honeypot":"website" in names,"has_foundation":"foundation" in names,
              "has_service_category":"service_category" in names,"has_service_slug":"service_slug" in names})
        good=True
        for f in forms:
            good=good and f["method"]=="post" and f["type"] in ("callback","foundation","service") and f["has_name"] and f["has_phone"] and f["has_agreement"] and f["has_honeypot"]
            form_type_counts[f["type"]]=form_type_counts.get(f["type"],0)+1
        item.update({"http_status":200,"application_form_count":len(forms),"forms":forms,"ok":good})
        if forms:
            form_instances.append({"url":url,"forms":forms})
    except Exception as exc:
        item.update({"ok":False,"error":type(exc).__name__+": "+str(exc)[:300]})
    route_checks.append(item)

chrome_path=os.path.join(os.environ.get("ProgramFiles",r"C:\\Program Files"),"Google","Chrome","Application","chrome.exe")
if not os.path.isfile(chrome_path):
    raise RuntimeError("Chrome executable missing: "+chrome_path)

test_specs=[
 {"kind":"callback","url":"https://servis-remstroi.ru/","type":"callback","fields":{"name":"ТЕСТ: обратный звонок (не заявка)","phone":"+79001112231","service":"Техническая проверка отправки"}},
 {"kind":"foundation","url":"https://servis-remstroi.ru/uslugi/fundamentnye-raboty/zalivka-fundamentov/","type":"foundation","fields":{"name":"ТЕСТ: фундамент (не заявка)","phone":"+79001112232","details":"Автоматическая проверка формы. Не является заказом."}},
 {"kind":"service-roof","url":"https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/","type":"service","fields":{"name":"ТЕСТ: кровля (не заявка)","phone":"+79001112233","details":"Автоматическая проверка формы. Не является заказом."}},
 {"kind":"service-siding","url":"https://servis-remstroi.ru/uslugi/naruzhnaya-otделка/obshivka-sayдингом/","type":"service","fields":{"name":"ТЕСТ: фасад (не заявка)","phone":"+79001112234","details":"Автоматическая проверка формы. Не является заказом."}}
]
# Use exact known ASCII URL slugs where needed, correcting any non-ASCII transcription.
test_specs[3]["url"]="https://servis-remstroi.ru/uslugi/naruzhnaya-otdelka/obshivka-saydingom/"

submissions=[]
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome_path)
    for spec in test_specs:
        context=browser.new_context(viewport={"width":1280,"height":900})
        page=context.new_page()
        item={"kind":spec["kind"],"url":spec["url"]}
        try:
            response=page.goto(spec["url"],wait_until="domcontentloaded",timeout=30000)
            if response is None or response.status!=200:
                raise RuntimeError("Page did not return HTTP 200.")
            if spec["type"]=="callback":
                trigger=page.locator("[data-open-callback]")
                if trigger.count():
                    trigger.first.click()
                    page.wait_for_timeout(250)
            selected=page.evaluate("""(expectedType) => {
              const forms = Array.from(document.forms);
              const form = forms.find(f => {
                const action = new URL(f.getAttribute('action') || location.href, location.href);
                const type = f.querySelector('[name="form_type"]');
                return action.pathname === '/submit-application.php' && type && type.value === expectedType;
              });
              if (!form) return null;
              form.dataset.mailTestTarget = 'true';
              const names = Array.from(form.querySelectorAll('[name]')).map(el=>el.name);
              return {id:form.id, method:form.method, names, type:form.querySelector('[name="form_type"]').value,
                action:new URL(form.action,location.href).pathname};
            }""",spec["type"])
            if not selected:
                raise RuntimeError("No matching live application form found for type "+spec["type"])
            item["form"]=selected
            form=page.locator('form[data-mail-test-target="true"]')
            for name,value in spec["fields"].items():
                if form.locator(f'[name="{name}"]').count():
                    form.locator(f'[name="{name}"]').first.fill(value)
            if form.locator('[name="agreement"]').count():
                form.locator('[name="agreement"]').first.check(force=True)
            item["browser_validity"]=form.evaluate("(el)=>el.checkValidity()")
            item["honeypot_empty"]=(form.locator('[name="website"]').count()==0 or form.locator('[name="website"]').first.input_value()=="")
            if not item["browser_validity"] or not item["honeypot_empty"]:
                raise RuntimeError("Browser validity or honeypot-empty check failed.")
            with page.expect_response(lambda r:r.request.method=="POST" and "/submit-application.php" in r.url,timeout=45000) as response_info:
                form.evaluate("(el)=>el.requestSubmit()")
            post_response=response_info.value
            item["handler_http_status"]=post_response.status
            try:
                page.wait_for_load_state("domcontentloaded",timeout=15000)
            except Exception:
                pass
            item["final_url"]=page.url
            item["accepted_by_handler"]=(post_response.status in (200,302,303) and urllib.parse.urlparse(page.url).path=="/spasibo/")
            item["response_excerpt"]=page.locator("body").inner_text()[:500]
            item["ok"]=item["accepted_by_handler"]
        except Exception as exc:
            item.update({"ok":False,"error":type(exc).__name__+": "+str(exc)[:400]})
            try:
                item["final_url"]=page.url
                item["response_excerpt"]=page.locator("body").inner_text()[:400]
            except Exception:
                pass
        submissions.append(item)
        context.close()
    browser.close()

report={
 "status":"success" if all(x.get("ok") for x in route_checks) and len(submissions)==4 and all(x.get("ok") for x in submissions) else "verification_incomplete",
 "sitemap_urls":len(urls),
 "routes_http_and_form_validated":sum(1 for x in route_checks if x.get("ok")),
 "route_failures":[x for x in route_checks if not x.get("ok")],
 "application_form_instances":len(form_instances),
 "form_type_counts":form_type_counts,
 "form_instances":form_instances,
 "end_to_end_test_submissions":submissions,
 "test_names_marked_as_tests":True,
 "mail_to":["alex_stroy2015@mail.ru","5954399@mail.ru"],
 "mail_from":"admin@servis-remstroi.ru",
 "mail_delivery_claim":"Each success means the site handler accepted the message via the hosting mail transport; mailbox arrival still requires recipient-side confirmation.",
 "database_accessed":False,
 "database_modified":False
}
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
(out/"all_forms_email_test_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
if report["status"]!="success":
    raise RuntimeError("One or more form or email tests failed; see report artifact.")
