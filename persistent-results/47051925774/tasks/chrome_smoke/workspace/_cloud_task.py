from pathlib import Path
import os
from playwright.sync_api import sync_playwright
out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 800})
    response = page.goto("data:text/html,<title>Cloud%20Sandbox%20QA</title><main id='probe'>UTF-8%20%D0%A2%D0%B5%D1%81%D1%82</main>")
    assert response is None or response.ok
    assert page.title() == "Cloud Sandbox QA"
    assert page.locator("#probe").inner_text() == "UTF-8 Тест"
    page.screenshot(path=str(out / "chrome-smoke.png"), full_page=True)
    browser.close()
print("CHROME_CHANNEL=chrome")
print("PLAYWRIGHT_DOM_AND_SCREENSHOT=SUCCESS")