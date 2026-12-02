import os, sys, json, shutil, time
from pathlib import Path
from playwright.sync_api import sync_playwright

base = "https://servis-remstroi.ru"
artifacts = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
artifacts.mkdir(parents=True, exist_ok=True)
chrome = shutil.which("chrome") or shutil.which("chrome.exe")
if not chrome:
    for candidate in [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]:
        if Path(candidate).exists():
            chrome = candidate
            break
if not chrome:
    raise RuntimeError("Chrome executable was not found on the runner.")

report = {
    "status": "running",
    "desktop": {},
    "mobile": {},
    "errors": [],
    "screenshots": [],
}
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, executable_path=chrome)
    page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
    page.set_default_timeout(15000)
    page.on("pageerror", lambda exc: report["errors"].append("pageerror: " + str(exc)))
    page.on("console", lambda msg: report["errors"].append("console: " + msg.text) if msg.type == "error" else None)

    def visit(path):
        response = page.goto(base + path, wait_until="networkidle", timeout=60000)
        if response is None:
            raise RuntimeError(f"No HTTP response for {path}")
        return response.status

    home_status = visit("/")
    page.locator(".nav-reviews").hover()
    page.wait_for_timeout(350)
    desktop_menu_visible = page.locator(".nav-reviews-menu").is_visible()
    desktop_review_href = page.locator('.nav-reviews-menu a[href="/otzyvy/"]').count()
    desktop_video_href = page.locator('.nav-reviews-menu a[href="/video-otzyvy/"]').count()
    page.screenshot(path=str(artifacts / "reviews-dropdown-desktop.png"), full_page=False)
    report["screenshots"].append("reviews-dropdown-desktop.png")

    review_status = visit("/otzyvy/")
    review_h1 = page.locator("main h1").all_text_contents()
    real_review_visible = page.get_by_text("Ремонтировали наш деревянный дом", exact=False).count() == 1
    direction_cards = page.locator(".rv-direction-card").count()
    directions_truthful = page.get_by_text("не дополнительные отзывы клиентов", exact=False).count() == 1
    footer_reviews = page.locator('.footer-nav a[href="/otzyvy/"]').count()
    footer_videos = page.locator('.footer-nav a[href="/video-otzyvy/"]').count()
    page.screenshot(path=str(artifacts / "reviews-page-desktop.png"), full_page=True)
    report["screenshots"].append("reviews-page-desktop.png")

    video_status = visit("/video-otzyvy/")
    video_h1 = page.locator("main h1").all_text_contents()
    cards = page.locator("[data-vt-open]")
    card_count = cards.count()
    first_poster = page.locator(".vt-card-visual img").first
    poster_loaded = page.wait_for_function(
        "() => { const i=document.querySelector('.vt-card-visual img'); return !!i && i.complete && i.naturalWidth > 0; }",
        timeout=20000
    ) is not None
    poster_info = page.locator(".vt-card-visual img").first.evaluate(
        "(i) => ({src:i.getAttribute('src'),width:i.naturalWidth,height:i.naturalHeight})"
    )
    poster_response = page.request.get(base + "/assets/images/video-testimonials/posters/video-001.webp")
    video_response = page.request.get(base + "/assets/videos/testimonials/video-001.mp4")
    favicon_response = page.request.get(base + "/favicon.ico")
    player_card = cards.first
    player_card.click()
    dialog = page.locator("[data-vt-dialog]")
    dialog_open = dialog.evaluate("(d) => d.open")
    player = page.locator("[data-vt-player]")
    player_src_set = player.get_attribute("src")
    page.wait_for_function(
        "() => { const v=document.querySelector('[data-vt-player]'); return v && (v.readyState >= 2 || v.error); }",
        timeout=45000
    )
    page.wait_for_timeout(1800)
    playback = player.evaluate("""v => ({
      readyState:v.readyState,
      currentTime:v.currentTime,
      paused:v.paused,
      videoWidth:v.videoWidth,
      videoHeight:v.videoHeight,
      error:v.error ? {code:v.error.code,message:v.error.message} : null
    })""")
    player_close = page.locator("[data-vt-close]")
    player_close.click()
    page.wait_for_timeout(250)
    close_state = player.evaluate("""v => ({
      paused:v.paused,
      hasSrc:v.hasAttribute('src'),
      hasPoster:v.hasAttribute('poster'),
      readyState:v.readyState
    })""")
    page.screenshot(path=str(artifacts / "video-reviews-page-desktop.png"), full_page=True)
    report["screenshots"].append("video-reviews-page-desktop.png")

    # Mobile navigation: open hamburger, tap "Отзывы", inspect the nested menu.
    page.set_viewport_size({"width":390,"height":844})
    mobile_home_status = visit("/")
    page.locator(".mobile-menu-toggle").click()
    mobile_nav_open = page.locator(".site-header.is-mobile-open #primary-nav").is_visible()
    page.locator(".nav-reviews-toggle").click()
    mobile_menu_visible = page.locator(".nav-reviews-menu").is_visible()
    mobile_review_visible = page.locator('.nav-reviews-menu a[href="/otzyvy/"]').is_visible()
    mobile_video_visible = page.locator('.nav-reviews-menu a[href="/video-otzyvy/"]').is_visible()
    mobile_menu_state = page.locator(".nav-reviews-toggle").get_attribute("aria-expanded")
    page.screenshot(path=str(artifacts / "reviews-dropdown-mobile.png"), full_page=False)
    report["screenshots"].append("reviews-dropdown-mobile.png")

    # Click into the video page and check the small-screen gallery and dialog.
    page.locator('.nav-reviews-menu a[href="/video-otzyvy/"]').click()
    page.wait_for_load_state("networkidle")
    mobile_video_cards = page.locator("[data-vt-open]").count()
    mobile_dimensions = page.evaluate("""() => ({
      width:document.documentElement.clientWidth,
      scrollWidth:document.documentElement.scrollWidth,
      bodyWidth:document.body.scrollWidth
    })""")
    page.locator("[data-vt-open]").first.click()
    mobile_dialog_open = page.locator("[data-vt-dialog]").evaluate("(d) => d.open")
    page.locator("[data-vt-close]").click()
    mobile_close_state = page.locator("[data-vt-player]").evaluate("(v) => ({paused:v.paused,hasSrc:v.hasAttribute('src')})")

    # Check homepage, portfolio and all new media files return HTTP 200.
    portfolio_status = visit("/nashi-raboty/")
    media_statuses = {
        "poster": poster_response.status,
        "video": video_response.status,
        "favicon": favicon_response.status,
    }
    report["desktop"] = {
        "home_http": home_status,
        "desktop_dropdown_visible_on_hover": desktop_menu_visible,
        "desktop_reviews_link_count": desktop_review_href,
        "desktop_video_reviews_link_count": desktop_video_href,
        "reviews_http": review_status,
        "reviews_h1": review_h1,
        "actual_review_present": real_review_visible,
        "separate_service_direction_cards": direction_cards,
        "service_examples_correctly_labelled": directions_truthful,
        "footer_reviews_link_count": footer_reviews,
        "footer_video_reviews_link_count": footer_videos,
        "video_reviews_http": video_status,
        "video_reviews_h1": video_h1,
        "video_card_count": card_count,
        "first_poster_loaded": poster_loaded,
        "first_poster_dimensions": poster_info,
        "media_http": media_statuses,
        "dialog_open_on_click": dialog_open,
        "player_src": player_src_set,
        "playback": playback,
        "player_after_close": close_state,
        "portfolio_http": portfolio_status,
    }
    report["mobile"] = {
        "home_http": mobile_home_status,
        "mobile_nav_open": mobile_nav_open,
        "submenu_visible_after_tap": mobile_menu_visible,
        "reviews_link_visible": mobile_review_visible,
        "video_reviews_link_visible": mobile_video_visible,
        "submenu_aria_expanded": mobile_menu_state,
        "video_cards_count": mobile_video_cards,
        "viewport": mobile_dimensions,
        "dialog_open_on_click": mobile_dialog_open,
        "player_after_close": mobile_close_state,
    }

    checks = [
        home_status == 200,
        desktop_menu_visible,
        desktop_review_href == 1,
        desktop_video_href == 1,
        review_status == 200,
        review_h1 == ["Отзывы"],
        real_review_visible,
        direction_cards == 6,
        directions_truthful,
        footer_reviews == 1,
        footer_videos == 1,
        video_status == 200,
        video_h1 == ["Видеоотзывы"],
        card_count == 14,
        poster_loaded,
        poster_response.status == 200,
        video_response.status == 200,
        favicon_response.status == 200,
        dialog_open,
        player_src_set == "/assets/videos/testimonials/video-001.mp4",
        playback["paused"] is False,
        playback["currentTime"] > 0.3,
        playback["videoWidth"] > 0,
        close_state["paused"] is True,
        close_state["hasSrc"] is False,
        close_state["hasPoster"] is False,
        portfolio_status == 200,
        mobile_home_status == 200,
        mobile_nav_open,
        mobile_menu_visible,
        mobile_review_visible,
        mobile_video_visible,
        mobile_menu_state == "true",
        mobile_video_cards == 14,
        mobile_dimensions["scrollWidth"] <= mobile_dimensions["width"] + 1,
        mobile_dialog_open,
        mobile_close_state["paused"] is True,
        mobile_close_state["hasSrc"] is False,
        len(report["errors"]) == 0,
    ]
    report["checks_passed"] = sum(bool(x) for x in checks)
    report["checks_total"] = len(checks)
    report["status"] = "success" if all(checks) else "failed"
    (artifacts / "browser-qa-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    browser.close()

print(json.dumps(report, ensure_ascii=False, indent=2))
if report["status"] != "success":
    raise RuntimeError(f"Browser QA failed {report['checks_passed']}/{report['checks_total']} checks.")
