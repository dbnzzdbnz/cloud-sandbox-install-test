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

SITE = "https://servis-remstroi.ru"
artifacts = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
artifacts.mkdir(parents=True, exist_ok=True)

api = SiteFilesApiClient.from_environment()
report: dict[str, Any] = {
    "status": "started",
    "site": SITE,
    "database_modified": False,
    "videos_touched": False,
    "original_photos_modified": False,
    "site_files_modified": False,
    "updated_files": [],
    "rollback_performed": False,
}

header_path = "includes/header.php"
footer_path = "includes/footer.php"

header_original = api.read_bytes(header_path)
footer_original = api.read_bytes(footer_path)
header_hash = hashlib.sha256(header_original).hexdigest()
footer_hash = hashlib.sha256(footer_original).hexdigest()
header_text = header_original.decode("utf-8")
footer_text = footer_original.decode("utf-8")

header_main_old = '<a href="#about">Наши работы</a>'
header_main_new = '<a href="/nashi-raboty/">Наши работы</a>'
mega_old = (
    '<div class="mega-menu-foot"><span>Не нашли нужную работу?</span>'
    '<a href="#contacts">Расскажите, что требуется сделать '
    '<b aria-hidden="true">→</b></a></div>'
)
mega_new = (
    '<div class="mega-menu-foot"><span>Не нашли нужную работу?</span>'
    '<a class="mega-menu-works-link" href="/nashi-raboty/">Наши работы '
    '<b aria-hidden="true">→</b></a>'
    '<a href="#contacts">Расскажите, что требуется сделать '
    '<b aria-hidden="true">→</b></a></div>'
)
footer_old = '<a href="#about">О компании</a>'
footer_link_new = '<a href="/nashi-raboty/">Наши работы</a>'

assert header_text.count(header_main_old) == 1, "Main navigation link match count must be exactly one."
assert header_text.count(mega_old) == 1, "Services dropdown footer match count must be exactly one."
assert footer_text.count(footer_old) == 1, "Footer navigation link match count must be exactly one."

# Exact rollback copies are stored in the durable Actions result.
backup = artifacts / "pre-change-backup"
backup.mkdir(parents=True, exist_ok=True)
(backup / "includes-header.php").write_bytes(header_original)
(backup / "includes-footer.php").write_bytes(footer_original)

header_new_text = header_text.replace(header_main_old, header_main_new, 1)
header_new_text = header_new_text.replace(mega_old, mega_new, 1)
footer_new_text = footer_text.replace(footer_old, footer_link_new, 1)
header_new = header_new_text.encode("utf-8")
footer_new_bytes = footer_new_text.encode("utf-8")

header_written = False
footer_written = False

try:
    api.upload_file(
        header_path,
        io.BytesIO(header_new),
        overwrite=True,
        expected_target_sha256=header_hash,
        create_parents=False,
    )
    header_written = True

    api.upload_file(
        footer_path,
        io.BytesIO(footer_new_bytes),
        overwrite=True,
        expected_target_sha256=footer_hash,
        create_parents=False,
    )
    footer_written = True

    header_readback = api.read_bytes(header_path)
    footer_readback = api.read_bytes(footer_path)
    if header_readback != header_new or footer_readback != footer_new_bytes:
        raise RuntimeError("Shared navigation files differ from the expected updated bytes after write.")

    if header_readback.decode("utf-8").count(header_main_new) != 1:
        raise RuntimeError("The main header menu link did not pass read-back verification.")
    if header_readback.decode("utf-8").count('class="mega-menu-works-link" href="/nashi-raboty/"') != 1:
        raise RuntimeError("The services dropdown gallery link did not pass read-back verification.")
    if footer_readback.decode("utf-8").count(footer_link_new) != 1:
        raise RuntimeError("The footer menu gallery link did not pass read-back verification.")

    report["updated_files"] = [
        {
            "path": "/" + header_path,
            "original_sha256": header_hash,
            "new_sha256": hashlib.sha256(header_new).hexdigest(),
            "bytes": len(header_new),
            "changes": [
                "Changed the main Our Works menu item from #about to /nashi-raboty/",
                "Added an Our Works link to the services dropdown footer while retaining the contacts CTA",
            ],
        },
        {
            "path": "/" + footer_path,
            "original_sha256": footer_hash,
            "new_sha256": hashlib.sha256(footer_new_bytes).hexdigest(),
            "bytes": len(footer_new_bytes),
            "changes": ["Changed the footer navigation item from About Company to Our Works"],
        },
    ]
    report["backup"] = {
        "type": "exact original copies in task artifact and persistent GitHub results branch",
        "files": [
            "pre-change-backup/includes-header.php",
            "pre-change-backup/includes-footer.php",
        ],
    }
    report["site_files_modified"] = True

    # Browser test using the Chrome installation provisioned by the workflow.
    from playwright.sync_api import sync_playwright

    chrome_path = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Google" / "Chrome" / "Application" / "chrome.exe"
    if not chrome_path.exists():
        chrome_path = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Google" / "Chrome" / "Application" / "chrome.exe"

    launch_options = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
    if chrome_path.exists():
        launch_options["executable_path"] = str(chrome_path)

    browser_errors: list[str] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**launch_options)
        desktop = browser.new_page(viewport={"width": 1365, "height": 900})
        desktop.on("pageerror", lambda exc: browser_errors.append(str(exc)))

        home_response = desktop.goto(SITE + "/", wait_until="domcontentloaded", timeout=90000)
        if home_response is None or home_response.status != 200:
            raise RuntimeError("Homepage did not return HTTP 200 after menu update.")

        primary_count = desktop.locator('#primary-nav > a[href="/nashi-raboty/"]').count()
        mega_count = desktop.locator('.mega-menu-works-link[href="/nashi-raboty/"]').count()
        footer_link = desktop.locator('.footer-nav a[href="/nashi-raboty/"]')
        footer_count = footer_link.count()

        if primary_count != 1 or mega_count != 1 or footer_count != 1:
            raise RuntimeError(
                "Menu link counts are incorrect: primary="
                + str(primary_count) + ", mega=" + str(mega_count) + ", footer=" + str(footer_count)
            )

        # Click the visible header link while the page is still at the top.
        with desktop.expect_navigation(wait_until="domcontentloaded", timeout=90000):
            desktop.locator('#primary-nav > a[href="/nashi-raboty/"]').click()
        if not desktop.url.rstrip("/").endswith("/nashi-raboty"):
            raise RuntimeError("The header Our Works link did not navigate to the portfolio route.")
        if desktop.locator(".ow-card").count() != 30:
            raise RuntimeError("The portfolio route did not display 30 photos after clicking the header link.")

        # Verify the footer link after navigating; the header is intentionally not sticky.
        footer_link.scroll_into_view_if_needed()
        if not footer_link.is_visible():
            raise RuntimeError("Footer Our Works link is not visible.")

        mobile = browser.new_page(
            viewport={"width": 390, "height": 844},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
        )
        mobile.on("pageerror", lambda exc: browser_errors.append("mobile: " + str(exc)))
        mobile_response = mobile.goto(SITE + "/", wait_until="domcontentloaded", timeout=90000)
        if mobile_response is None or mobile_response.status != 200:
            raise RuntimeError("Homepage did not return HTTP 200 in mobile viewport.")

        mobile_toggle = mobile.locator(".mobile-menu-toggle")
        if mobile_toggle.count() != 1:
            raise RuntimeError("Mobile navigation toggle was not found.")
        mobile_toggle.click()
        mobile_nav_link = mobile.locator('#primary-nav > a[href="/nashi-raboty/"]')
        mobile_nav_link.wait_for(state="visible", timeout=10000)
        mobile_nav_visible = mobile_nav_link.is_visible()

        mobile_mega_count = mobile.locator('.mega-menu-works-link[href="/nashi-raboty/"]').count()
        mobile_footer_count = mobile.locator('.footer-nav a[href="/nashi-raboty/"]').count()
        overflow = mobile.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth")

        browser.close()

    if not mobile_nav_visible or mobile_mega_count != 1 or mobile_footer_count != 1:
        raise RuntimeError("One or more Our Works links were not present in the mobile page DOM.")
    if overflow:
        raise RuntimeError("The mobile page gained horizontal overflow after the menu change.")
    if browser_errors:
        raise RuntimeError("Browser JavaScript errors were detected: " + " | ".join(browser_errors[:5]))

    report["browser_smoke_test"] = {
        "status": "success",
        "homepage_http_status": home_response.status,
        "mobile_homepage_http_status": mobile_response.status,
        "desktop_primary_nav_links": primary_count,
        "desktop_services_dropdown_links": mega_count,
        "desktop_footer_nav_links": footer_count,
        "header_link_navigation": desktop.url,
        "portfolio_cards_after_navigation": 30,
        "mobile_primary_nav_link_visible_after_toggle": mobile_nav_visible,
        "mobile_services_dropdown_links": mobile_mega_count,
        "mobile_footer_nav_links": mobile_footer_count,
        "mobile_horizontal_overflow": overflow,
        "javascript_errors": browser_errors,
    }

    report["status"] = "success"

except Exception as exc:
    rollback_errors = []
    try:
        if footer_written:
            current = api.read_bytes(footer_path)
            api.upload_file(
                footer_path,
                io.BytesIO(footer_original),
                overwrite=True,
                expected_target_sha256=hashlib.sha256(current).hexdigest(),
                create_parents=False,
            )
    except Exception as rollback_exc:
        rollback_errors.append("footer: " + type(rollback_exc).__name__)
    try:
        if header_written:
            current = api.read_bytes(header_path)
            api.upload_file(
                header_path,
                io.BytesIO(header_original),
                overwrite=True,
                expected_target_sha256=hashlib.sha256(current).hexdigest(),
                create_parents=False,
            )
    except Exception as rollback_exc:
        rollback_errors.append("header: " + type(rollback_exc).__name__)
    report["rollback_performed"] = not rollback_errors
    if rollback_errors:
        report["rollback_errors"] = rollback_errors
    report["status"] = "failed"
    report["error"] = str(exc)[:1500]
    out = artifacts / "navigation-deployment-report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("PORTFOLIO_NAVIGATION_DEPLOYMENT=FAILED")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(1)

report["backup"] = {
    "type": "exact original copies in task artifact and persistent GitHub results branch",
    "files": [
        "pre-change-backup/includes-header.php",
        "pre-change-backup/includes-footer.php",
    ],
}
(artifacts / "navigation-deployment-report.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print("PORTFOLIO_NAVIGATION_DEPLOYMENT=SUCCESS")
print(json.dumps(report, ensure_ascii=False, indent=2))
