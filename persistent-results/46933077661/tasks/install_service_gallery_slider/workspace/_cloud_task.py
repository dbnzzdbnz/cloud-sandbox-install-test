import os, sys, re, json, hashlib, urllib.request, urllib.parse
from pathlib import Path
from html.parser import HTMLParser
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

api = SiteFilesApiClient.from_environment()
home_path = "pages/home.php"
footer_path = "includes/footer.php"
module_path = "includes/service-gallery-slider.php"
head_path = "includes/head.php"
after_path = "includes/after-footer.php"

home = api.read_bytes(home_path).decode("utf-8-sig")
footer_before = api.read_bytes(footer_path)
head = api.read_bytes(head_path).decode("utf-8-sig")
after = api.read_bytes(after_path).decode("utf-8-sig")
if api.exists(module_path):
    raise RuntimeError("The service gallery module already exists; refusing to overwrite it.")

def balanced_section(source, start):
    tokens = re.compile(r"<section\\b[^>]*>|</section>", re.I)
    depth = 0
    for m in tokens.finditer(source, start):
        if m.group(0).lower().startswith("<section"):
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return source[start:m.end()]
    raise RuntimeError("Could not extract the complete homepage works gallery section.")

def balanced_div(source, start):
    tokens = re.compile(r"<div\\b[^>]*>|</div>", re.I)
    depth = 0
    for m in tokens.finditer(source, start):
        if m.group(0).lower().startswith("<div"):
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return source[start:m.end()]
    raise RuntimeError("Could not extract the complete gallery modal.")

section_start = home.find('<section class="works-gallery-section')
if section_start < 0:
    raise RuntimeError("Homepage slider markup was not found.")
section = balanced_section(home, section_start)
if section.count('data-works-card') != 20:
    raise RuntimeError(f"Expected 20 homepage gallery cards, found {section.count('data-works-card')}.")
all_modal_start = home.find('<div class="works-all-modal"', section_start)
lightbox_start = home.find('<div class="works-lightbox"', all_modal_start)
if all_modal_start < 0 or lightbox_start < 0:
    raise RuntimeError("Homepage gallery modal markup was not found.")
all_modal = balanced_div(home, all_modal_start)
lightbox = balanced_div(home, lightbox_start)

section = section.replace('id="works"', 'id="service-works"', 1)
section = section.replace(
    'aria-label="Фотогалерея направлений работ"',
    'aria-label="Слайдер примеров работ по направлениям"',
    1
)
section = section.replace(
    '<h2>Примеры работ по направлениям</h2>',
    '<h2 id="service-works-title">Примеры работ по направлениям</h2>',
    1
)
section = section.replace(
    'aria-label="20 фотографий по направлениям работ"',
    'aria-label="20 фотографий примеров строительных и ремонтных работ"',
    1
)
section = section.replace(
    '<section class="works-gallery-section wrap" id="service-works"',
    '<section class="works-gallery-section wrap" id="service-works" data-service-works-gallery',
    1
)
all_modal = all_modal.replace('aria-labelledby="works-all-title"', 'aria-labelledby="service-works-all-title"', 1)
all_modal = all_modal.replace('id="works-all-title"', 'id="service-works-all-title"', 1)
all_modal = all_modal.replace('<h2 id="service-works-all-title">Все работы</h2>', '<h2 id="service-works-all-title">Все примеры работ</h2>', 1)
all_modal = all_modal.replace(
    'Фотографии — примеры направлений работ, а не снимки объектов компании',
    'Фотографии показывают направления работ и не являются подтверждением конкретных объектов компании',
    1
)
lightbox = lightbox.replace('aria-label="Просмотр фотографии"', 'aria-label="Просмотр примера работы"', 1)

position_script = r"""
<script>
(function () {
  var gallery = document.querySelector('[data-service-works-gallery]');
  var main = document.querySelector('main');
  if (!gallery || !main || gallery.dataset.positioned === 'true') return;

  // Remove legacy static galleries; the shared homepage-style slider replaces them.
  Array.prototype.slice.call(main.querySelectorAll('section[class*="gallery-section"]')).forEach(function (item) {
    if (item !== gallery) item.remove();
  });

  // Count the hero as block 1; place the carousel after the third direct section,
  // making it the fourth content block on the service page.
  var contentBlocks = Array.prototype.filter.call(main.children, function (item) {
    if (item === gallery || item.tagName !== 'SECTION') return false;
    if (item.classList.contains('callback-dialog')) return false;
    if (/gallery/i.test(item.className || '')) return false;
    return true;
  });
  var anchor = contentBlocks[2] || contentBlocks[contentBlocks.length - 1] || null;
  if (anchor) anchor.insertAdjacentElement('afterend', gallery);
  else main.appendChild(gallery);

  gallery.dataset.positioned = 'true';
  document.body.classList.add('has-service-works-gallery');
})();
</script>
"""
module_text = (
    "<?php\n"
    "declare(strict_types=1);\n"
    "// Shared homepage-style works carousel used on every public /uslugi/ route.\n"
    "?>\n"
    + section + "\n"
    + all_modal + "\n"
    + lightbox + "\n"
    + position_script
)

footer_text = footer_before.decode("utf-8-sig")
marker = "<?php"
if not footer_text.startswith(marker):
    raise RuntimeError("Unexpected footer.php structure; expected an opening PHP block.")
if "service-gallery-slider.php" in footer_text:
    raise RuntimeError("The service gallery include is already present in footer.php.")
include_guard = """<?php
$footerRequestPath = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH);
if (is_string($footerRequestPath) && preg_match('~^/uslugi(?:/|$)~', $footerRequestPath)) {
    require APP_ROOT . '/includes/service-gallery-slider.php';
}
"""
footer_after = footer_text.replace("<?php", include_guard, 1)

# Preflight the existing global styles and homepage slider controller before modifying files.
required_css = [".works-gallery-section", ".works-gallery-track", ".works-lightbox-panel", ".works-gallery-card"]
missing_css = [selector for selector in required_css if selector not in head]
if missing_css:
    raise RuntimeError("Existing shared homepage gallery styles are incomplete: " + repr(missing_css))
if "const section=document.querySelector('[data-works-gallery]')" not in after and "const section=document.querySelector('[data-works-gallery]');" not in after:
    raise RuntimeError("Shared after-footer carousel controller was not found.")
if "data-works-all-modal" not in after or "data-works-lightbox" not in after:
    raise RuntimeError("Shared carousel controller is missing its modal/lightbox integration.")

footer_sha_before = hashlib.sha256(footer_before).hexdigest()
module_bytes = module_text.encode("utf-8")
changed = []
try:
    api.write_bytes(module_path, module_bytes, create_parents=False)
    changed.append(module_path)
    api.write_bytes(footer_path, footer_after.encode("utf-8"), create_parents=False)
    changed.append(footer_path)
    module_readback = api.read_bytes(module_path)
    footer_readback = api.read_bytes(footer_path)
    if module_readback != module_bytes:
        raise RuntimeError("Read-back mismatch for the new service gallery include.")
    if "service-gallery-slider.php" not in footer_readback.decode("utf-8-sig"):
        raise RuntimeError("Read-back failed: shared footer does not include the new module.")
except Exception:
    rollback_errors = []
    if footer_path in changed:
        try: api.write_bytes(footer_path, footer_before, create_parents=False)
        except Exception as exc: rollback_errors.append("footer: " + type(exc).__name__)
    if module_path in changed:
        try: api.delete(module_path)
        except Exception as exc: rollback_errors.append("module: " + type(exc).__name__)
    raise RuntimeError("Gallery installation failed; rollback errors: " + repr(rollback_errors))

# Confirm the module appears only on service URLs and is not included on unrelated pages.
checks = []
test_urls = [
    "https://servis-remstroi.ru/",
    "https://servis-remstroi.ru/kontakty/",
    "https://servis-remstroi.ru/uslugi/",
    "https://servis-remstroi.ru/uslugi/fundamentnye-raboty/zalivka-fundamentov/",
    "https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/",
    "https://servis-remstroi.ru/uslugi/naruzhnaya-otdelka/obshivka-saydingom/"
]
for url in test_urls:
    entry = {"url": url}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as response:
            html = response.read(6 * 1024 * 1024).decode("utf-8", "replace")
            is_service = urllib.parse.urlparse(url).path.startswith("/uslugi/")
            has_gallery = 'data-service-works-gallery' in html and 'data-works-card' in html
            entry.update({
                "http_status": response.status,
                "gallery_present": has_gallery,
                "single_gallery": html.count('data-service-works-gallery') == 1,
                "is_service_route": is_service,
                "expected": (has_gallery if is_service else not has_gallery),
                "ok": response.status == 200 and ((has_gallery if is_service else not has_gallery)) and (not is_service or html.count('data-service-works-gallery') == 1)
            })
    except Exception as exc:
        entry.update({"error": type(exc).__name__ + ": " + str(exc), "ok": False})
    checks.append(entry)

# Browser checks on desktop/mobile verify placement after the third section and that
# the already-shared carousel script initializes cards, arrows and the lightbox.
browser_checks = []
try:
    from playwright.sync_api import sync_playwright
    chrome_path = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Google", "Chrome", "Application", "chrome.exe")
    if not os.path.isfile(chrome_path):
        raise RuntimeError("Installed Chrome was not found at " + chrome_path)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=chrome_path)
        for url, viewport in [
            ("https://servis-remstroi.ru/uslugi/fundamentnye-raboty/zalivka-fundamentov/", {"width": 1365, "height": 900}),
            ("https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/", {"width": 390, "height": 844}),
            ("https://servis-remstroi.ru/uslugi/naruzhnaya-otdelka/obshivka-saydingom/", {"width": 1365, "height": 900}),
            ("https://servis-remstroi.ru/uslugi/remont-i-rekonstrukciya/remont-derevyannyh-domov/", {"width": 390, "height": 844}),
            ("https://servis-remstroi.ru/uslugi/vnutrennyaya-otdelka/ukladka-laminata-i-napolnyh-pokrytiy/", {"width": 1365, "height": 900}),
        ]:
            page = browser.new_page(viewport=viewport)
            item = {"url": url, "viewport": viewport}
            try:
                response = page.goto(url, wait_until="domcontentloaded", timeout=30000)
                page.locator("[data-service-works-gallery]").wait_for(state="visible", timeout=8000)
                data = page.evaluate("""() => {
                  const gallery = document.querySelector('[data-service-works-gallery]');
                  const main = document.querySelector('main');
                  const direct = Array.from(main ? main.children : []).filter(el => el.tagName === 'SECTION');
                  const idx = direct.indexOf(gallery);
                  return {
                    galleryCount: document.querySelectorAll('[data-service-works-gallery]').length,
                    cardCount: gallery ? gallery.querySelectorAll('[data-works-card]').length : 0,
                    positioned: !!(gallery && gallery.dataset.positioned === 'true'),
                    precedingSections: idx,
                    legacyGalleryCount: main ? main.querySelectorAll('section[class*="gallery-section"]:not([data-service-works-gallery])').length : -1,
                    interactiveInit: gallery ? gallery.dataset.interactiveInit === 'true' : false,
                    visible: !!(gallery && gallery.getBoundingClientRect().width > 0),
                    trackWidth: gallery ? Math.round(gallery.querySelector('[data-works-track]').clientWidth) : 0,
                    trackScrollWidth: gallery ? Math.round(gallery.querySelector('[data-works-track]').scrollWidth) : 0
                  };
                }""")
                item.update(data)
                item["ok"] = (
                    response is not None and response.status == 200
                    and data["galleryCount"] == 1
                    and data["cardCount"] == 20
                    and data["positioned"]
                    and data["precedingSections"] == 3
                    and data["legacyGalleryCount"] == 0
                    and data["interactiveInit"]
                    and data["visible"]
                )
                if item["ok"]:
                    next_button = page.locator("[data-service-works-gallery] [data-works-next]")
                    next_button.click()
                    page.wait_for_timeout(350)
                    scroll_after = page.locator("[data-service-works-gallery] [data-works-track]").evaluate("(el) => el.scrollLeft")
                    item["arrow_scrolls"] = scroll_after > 0
                    page.locator("[data-service-works-gallery] [data-works-open-lightbox]").first.click()
                    item["lightbox_opens"] = page.locator("[data-works-lightbox]").is_visible()
                    page.locator("[data-works-lightbox-close]").first.click()
                    item["lightbox_closes"] = not page.locator("[data-works-lightbox]").is_visible()
                    item["ok"] = item["ok"] and item["arrow_scrolls"] and item["lightbox_opens"] and item["lightbox_closes"]
                if item["ok"] and viewport["width"] < 500:
                    page.screenshot(path=str(Path(os.environ["CLOUD_TASK_ARTIFACTS"]) / "service-gallery-mobile.png"), full_page=False)
                elif item["ok"]:
                    page.screenshot(path=str(Path(os.environ["CLOUD_TASK_ARTIFACTS"]) / "service-gallery-desktop.png"), full_page=False)
            except Exception as exc:
                item.update({"ok": False, "error": type(exc).__name__ + ": " + str(exc)})
            browser_checks.append(item)
            page.close()
        browser.close()
except Exception as exc:
    browser_checks.append({"ok": False, "error": type(exc).__name__ + ": " + str(exc)})

report = {
    "status": "success" if all(item.get("ok") for item in checks) and len(browser_checks) == 5 and all(item.get("ok") for item in browser_checks) else "verification_incomplete",
    "module_path": module_path,
    "footer_path": footer_path,
    "files_changed": changed,
    "gallery_cards": 20,
    "uses_existing_homepage_css": True,
    "uses_existing_homepage_carousel_controller": True,
    "placement": "after the third direct section inside main (fourth block, counting hero)",
    "service_routes_checked_http": checks,
    "browser_checks": browser_checks,
    "footer_sha256_before": footer_sha_before,
    "footer_sha256_after": hashlib.sha256(api.read_bytes(footer_path)).hexdigest(),
    "module_sha256": hashlib.sha256(module_readback).hexdigest(),
    "database_accessed": False,
    "database_modified": False
}
out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)
(out / "service_gallery_install_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
if report["status"] != "success":
    raise RuntimeError("Service gallery installed, but one or more live/browser checks failed; inspect service_gallery_install_report.json.")
