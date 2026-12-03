from pathlib import Path
import os
from playwright.sync_api import sync_playwright
out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)
html = """<!doctype html><html><head><meta charset="utf-8"><title>Cloud Sandbox QA</title></head>
<body><main id="probe">UTF-8 Тест</main></body></html>"""
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width":1280,"height":800})
    page.set_content(html, wait_until="domcontentloaded")
    assert page.title() == "Cloud Sandbox QA"
    actual = page.locator("#probe").inner_text()
    assert actual == "UTF-8 Тест", repr(actual)
    page.screenshot(path=str(out / "chrome-smoke-fixed.png"), full_page=True)
    browser.close()
print("CHROME_UTF8_DOM_SCREENSHOT=SUCCESS")
