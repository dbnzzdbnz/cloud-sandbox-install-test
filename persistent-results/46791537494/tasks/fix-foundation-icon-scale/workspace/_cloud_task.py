
from pathlib import Path
import os, sys, json, hashlib, traceback
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
from playwright.sync_api import sync_playwright

api = SiteFilesApiClient.from_environment()
out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)

css_path = "assets/css/service-zalivka-fundamentov.css"
new_css_path = "assets/css/service-foundation-pages-v2.css"
template_path = "uslugi/fundamentnye-raboty/foundation-service-template.php"
pilot_path = "pages/service-zalivka-fundamentov.php"
expected_css_sha = "dd4c085c0f1f3f1186e6052c7f8cd287a0a2355e9fe7e26cf84c67cdc02ed018"
overrides = "\n\n/* Compact, consistent icon scale for foundation service pages */\n.sf-page .page-hero-free-icon{width:38px;height:38px}\n.sf-page .page-hero-free-icon svg{width:32px;height:32px}\n.sf-page .sf-phone-link>svg,\n.sf-page .sf-phone-link>span:first-child{width:36px;height:36px;padding:7px;border-radius:12px}\n.sf-page .sf-phone-link>span:first-child svg{width:22px;height:22px}\n.sf-page .sf-intro-mark{width:46px;height:46px;border-radius:14px}\n.sf-page .sf-intro-mark svg{width:24px;height:24px}\n.sf-page .sf-icon{width:42px;height:42px;border-radius:14px}\n.sf-page .sf-icon svg{width:22px;height:22px}\n.sf-page .sf-type-card .sf-icon{width:46px;height:46px}\n.sf-page .sf-stage-card .sf-icon{width:42px;height:42px}\n.sf-page .sf-note>svg{width:28px;height:28px}\n.sf-page .sf-process-foot-icon{width:42px;height:42px;border-radius:13px}\n.sf-page .sf-process-foot-icon svg{width:24px;height:24px}\n.sf-page .sf-quality-item>span{width:40px;height:40px;border-radius:12px}\n.sf-page .sf-quality-item svg{width:21px;height:21px}\n.sf-page .sf-estimate-list>div>svg{width:31px;height:31px;padding:6px;border-radius:10px}\n.sf-page .sf-estimate-card-icon{width:46px;height:46px;border-radius:14px}\n.sf-page .sf-estimate-card-icon svg{width:24px;height:24px}\n.sf-page .sf-estimate-free>svg{width:30px;height:30px;padding:5px;border-radius:10px}\n.sf-page .sf-faq-contact>svg{width:34px;height:34px;padding:6px;border-radius:11px}\n.sf-page .sf-order-phone>svg{width:34px;height:34px;padding:6px;border-radius:11px}\n.sf-page .sf-order-side-icon{width:44px;height:44px;border-radius:14px}\n.sf-page .sf-order-side-icon svg{width:24px;height:24px}\n.sf-page .sf-order-benefit-icon{width:40px;height:40px;border-radius:13px}\n.sf-page .sf-order-benefit-icon svg{width:21px;height:21px}\n.sf-page .sf-order-direct-icon{width:36px;height:36px;border-radius:12px}\n.sf-page .sf-order-direct-icon svg{width:21px;height:21px}\n.sf-page .sf-order-form-badge svg{width:14px;height:14px}\n.sf-page .sf-quick-nav svg{width:16px;height:16px}\n.sf-page .sf-inline-arrow-icon{width:16px;height:16px}\n"

# Strict preflight: refuse unexpected edits or collisions.
css_original = api.read_bytes(css_path)
css_hash = hashlib.sha256(css_original).hexdigest()
if css_hash != expected_css_sha:
    raise RuntimeError("Shared foundation stylesheet changed since diagnostic; refusing to overwrite.")
if api.exists(new_css_path):
    raise RuntimeError("New versioned stylesheet already exists; refusing to overwrite.")
template_original = api.read_bytes(template_path)
pilot_original = api.read_bytes(pilot_path)
template_text = template_original.decode("utf-8-sig")
pilot_text = pilot_original.decode("utf-8-sig")
old_assignment = "$pageStylesheet = '/assets/css/service-zalivka-fundamentov.css';"
new_assignment = "$pageStylesheet = '/assets/css/service-foundation-pages-v2.css';"
if template_text.count(old_assignment) != 1:
    raise RuntimeError("Expected stylesheet reference not found exactly once in the shared foundation template.")
if pilot_text.count(old_assignment) != 1:
    raise RuntimeError("Expected stylesheet reference not found exactly once in the original foundation page.")
for name, data in [
    ("pre-change-service-foundation.css", css_original),
    ("pre-change-foundation-service-template.php", template_original),
    ("pre-change-service-zalivka-fundamentov.php", pilot_original)
]:
    (out / name).write_bytes(data)

updated_template = template_text.replace(old_assignment, new_assignment)
updated_pilot = pilot_text.replace(old_assignment, new_assignment)
new_css = css_original.decode("utf-8-sig") + overrides
written = []
try:
    api.write_bytes(new_css_path, new_css.encode("utf-8"), create_parents=False)
    written.append(new_css_path)
    if api.read_bytes(new_css_path) != new_css.encode("utf-8"):
        raise RuntimeError("New CSS file failed read-back verification.")

    api.write_bytes(template_path, updated_template.encode("utf-8"), create_parents=False)
    written.append(template_path)
    if api.read_bytes(template_path) != updated_template.encode("utf-8"):
        raise RuntimeError("Shared template failed read-back verification.")

    api.write_bytes(pilot_path, updated_pilot.encode("utf-8"), create_parents=False)
    written.append(pilot_path)
    if api.read_bytes(pilot_path) != updated_pilot.encode("utf-8"):
        raise RuntimeError("Original foundation page failed read-back verification.")

    slugs = [
        "zalivka-fundamentov",
        "lentochnye-fundamenty",
        "monolitnye-osnovaniya",
        "remont-staryh-fundamentov",
        "usilenie-i-ukreplenie",
        "gidroizolyatsiya-fundamenta",
        "uteplenie-tsokolya",
        "otmostka-vokrug-doma"
    ]
    report = []
    screenshots = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        try:
            for width, height, label in [(1440, 1000, "desktop"), (768, 1024, "tablet"), (390, 844, "mobile")]:
                context = browser.new_context(viewport={"width": width, "height": height})
                for slug in slugs:
                    page = context.new_page()
                    page_errors = []
                    css_responses = []
                    page.on("pageerror", lambda exc, arr=page_errors: arr.append(str(exc)))
                    page.on("response", lambda response, arr=css_responses: arr.append({"url": response.url, "status": response.status}) if "service-foundation-pages-v2.css" in response.url else None)
                    url = "https://servis-remstroi.ru/uslugi/fundamentnye-raboty/" + slug + "/"
                    response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
                    page.wait_for_selector("main.sf-page", timeout=20000)
                    page.wait_for_function("""() => {
                      const link = Array.from(document.querySelectorAll('link[rel=stylesheet]')).find(x => x.href.includes('service-foundation-pages-v2.css'));
                      return !!(link && link.sheet && getComputedStyle(document.querySelector('.sf-icon')).width === '42px');
                    }""", timeout=20000)
                    metrics = page.evaluate("""() => {
                      const first = s => document.querySelector(s);
                      const rect = s => { const e=first(s); if(!e) return null; const r=e.getBoundingClientRect(); return {width:+r.width.toFixed(2),height:+r.height.toFixed(2)}; };
                      const icon=first('.sf-icon'), iconSvg=icon&&icon.querySelector('svg');
                      return {
                        title:document.title,
                        h1:Array.from(document.querySelectorAll('h1')).map(e=>e.innerText.trim()),
                        stylesheet:Array.from(document.querySelectorAll('link[rel=stylesheet]')).find(x=>x.href.includes('service-foundation-pages-v2.css'))?.getAttribute('href')||null,
                        introMark:rect('.sf-intro-mark'),
                        introMarkSvg:rect('.sf-intro-mark svg'),
                        icon:rect('.sf-icon'),
                        iconSvg:iconSvg?{width:+iconSvg.getBoundingClientRect().width.toFixed(2),height:+iconSvg.getBoundingClientRect().height.toFixed(2)}:null,
                        typeIcon:rect('.sf-type-card .sf-icon'),
                        typeIconSvg:rect('.sf-type-card .sf-icon svg'),
                        noteIcon:rect('.sf-note>svg'),
                        qualityIcon:rect('.sf-quality-item>span'),
                        qualityIconSvg:rect('.sf-quality-item svg'),
                        faqIcon:rect('.sf-faq-contact>svg'),
                        benefitIcon:rect('.sf-order-benefit-icon'),
                        benefitIconSvg:rect('.sf-order-benefit-icon svg'),
                        h2Count:document.querySelectorAll('main h2').length,
                        faqCount:document.querySelectorAll('.sf-faq-item').length,
                        viewport:innerWidth,
                        scrollWidth:document.documentElement.scrollWidth
                      };
                    }""")
                    if response is None or response.status != 200:
                        raise RuntimeError(f"{slug}/{label}: HTTP {getattr(response,'status',None)}")
                    if len(metrics["h1"]) != 1 or not metrics["h1"][0]:
                        raise RuntimeError(f"{slug}/{label}: H1 hierarchy invalid: {metrics['h1']}")
                    if not metrics["stylesheet"] or "service-foundation-pages-v2.css" not in metrics["stylesheet"]:
                        raise RuntimeError(f"{slug}/{label}: versioned stylesheet not used.")
                    if metrics["icon"] != {"width":42,"height":42} or metrics["iconSvg"] != {"width":22,"height":22}:
                        raise RuntimeError(f"{slug}/{label}: primary icon size mismatch: {metrics['icon']} / {metrics['iconSvg']}")
                    if metrics["introMark"] != {"width":46,"height":46} or metrics["introMarkSvg"] != {"width":24,"height":24}:
                        raise RuntimeError(f"{slug}/{label}: intro badge icon size mismatch.")
                    if metrics["typeIcon"] != {"width":46,"height":46} or metrics["typeIconSvg"] != {"width":22,"height":22}:
                        raise RuntimeError(f"{slug}/{label}: service card icon size mismatch.")
                    if metrics["noteIcon"] != {"width":28,"height":28}:
                        raise RuntimeError(f"{slug}/{label}: note icon size mismatch.")
                    if metrics["qualityIcon"] != {"width":40,"height":40} or metrics["qualityIconSvg"] != {"width":21,"height":21}:
                        raise RuntimeError(f"{slug}/{label}: quality icon size mismatch.")
                    if metrics["faqIcon"] != {"width":34,"height":34}:
                        raise RuntimeError(f"{slug}/{label}: FAQ icon size mismatch.")
                    if metrics["scrollWidth"] > metrics["viewport"] + 2:
                        raise RuntimeError(f"{slug}/{label}: horizontal overflow {metrics['scrollWidth']} > {metrics['viewport']}")
                    if page_errors:
                        raise RuntimeError(f"{slug}/{label}: JavaScript errors: {page_errors}")
                    if not css_responses or css_responses[-1]["status"] != 200:
                        raise RuntimeError(f"{slug}/{label}: versioned CSS response not confirmed: {css_responses}")
                    if slug in ("zalivka-fundamentov", "lentochnye-fundamenty") and label in ("desktop","mobile"):
                        image_path = out / f"after-{slug}-{label}.png"
                        page.screenshot(path=str(image_path), full_page=False)
                        screenshots.append(str(image_path.name))
                    report.append({
                        "slug":slug,"viewport":label,"http":response.status,
                        "stylesheet":metrics["stylesheet"],"icon":metrics["icon"],"iconSvg":metrics["iconSvg"],
                        "introMark":metrics["introMark"],"introMarkSvg":metrics["introMarkSvg"],
                        "typeIcon":metrics["typeIcon"],"typeIconSvg":metrics["typeIconSvg"],
                        "noteIcon":metrics["noteIcon"],"qualityIcon":metrics["qualityIcon"],
                        "qualityIconSvg":metrics["qualityIconSvg"],"faqIcon":metrics["faqIcon"],
                        "h1":metrics["h1"],"h2_count":metrics["h2Count"],"faq_count":metrics["faqCount"],
                        "mobile_width":metrics["viewport"],"scroll_width":metrics["scrollWidth"],
                        "css_response":css_responses[-1],"js_errors":page_errors
                    })
                    page.close()
                context.close()
            # Ensure unrelated roof page continues to work and does not receive foundation CSS.
            page = browser.new_page(viewport={"width":390,"height":844})
            response = page.goto("https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/",wait_until="domcontentloaded",timeout=60000)
            roof = page.evaluate("""() => ({h1:document.querySelector('h1')?.innerText||'',width:innerWidth,scrollWidth:document.documentElement.scrollWidth,foundationCss:Array.from(document.styleSheets).some(x=>x.href && x.href.includes('service-foundation-pages-v2.css'))})""")
            if response is None or response.status != 200 or roof["foundationCss"] or roof["scrollWidth"] > roof["width"] + 2:
                raise RuntimeError("Unrelated roof page regressed: " + json.dumps(roof,ensure_ascii=False))
            page.close()
            browser.close()
        finally:
            pass

    final_report = {
        "status":"success",
        "foundation_pages_checked":8,
        "viewports_checked":3,
        "page_viewport_checks":len(report),
        "pages":report,
        "unrelated_roof_page":{"http":response.status,"h1":roof["h1"],"mobile_width":roof["width"],"scroll_width":roof["scrollWidth"],"foundation_css_loaded":roof["foundationCss"]},
        "old_css_sha256":css_hash,
        "new_css_sha256":hashlib.sha256(new_css.encode("utf-8")).hexdigest(),
        "new_css_bytes":len(new_css.encode("utf-8")),
        "modified_paths":written,
        "original_backups":3,
        "screenshots":screenshots,
        "database_modified":False
    }
    (out/"foundation-icon-fix-report.json").write_text(json.dumps(final_report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("FOUNDATION_ICON_FIX=SUCCESS")
    print(json.dumps(final_report,ensure_ascii=False,indent=2))
except Exception:
    rollback_errors=[]
    for path in reversed(written):
        try:
            if path == new_css_path:
                api.delete(path)
            elif path == template_path:
                api.write_bytes(path,template_original,create_parents=False)
            elif path == pilot_path:
                api.write_bytes(path,pilot_original,create_parents=False)
        except Exception as exc:
            rollback_errors.append(path + ": " + type(exc).__name__ + ": " + str(exc))
    (out/"foundation-icon-fix-rollback.json").write_text(json.dumps({"modified_paths":written,"rollback_errors":rollback_errors},ensure_ascii=False,indent=2),encoding="utf-8")
    raise
