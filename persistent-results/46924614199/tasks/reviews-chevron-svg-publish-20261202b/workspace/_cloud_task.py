import os, sys, json, hashlib
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

api = SiteFilesApiClient.from_environment()
art = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
art.mkdir(parents=True, exist_ok=True)

path = "includes/header.php"
expected_sha = "1acd70530d190902bab48c4d94663bccd74481bfa23613d8e2d302c23018fc36"
report = {
    "status": "started",
    "database_accessed": False,
    "database_modified": False,
    "credentials_emitted": False,
    "site_files_modified": False,
    "file": {},
    "browser_checks": [],
    "rollback_errors": []
}

original = api.read_bytes(path)
before_sha = hashlib.sha256(original).hexdigest()
if before_sha != expected_sha:
    raise RuntimeError("Header changed since audit; refusing to overwrite.")
header = original.decode("utf-8-sig")

old = '<span class="nav-reviews-chevron" aria-hidden="true">⌄</span>'
new = (
    '<span class="nav-reviews-chevron" aria-hidden="true">'
    '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" '
    'xmlns="http://www.w3.org/2000/svg" focusable="false" '
    'style="display:block;flex:none">'
    '<path d="m3.5 6 4.5 4 4.5-4" stroke="currentColor" '
    'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>'
    '</svg></span>'
)
if header.count(old) != 1:
    raise RuntimeError("Expected exactly one old chevron; found " + str(header.count(old)))
if "nav-reviews-chevron" in header and "<svg" in header[header.find("nav-reviews-chevron"):header.find("nav-reviews-chevron") + 500]:
    raise RuntimeError("SVG already present; refusing duplicate patch.")

header_new = header.replace(old, new, 1)
updated = header_new.encode("utf-8")
(art / "backup-header.php").write_bytes(original)

written = False
try:
    if api.read_bytes(path) != original:
        raise RuntimeError("Header changed immediately before write.")
    api.write_bytes(path, updated, create_parents=False)
    written = True
    actual = api.read_bytes(path)
    if actual != updated:
        raise RuntimeError("Header read-back mismatch.")
    final_sha = hashlib.sha256(actual).hexdigest()
    final_text = actual.decode("utf-8-sig", errors="replace")
    if final_text.count(new) != 1 or old in final_text:
        raise RuntimeError("SVG markup count check failed.")

    report["file"] = {
        "path": path,
        "before_sha256": before_sha,
        "after_sha256": final_sha,
        "before_bytes": len(original),
        "after_bytes": len(actual),
        "readback_verified": True,
        "old_glyph_count_after": final_text.count(old),
        "svg_chevron_count_after": final_text.count('viewBox="0 0 16 16"')
    }

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        for width in [1280, 390]:
            context = browser.new_context(viewport={"width": width, "height": 900}, is_mobile=(width < 700), has_touch=(width < 700))
            for route in ["/", "/otzyvy/"]:
                page = context.new_page()
                response = page.goto("https://servis-remstroi.ru" + route, wait_until="domcontentloaded", timeout=30000)
                if not response or response.status != 200:
                    raise RuntimeError("Page HTTP failure: " + route)
                if width < 700:
                    mobile_toggle = page.locator(".mobile-menu-toggle")
                    if mobile_toggle.count() and mobile_toggle.is_visible():
                        mobile_toggle.click()
                        page.locator("#primary-nav").wait_for(state="visible", timeout=3000)
                button = page.locator(".nav-reviews-toggle")
                svg = button.locator("svg")
                if button.count() != 1 or svg.count() != 1:
                    raise RuntimeError("SVG toggle missing on " + route + " at " + str(width))
                if button.get_attribute("aria-expanded") != "false":
                    raise RuntimeError("Initial aria-expanded should be false.")
                if button.get_attribute("aria-controls") != "reviews-submenu":
                    raise RuntimeError("aria-controls changed unexpectedly.")
                if button.locator("span").first.inner_text().strip() != "Отзывы":
                    raise RuntimeError("Button label changed unexpectedly.")
                if page.locator(".nav-reviews-chevron").inner_text().strip() != "":
                    raise RuntimeError("Legacy chevron text is still present.")
                button.click()
                if button.get_attribute("aria-expanded") != "true":
                    raise RuntimeError("Button did not toggle aria-expanded.")
                page.wait_for_timeout(250)
                transform = page.locator(".nav-reviews-chevron").evaluate("(el) => getComputedStyle(el).transform")
                if transform in ("none", "matrix(1, 0, 0, 1, 0, 0)"):
                    raise RuntimeError("SVG parent rotation did not run.")
                report["browser_checks"].append({
                    "route": route,
                    "viewport_width": width,
                    "http": response.status,
                    "svg_present": True,
                    "button_label_preserved": True,
                    "aria_expanded_toggles": True,
                    "rotation_preserved": True
                })
                page.close()
            context.close()
        browser.close()

    report["site_files_modified"] = True
    report["status"] = "success"
except Exception as exc:
    if written:
        try:
            api.write_bytes(path, original, create_parents=False)
            if api.read_bytes(path) != original:
                raise RuntimeError("Rollback read-back mismatch.")
        except Exception as rollback_exc:
            report["rollback_errors"].append({
                "error_type": type(rollback_exc).__name__,
                "message": str(rollback_exc)[:300]
            })
    report["status"] = "failed"
    report["failure"] = {
        "error_type": type(exc).__name__,
        "message": str(exc)[:500]
    }
    raise
finally:
    (art / "reviews-chevron-svg-publish-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

print("REVIEWS_CHEVRON_SVG_PUBLISH=" + report["status"].upper())
print(json.dumps(report, ensure_ascii=False, indent=2))
