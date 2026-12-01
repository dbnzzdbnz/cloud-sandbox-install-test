from __future__ import annotations

import hashlib
import io
import json
import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
from playwright.sync_api import sync_playwright

SITE = "https://servis-remstroi.ru"
PAGE_PATH = "pages/our-works.php"
CSS_PATH = "assets/css/our-works.css"
artifacts = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
artifacts.mkdir(parents=True, exist_ok=True)

api = SiteFilesApiClient.from_environment()
page_original = api.read_bytes(PAGE_PATH)
css_original = api.read_bytes(CSS_PATH)
page_hash = hashlib.sha256(page_original).hexdigest()
css_hash = hashlib.sha256(css_original).hexdigest()
page_text = page_original.decode("utf-8")
css_text = css_original.decode("utf-8")

old_heading = "<h1>Фотографии наших работ</h1>"
new_heading = "<h2>Фотографии наших работ</h2>"
old_css = ".ow-intro h1,.ow-section-heading h2{"
new_css = ".ow-intro h2,.ow-section-heading h2{"

if page_text.count(old_heading) != 1:
    raise RuntimeError("The expected introductory H1 must occur exactly once.")
if css_text.count(old_css) != 1:
    raise RuntimeError("The expected introductory heading CSS selector must occur exactly once.")

page_new_text = page_text.replace(old_heading, new_heading, 1)
css_new_text = css_text.replace(old_css, new_css, 1)
page_new = page_new_text.encode("utf-8")
css_new = css_new_text.encode("utf-8")

backup = artifacts / "pre-change-backup"
(backup / "pages").mkdir(parents=True, exist_ok=True)
(backup / "assets" / "css").mkdir(parents=True, exist_ok=True)
(backup / "pages" / "our-works.php").write_bytes(page_original)
(backup / "assets" / "css" / "our-works.css").write_bytes(css_original)

report: dict[str, Any] = {
    "status": "started",
    "site": SITE,
    "database_modified": False,
    "original_photos_modified": False,
    "videos_touched": False,
    "site_files_modified": False,
    "updated_files": [],
    "rollback_performed": False,
}

page_written = False
css_written = False
try:
    api.upload_file(
        PAGE_PATH,
        io.BytesIO(page_new),
        overwrite=True,
        expected_target_sha256=page_hash,
        create_parents=False,
    )
    page_written = True

    api.upload_file(
        CSS_PATH,
        io.BytesIO(css_new),
        overwrite=True,
        expected_target_sha256=css_hash,
        create_parents=False,
    )
    css_written = True

    page_readback = api.read_bytes(PAGE_PATH)
    css_readback = api.read_bytes(CSS_PATH)
    if page_readback != page_new or css_readback != css_new:
        raise RuntimeError("The updated portfolio page or stylesheet failed byte-for-byte read-back verification.")

    report["site_files_modified"] = True
    report["updated_files"] = [
        {
            "path": "/" + PAGE_PATH,
            "original_sha256": page_hash,
            "new_sha256": hashlib.sha256(page_new).hexdigest(),
            "bytes": len(page_new),
            "change": "Changed the introductory section heading from H1 to H2; the page hero remains the only H1",
        },
        {
            "path": "/" + CSS_PATH,
            "original_sha256": css_hash,
            "new_sha256": hashlib.sha256(css_new).hexdigest(),
            "bytes": len(css_new),
            "change": "Retargeted the matching introductory heading style from h1 to h2 without changing its declarations",
        },
    ]
    report["backup"] = {
        "type": "exact original copies in task artifact and persistent GitHub results branch",
        "files": [
            "pre-change-backup/pages/our-works.php",
            "pre-change-backup/assets/css/our-works.css",
        ],
    }

    chrome = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Google" / "Chrome" / "Application" / "chrome.exe"
    if not chrome.exists():
        chrome = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Google" / "Chrome" / "Application" / "chrome.exe"
    launch = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
    if chrome.exists():
        launch["executable_path"] = str(chrome)

    browser_errors: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**launch)
        desktop = browser.new_page(viewport={"width": 1365, "height": 900})
        desktop.on("pageerror", lambda exc: browser_errors.append(str(exc)))

        response = desktop.goto(SITE + "/nashi-raboty/", wait_until="domcontentloaded", timeout=90000)
        if response is None or response.status != 200:
            raise RuntimeError("Portfolio did not return HTTP 200 after the heading fix.")

        desktop.locator(".ow-card").first.wait_for(timeout=20000)
        desktop.wait_for_function(
            "() => { const i=document.querySelector('.ow-card img'); return i && i.complete && i.naturalWidth > 0; }",
            timeout=30000,
        )

        h1_texts = [x.strip() for x in desktop.locator("h1").all_text_contents() if x.strip()]
        h2_texts = [x.strip() for x in desktop.locator("h2").all_text_contents() if x.strip()]
        page1_count = desktop.locator(".ow-card").count()

        desktop.goto(SITE + "/nashi-raboty/?page=2", wait_until="domcontentloaded", timeout=90000)
        page2_count = desktop.locator(".ow-card").count()
        desktop.goto(SITE + "/nashi-raboty/?page=10", wait_until="domcontentloaded", timeout=90000)
        page10_count = desktop.locator(".ow-card").count()

        desktop.goto(SITE + "/nashi-raboty/", wait_until="domcontentloaded", timeout=90000)
        desktop.locator(".ow-card").first.click()
        desktop.locator("[data-ow-lightbox][open]").wait_for(timeout=10000)
        desktop.wait_for_function(
            "() => { const i=document.querySelector('[data-ow-full-image]'); return i && i.complete && i.naturalWidth > 0; }",
            timeout=45000,
        )
        lightbox_initial = desktop.locator("[data-ow-count]").inner_text()
        desktop.locator("[data-ow-next]").click()
        desktop.wait_for_function(
            "() => document.querySelector('[data-ow-count]').textContent.trim().endsWith('002 / 285')",
            timeout=10000,
        )
        desktop.wait_for_function(
            "() => { const i=document.querySelector('[data-ow-full-image]'); return i && i.complete && i.naturalWidth > 0; }",
            timeout=45000,
        )
        lightbox_after_next = desktop.locator("[data-ow-count]").inner_text()
        desktop.locator("[data-ow-close]").click()

        primary_nav = desktop.locator('#primary-nav > a[href="/nashi-raboty/"]').count()
        mega_link = desktop.locator('.mega-menu-works-link[href="/nashi-raboty/"]').count()
        footer_link = desktop.locator('.footer-nav a[href="/nashi-raboty/"]').count()

        mobile = browser.new_page(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
        )
        mobile.on("pageerror", lambda exc: browser_errors.append("mobile: " + str(exc)))
        mobile.goto(SITE + "/", wait_until="domcontentloaded", timeout=90000)
        mobile.locator(".mobile-menu-toggle").click()
        mobile.locator('#primary-nav > a[href="/nashi-raboty/"]').wait_for(state="visible", timeout=10000)
        mobile_nav_visible = mobile.locator('#primary-nav > a[href="/nashi-raboty/"]').is_visible()
        mobile_overflow = mobile.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth")
        browser.close()

    if h1_texts != ["Наши работы"]:
        raise RuntimeError("The portfolio page must have exactly one H1, the page hero heading.")
    if "Фотографии наших работ" not in h2_texts:
        raise RuntimeError("The introductory heading is missing from H2 headings.")
    if page1_count != 30 or page2_count != 30 or page10_count != 15:
        raise RuntimeError("Gallery pagination counts changed unexpectedly.")
    if lightbox_initial != "001 / 285" or lightbox_after_next != "002 / 285":
        raise RuntimeError("The lightbox no longer navigates through the image collection.")
    if primary_nav != 1 or mega_link != 1 or footer_link != 1 or not mobile_nav_visible:
        raise RuntimeError("A global navigation link is missing.")
    if mobile_overflow:
        raise RuntimeError("The mobile portfolio layout has horizontal overflow.")
    if browser_errors:
        raise RuntimeError("Browser JavaScript errors were detected: " + " | ".join(browser_errors[:5]))

    report["status"] = "success"
    report["browser_smoke_test"] = {
        "status": "success",
        "portfolio_http_status": response.status,
        "h1_count": len(h1_texts),
        "h1_texts": h1_texts,
        "h2_texts": h2_texts,
        "page1_photos": page1_count,
        "page2_photos": page2_count,
        "page10_photos": page10_count,
        "lightbox_initial_count": lightbox_initial,
        "lightbox_after_next": lightbox_after_next,
        "desktop_primary_nav_links": primary_nav,
        "services_dropdown_links": mega_link,
        "footer_nav_links": footer_link,
        "mobile_primary_nav_link_visible": mobile_nav_visible,
        "mobile_horizontal_overflow": mobile_overflow,
        "javascript_errors": browser_errors,
    }

except Exception as exc:
    rollback_errors = []
    try:
        if css_written:
            current = api.read_bytes(CSS_PATH)
            api.upload_file(
                CSS_PATH,
                io.BytesIO(css_original),
                overwrite=True,
                expected_target_sha256=hashlib.sha256(current).hexdigest(),
                create_parents=False,
            )
    except Exception as rollback_exc:
        rollback_errors.append("css: " + type(rollback_exc).__name__)
    try:
        if page_written:
            current = api.read_bytes(PAGE_PATH)
            api.upload_file(
                PAGE_PATH,
                io.BytesIO(page_original),
                overwrite=True,
                expected_target_sha256=hashlib.sha256(current).hexdigest(),
                create_parents=False,
            )
    except Exception as rollback_exc:
        rollback_errors.append("page: " + type(rollback_exc).__name__)
    report["rollback_performed"] = not rollback_errors
    if rollback_errors:
        report["rollback_errors"] = rollback_errors
    report["status"] = "failed"
    report["error"] = str(exc)[:1500]
    (artifacts / "portfolio-heading-fix-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("PORTFOLIO_HEADING_FIX=FAILED")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(1)

(artifacts / "portfolio-heading-fix-report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print("PORTFOLIO_HEADING_FIX=SUCCESS")
print(json.dumps(report, ensure_ascii=False, indent=2))
