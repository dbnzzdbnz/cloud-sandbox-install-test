from __future__ import annotations
import os, sys, json, re
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

SITE = "https://servis-remstroi.ru"
EXPECTED = "+7 (999) 123-45-67"
PHONE_SELECTOR = 'input[type="tel"],input[name*="phone" i],input[name*="tel" i],input[id*="phone" i],input[id*="tel" i],input[autocomplete="tel"]'
TARGET_SELECTORS = [
    ".sdr-services", ".sdr-faq", ".sdi-how",
    ".sf-intro", ".sf-quick-nav-wrap", ".sf-advantages", ".sf-types",
    ".sf-process", ".sf-quality", ".sf-gallery-section", ".sf-estimate",
    ".sf-faq-section", ".sf-order-section", ".sf-editorial",
    ".sf-editorial-reverse", ".sf-order-section-v2",
    ".sr-intro", ".sr-quick-nav-wrap", ".sr-scope", ".sr-process",
    ".sr-quality", ".sr-estimate", ".sr-faq-section",
    ".ss-intro", ".ss-quick-nav-wrap", ".ss-options", ".ss-details",
    ".ss-process", ".ss-price"
]
SERVICE_CLASSES = {"sdr", "sdi", "sf-page", "sr-page", "ss-page"}

api = SiteFilesApiClient.from_environment()
art = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
art.mkdir(parents=True, exist_ok=True)

root = ET.fromstring(api.read_bytes("sitemap.xml"))
routes = sorted({
    (urlparse(el.text.strip()).path or "/")
    for el in root.iter()
    if el.tag.endswith("loc") and el.text
    and urlparse(el.text.strip()).netloc.lower() in {"servis-remstroi.ru", "www.servis-remstroi.ru"}
})
if len(routes) < 50:
    raise RuntimeError(f"Sitemap unexpectedly contains only {len(routes)} same-site routes.")

report = {
    "status": "started",
    "routes_expected": len(routes),
    "desktop": {"pages_checked": 0, "http_errors": [], "background_mismatches": [], "service_pages_checked": 0},
    "mobile": {"pages_checked": 0, "http_errors": [], "background_mismatches": [], "service_pages_checked": 0},
    "phone_mask": {
        "visible_fields_tested": 0,
        "visible_field_failures": [],
        "callback_forms_tested": 0,
        "callback_form_failures": [],
        "expected_format": EXPECTED,
        "forms_submitted": 0
    },
    "database_accessed": False,
    "database_modified": False,
    "credentials_emitted": False,
    "site_files_modified": False
}

def inspect_background(page):
    return page.evaluate("""(selectors) => {
      const main = document.querySelector('main');
      if (!main) return {hasMain:false, servicePage:false, root:null, sections:[]};
      const rootStyle = getComputedStyle(main);
      const classes = new Set(main.classList);
      const servicePage = ['sdr','sdi','sf-page','sr-page','ss-page'].some(c => classes.has(c));
      const sections = [];
      for (const selector of selectors) {
        const nodes = [...main.querySelectorAll(selector)];
        for (const el of nodes) {
          const s = getComputedStyle(el);
          sections.push({
            selector,
            backgroundColor:s.backgroundColor,
            backgroundImage:s.backgroundImage
          });
        }
      }
      return {
        hasMain:true,
        servicePage,
        root:{
          className:String(main.className || ''),
          backgroundColor:rootStyle.backgroundColor,
          backgroundImage:rootStyle.backgroundImage
        },
        sections
      };
    }""", TARGET_SELECTORS)

def validate_background(route, result, viewport_name):
    if not result.get("servicePage"):
        return
    report[viewport_name]["service_pages_checked"] += 1
    root = result.get("root") or {}
    bad = []
    if root.get("backgroundColor") != "rgb(255, 249, 232)" or root.get("backgroundImage") != "none":
        bad.append({"selector":"main", **root})
    for section in result.get("sections", []):
        if section.get("backgroundColor") != "rgb(255, 249, 232)" or section.get("backgroundImage") != "none":
            bad.append(section)
    if bad:
        report[viewport_name]["background_mismatches"].append({"route":route,"mismatches":bad})

def test_visible_phone_fields(page, route, viewport_name):
    fields = page.locator(PHONE_SELECTOR)
    count = fields.count()
    for i in range(count):
        field = fields.nth(i)
        try:
            if not field.is_visible() or not field.is_enabled():
                continue
            # The existing shared callback field is tested separately after opening its modal.
            if field.get_attribute("data-phone-mask") is not None:
                continue
            original = field.input_value()
            field.fill("89991234567")
            actual = field.input_value()
            report["phone_mask"]["visible_fields_tested"] += 1
            if actual != EXPECTED:
                report["phone_mask"]["visible_field_failures"].append({
                    "route":route,"viewport":viewport_name,"field_index":i,
                    "actual":actual,"expected":EXPECTED
                })
            field.fill(original)
        except Exception as exc:
            report["phone_mask"]["visible_field_failures"].append({
                "route":route,"viewport":viewport_name,"field_index":i,
                "error_type":type(exc).__name__,"message":str(exc)[:250]
            })

def test_callback_mask(page, route):
    opener = page.locator("[data-open-callback]")
    visible = None
    for i in range(opener.count()):
        candidate = opener.nth(i)
        if candidate.is_visible():
            visible = candidate
            break
    if visible is None:
        report["phone_mask"]["callback_form_failures"].append({"route":route,"error":"No visible callback opener"})
        return
    try:
        visible.click(timeout=2500)
        modal = page.locator("#callback-modal")
        modal.wait_for(state="visible", timeout=3500)
        field = modal.locator('input[name="phone"][data-phone-mask]')
        field.fill("89991234567")
        actual = field.input_value()
        report["phone_mask"]["callback_forms_tested"] += 1
        if actual != EXPECTED:
            report["phone_mask"]["callback_form_failures"].append({
                "route":route,"actual":actual,"expected":EXPECTED
            })
        close = modal.locator("[data-close-callback]")
        if close.count() and close.first.is_visible():
            close.first.click(timeout=1500)
        else:
            page.keyboard.press("Escape")
    except Exception as exc:
        report["phone_mask"]["callback_form_failures"].append({
            "route":route,"error_type":type(exc).__name__,"message":str(exc)[:300]
        })

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox","--disable-dev-shm-usage"])

    # Desktop: every public URL, every visible service form, and the shared callback form.
    desktop = browser.new_context(viewport={"width":1365,"height":900}, is_mobile=False)
    for route in routes:
        page = desktop.new_page()
        try:
            response = page.goto(SITE+route, wait_until="domcontentloaded", timeout=30000)
            status = response.status if response else None
            if status != 200:
                report["desktop"]["http_errors"].append({"route":route,"status":status})
            else:
                bg = inspect_background(page)
                validate_background(route,bg,"desktop")
                test_visible_phone_fields(page,route,"desktop")
                test_callback_mask(page,route)
        except Exception as exc:
            report["desktop"]["http_errors"].append({
                "route":route,"error_type":type(exc).__name__,"message":str(exc)[:300]
            })
        report["desktop"]["pages_checked"] += 1
        page.close()
    desktop.close()

    # Mobile: run the same 60 routes at a phone-sized viewport and verify page/section paint.
    mobile = browser.new_context(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True)
    for route in routes:
        page = mobile.new_page()
        try:
            response = page.goto(SITE+route, wait_until="domcontentloaded", timeout=30000)
            status = response.status if response else None
            if status != 200:
                report["mobile"]["http_errors"].append({"route":route,"status":status})
            else:
                bg = inspect_background(page)
                validate_background(route,bg,"mobile")
                # Re-test visible application phone inputs at mobile viewport as well.
                test_visible_phone_fields(page,route,"mobile")
        except Exception as exc:
            report["mobile"]["http_errors"].append({
                "route":route,"error_type":type(exc).__name__,"message":str(exc)[:300]
            })
        report["mobile"]["pages_checked"] += 1
        page.close()
    mobile.close()
    browser.close()

report["status"] = "success" if (
    not report["desktop"]["http_errors"]
    and not report["mobile"]["http_errors"]
    and not report["desktop"]["background_mismatches"]
    and not report["mobile"]["background_mismatches"]
    and not report["phone_mask"]["visible_field_failures"]
    and not report["phone_mask"]["callback_form_failures"]
    and report["desktop"]["pages_checked"] == len(routes)
    and report["mobile"]["pages_checked"] == len(routes)
    and report["phone_mask"]["visible_fields_tested"] > 0
    and report["phone_mask"]["callback_forms_tested"] > 0
) else "partial"

(art/"site-phone-mask-background-regression.json").write_text(
    json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8"
)
print("SITE_PHONE_MASK_BACKGROUND_REGRESSION="+report["status"].upper())
print(json.dumps(report,ensure_ascii=False,indent=2))
