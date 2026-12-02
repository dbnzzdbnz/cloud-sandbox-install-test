from __future__ import annotations
import os, sys, json, hashlib, shutil
from pathlib import Path
from urllib.parse import urlparse, urljoin
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

SITE = "https://servis-remstroi.ru"
api = SiteFilesApiClient.from_environment()
workspace = Path(os.environ["CLOUD_TASK_WORKSPACE"])
artifacts = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
backup = artifacts / "pre-change-backup"
backup.mkdir(parents=True, exist_ok=True)

report = {
    "status": "started",
    "database_modified": False,
    "form_handler_modified": False,
    "shared_head_modified": False,
    "homepage_review_content_modified": False,
    "video_reviews_modified": False,
    "new_routes_created": ["/kontakty/"],
    "modified_existing_files": [],
    "created_files": [],
    "checks": {}
}

def read_text(path: str) -> str:
    return api.read_bytes(path).decode("utf-8-sig", errors="replace")

def write_text(path: str, content: str, create_parents: bool = True) -> None:
    api.write_bytes(path, content.encode("utf-8"), create_parents=create_parents)

def backup_file(path: str) -> dict:
    raw = api.read_bytes(path)
    target = backup / path.replace("/", "__")
    target.write_bytes(raw)
    return {
        "path": path,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "backup": str(target.relative_to(artifacts)).replace("\\", "/")
    }

# Confirm the homepage testimonial is the one and only real written review.
homepage = read_text("pages/home.php")
review_data = read_text("includes/reviews-content.php")
reviews_page = read_text("pages/reviews.php")
expected_quote = "«Отличная команда! Ремонтировали наш деревянный дом — результат превзошёл ожидания. Быстро, качественно, красиво!»"
assert expected_quote in homepage, "The known review quote is not present on the homepage."
assert expected_quote in review_data, "The existing reviews data does not contain the homepage quote."
assert "Анна и Сергей" in homepage and "Анна и Сергей" in review_data
assert "Московская область" in homepage and "Московская область" in review_data
assert "foreach ($reviews as $review)" in reviews_page, "The reviews page no longer uses the shared real-review data."
assert "review-service-slide" in homepage, "Expected homepage editorial service cards were not found."
assert "Остальные карточки показывают тематику услуг и не являются отзывами." in homepage or "не являются отзывами" in homepage
report["checks"]["source_review"] = {
    "homepage_contains_exact_quote": True,
    "shared_reviews_data_contains_exact_quote": True,
    "client_name": "Анна и Сергей",
    "client_region": "Московская область",
    "genuine_text_reviews_found": 1,
    "editorial_service_cards_not_counted_as_reviews": True
}

# Back up every file that will be modified.
existing_paths = [
    "pages/reviews.php",
    "includes/header.php",
    "includes/footer.php"
]
backups = [backup_file(path) for path in existing_paths]
report["backups"] = backups

# Build the one requested missing Contacts page using only verified public contact details.
contacts_page = r'''<?php
declare(strict_types=1);

$pageMetaTitle = 'Контакты Servis-Remstroi — телефон, почта, Москва и область';
$pageMetaDescription = 'Контакты Servis-Remstroi: телефон, электронная почта и мессенджеры. Работаем в Москве и Московской области, выезжаем на объекты по региону.';
$pageCanonicalUrl = 'https://servis-remstroi.ru/kontakty/';
$pageStylesheet = '/assets/css/contacts.css';
$pageHeroTitle = 'Контакты';
$pageHeroBreadcrumbs = [];

$e = static function ($value): string {
    return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
};
?>
<!doctype html>
<html lang="ru">
<?php require APP_ROOT . '/includes/head.php'; ?>
<body>
<?php require APP_ROOT . '/includes/header.php'; ?>
<main id="top" class="ct-page">
    <?php require APP_ROOT . '/includes/page-hero.php'; ?>

    <section class="ct-intro wrap" aria-labelledby="ct-intro-title">
        <div class="ct-intro-copy">
            <span class="ct-kicker">SERVIS-REMSTROI · МОСКВА И МОСКОВСКАЯ ОБЛАСТЬ</span>
            <h2 id="ct-intro-title">Обсудим задачу по вашему дому</h2>
            <p>Свяжитесь с нами удобным способом. Уточним, какие работы требуются, обсудим особенности деревянного дома и подскажем, с чего начать.</p>
        </div>
        <div class="ct-region-note">
            <span class="ct-region-icon" aria-hidden="true">⌖</span>
            <div>
                <strong>Москва и Московская область</strong>
                <span>Выезжаем на объекты по региону</span>
            </div>
        </div>
    </section>

    <section class="ct-contacts wrap" aria-label="Способы связи">
        <a class="ct-contact-card ct-contact-phone" href="tel:+79152925564">
            <span class="ct-card-icon" aria-hidden="true">☎</span>
            <span class="ct-card-label">ПОЗВОНИТЬ НАМ</span>
            <strong>8 (915) 292-55-64</strong>
            <small>Ежедневно · с 9:00 до 21:00</small>
            <span class="ct-card-action">Позвонить <b aria-hidden="true">→</b></span>
        </a>

        <a class="ct-contact-card" href="mailto:alex_stroy2015@mail.ru">
            <span class="ct-card-icon" aria-hidden="true">✉</span>
            <span class="ct-card-label">ЭЛЕКТРОННАЯ ПОЧТА</span>
            <strong>alex_stroy2015@mail.ru</strong>
            <small>Напишите о вашей задаче и задайте вопрос</small>
            <span class="ct-card-action">Написать письмо <b aria-hidden="true">→</b></span>
        </a>

        <a class="ct-contact-card" href="https://wa.me/79152925564" target="_blank" rel="noopener noreferrer">
            <span class="ct-card-icon" aria-hidden="true">✆</span>
            <span class="ct-card-label">МЕССЕНДЖЕР</span>
            <strong>WhatsApp</strong>
            <small>Можно отправить сообщение и фотографии объекта</small>
            <span class="ct-card-action">Открыть WhatsApp <b aria-hidden="true">↗</b></span>
        </a>

        <a class="ct-contact-card" href="https://max.ru/" target="_blank" rel="noopener noreferrer">
            <span class="ct-card-icon" aria-hidden="true">↗</span>
            <span class="ct-card-label">МЕССЕНДЖЕР</span>
            <strong>MAX</strong>
            <small>Свяжитесь с нами через мессенджер</small>
            <span class="ct-card-action">Открыть MAX <b aria-hidden="true">↗</b></span>
        </a>
    </section>

    <section class="ct-callback wrap" aria-labelledby="ct-callback-title">
        <div class="ct-callback-copy">
            <span class="ct-kicker">ЕСТЬ ВОПРОС ПО РЕМОНТУ ИЛИ СТРОИТЕЛЬСТВУ?</span>
            <h2 id="ct-callback-title">Расскажите, что нужно сделать</h2>
            <p>Оставьте запрос на обратный звонок через форму сайта или позвоните напрямую. Выезд и состав работ обсуждаются с учётом объекта и его расположения.</p>
        </div>
        <div class="ct-callback-actions">
            <button class="btn yellow" type="button" data-open-callback>Заказать обратный звонок <span aria-hidden="true">→</span></button>
            <button class="ct-drawer-button" type="button" data-open-contacts>Посмотреть контакты и способы связи</button>
        </div>
    </section>

    <section class="ct-related wrap" aria-labelledby="ct-related-title">
        <div>
            <span class="ct-kicker">ПОЛЕЗНЫЕ РАЗДЕЛЫ</span>
            <h2 id="ct-related-title">Перед обращением</h2>
            <p>Посмотрите направления работ и опубликованные материалы о выполнении услуг.</p>
        </div>
        <nav class="ct-related-links" aria-label="Полезные разделы сайта">
            <a href="/uslugi/">Каталог услуг <span aria-hidden="true">→</span></a>
            <a href="/nashi-raboty/">Наши работы <span aria-hidden="true">→</span></a>
            <a href="/otzyvy/">Текстовые отзывы <span aria-hidden="true">→</span></a>
            <a href="/video-otzyvy/">Видеоотзывы <span aria-hidden="true">→</span></a>
        </nav>
    </section>
</main>
<?php require APP_ROOT . '/includes/footer.php'; ?>
<?php require APP_ROOT . '/includes/after-footer.php'; ?>
</body>
</html>
'''

contacts_css = r'''/* Contacts page — isolated page-level styles */
.ct-page {
    padding-bottom: clamp(44px, 6vw, 88px);
    background: #fff9e8;
}
.ct-intro {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(270px, .55fr);
    gap: clamp(24px, 5vw, 72px);
    align-items: center;
    padding-top: clamp(38px, 5vw, 68px);
    padding-bottom: clamp(28px, 4vw, 48px);
}
.ct-kicker {
    display: inline-flex;
    align-items: center;
    gap: 9px;
    color: #527b22;
    font-size: 11px;
    line-height: 1.5;
    font-weight: 800;
    letter-spacing: .13em;
}
.ct-intro h2,
.ct-related h2 {
    margin: 12px 0 14px;
    color: #28520e;
    font-size: clamp(27px, 3vw, 42px);
    line-height: 1.12;
    letter-spacing: -.035em;
}
.ct-intro p,
.ct-related p {
    max-width: 700px;
    margin: 0;
    color: #635b49;
    font-size: 16px;
    line-height: 1.75;
}
.ct-region-note {
    display: flex;
    align-items: center;
    gap: 17px;
    padding: 22px 24px;
    border: 1px solid #dfe8cc;
    border-radius: 22px;
    background: #f3f6e8;
}
.ct-region-icon {
    display: grid;
    place-items: center;
    width: 52px;
    height: 52px;
    flex: none;
    border-radius: 50%;
    background: #e2edca;
    color: #356a13;
    font-size: 30px;
}
.ct-region-note strong,
.ct-region-note span:last-child {
    display: block;
}
.ct-region-note strong {
    color: #2e5019;
    font-size: 15px;
    line-height: 1.4;
}
.ct-region-note span:last-child {
    margin-top: 5px;
    color: #746b57;
    font-size: 13px;
    line-height: 1.5;
}
.ct-contacts {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 16px;
}
.ct-contact-card {
    display: flex;
    min-width: 0;
    flex-direction: column;
    align-items: flex-start;
    padding: 23px 20px 21px;
    border: 1px solid #e8dfc7;
    border-radius: 22px;
    background: #fff;
    box-shadow: 0 8px 26px rgba(81, 69, 34, .07);
    transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease;
}
.ct-contact-card:hover {
    transform: translateY(-3px);
    border-color: #b6ce8b;
    box-shadow: 0 14px 32px rgba(53, 91, 22, .12);
}
.ct-card-icon {
    display: grid;
    place-items: center;
    width: 48px;
    height: 48px;
    margin-bottom: 20px;
    border-radius: 15px;
    background: #edf3df;
    color: #356a13;
    font-size: 25px;
}
.ct-card-label {
    color: #87916d;
    font-size: 10px;
    font-weight: 800;
    letter-spacing: .13em;
}
.ct-contact-card strong {
    display: block;
    overflow-wrap: anywhere;
    margin-top: 9px;
    color: #2c4f16;
    font-size: clamp(16px, 1.35vw, 20px);
    line-height: 1.35;
}
.ct-contact-card small {
    display: block;
    min-height: 42px;
    margin-top: 9px;
    color: #756d5b;
    font-size: 12px;
    line-height: 1.6;
}
.ct-card-action {
    display: inline-flex;
    align-items: center;
    gap: 9px;
    margin-top: 16px;
    color: #356a13;
    font-size: 13px;
    font-weight: 800;
}
.ct-card-action b {
    font-size: 17px;
}
.ct-callback {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 28px;
    margin-top: clamp(30px, 4vw, 48px);
    padding: clamp(25px, 4vw, 42px);
    border-radius: 28px;
    color: #fff;
    background: linear-gradient(112deg, #4a8d09, #194b0b);
    box-shadow: 0 15px 34px rgba(40, 77, 12, .17);
}
.ct-callback .ct-kicker {
    color: #d7edaf;
}
.ct-callback h2 {
    margin: 10px 0 10px;
    color: #fff;
    font-size: clamp(25px, 2.7vw, 36px);
    line-height: 1.12;
}
.ct-callback p {
    max-width: 690px;
    margin: 0;
    color: rgba(255,255,255,.88);
    font-size: 14px;
    line-height: 1.7;
}
.ct-callback-actions {
    display: flex;
    min-width: 250px;
    flex-direction: column;
    align-items: stretch;
    gap: 12px;
}
.ct-callback-actions .btn {
    text-align: center;
    white-space: normal;
    cursor: pointer;
}
.ct-drawer-button {
    padding: 10px 14px;
    border: 1px solid rgba(255,255,255,.4);
    border-radius: 999px;
    color: #fff;
    background: rgba(255,255,255,.08);
    font: inherit;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
}
.ct-drawer-button:hover {
    background: rgba(255,255,255,.16);
}
.ct-related {
    display: grid;
    grid-template-columns: minmax(0, .8fr) minmax(0, 1.2fr);
    gap: 32px;
    align-items: center;
    padding-top: clamp(36px, 5vw, 64px);
}
.ct-related h2 {
    margin-bottom: 8px;
    font-size: clamp(24px, 2.5vw, 32px);
}
.ct-related p {
    font-size: 14px;
}
.ct-related-links {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
}
.ct-related-links a {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    min-height: 52px;
    padding: 12px 16px;
    border: 1px solid #e4dcc7;
    border-radius: 14px;
    background: #fff;
    color: #355a1d;
    font-size: 13px;
    font-weight: 800;
}
.ct-related-links a:hover {
    border-color: #a9c783;
    background: #f4f7eb;
}
.ct-related-links span {
    font-size: 17px;
}
@media (max-width: 1050px) {
    .ct-contacts {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .ct-contact-card strong {
        font-size: clamp(17px, 2vw, 21px);
    }
}
@media (max-width: 760px) {
    .ct-intro {
        grid-template-columns: 1fr;
        gap: 22px;
    }
    .ct-callback {
        align-items: flex-start;
        flex-direction: column;
    }
    .ct-callback-actions {
        width: 100%;
        min-width: 0;
    }
    .ct-related {
        grid-template-columns: 1fr;
        gap: 20px;
    }
}
@media (max-width: 480px) {
    .ct-contacts {
        grid-template-columns: 1fr;
        gap: 12px;
    }
    .ct-contact-card {
        padding: 19px;
    }
    .ct-card-icon {
        margin-bottom: 13px;
    }
    .ct-contact-card small {
        min-height: 0;
    }
    .ct-related-links {
        grid-template-columns: 1fr;
    }
    .ct-callback {
        border-radius: 22px;
    }
}
@media (prefers-reduced-motion: reduce) {
    .ct-contact-card {
        transition: none;
    }
}
'''

# Add canonical metadata to the existing text reviews page and a link to the new Contacts page.
canonical_line = "$pageCanonicalUrl = 'https://servis-remstroi.ru/otzyvy/';"
if "$pageCanonicalUrl" not in reviews_page:
    marker = "$pageStylesheet = '/assets/css/reviews.css';"
    assert reviews_page.count(marker) == 1
    reviews_page = reviews_page.replace(marker, marker + "\n" + canonical_line, 1)
else:
    assert canonical_line in reviews_page, "Unexpected reviews canonical is already present."

old_reviews_bottom = '''            <div class="rv-bottom-link">
                <a href="/video-otzyvy/" class="rv-video-link">Перейти к видеоотзывам <span aria-hidden="true">→</span></a>
            </div>'''
new_reviews_bottom = '''            <div class="rv-bottom-link">
                <a href="/kontakty/" class="rv-video-link">Связаться с нами <span aria-hidden="true">→</span></a>
                <a href="/video-otzyvy/" class="rv-video-link">Перейти к видеоотзывам <span aria-hidden="true">→</span></a>
            </div>'''
assert reviews_page.count(old_reviews_bottom) == 1, "Could not uniquely locate the reviews page's existing bottom links."
reviews_page = reviews_page.replace(old_reviews_bottom, new_reviews_bottom, 1)

# The shared nav/footer links were using homepage-only fragments on every route.
# Make the section links valid from all pages and add the requested Contacts route.
header = read_text("includes/header.php")
footer = read_text("includes/footer.php")

def replace_link(source: str, old: str, new: str, expected_min: int = 1) -> tuple[str, int]:
    count = source.count(old)
    assert count >= expected_min, f"Expected at least {expected_min} occurrences of {old!r}, found {count}."
    return source.replace(old, new), count

header_changes = {}
for old, new in [
    ('href="#top"', 'href="/"'),
    ('href="#advantages"', 'href="/#advantages"'),
    ('href="#process"', 'href="/#process"'),
    ('href="#contacts"', 'href="/kontakty/"'),
]:
    header, count = replace_link(header, old, new, 1)
    header_changes[old] = {"new":new,"replacements":count}

footer_changes = {}
for old, new in [
    ('href="#top"', 'href="/"'),
    ('href="#advantages"', 'href="/#advantages"'),
    ('href="#process"', 'href="/#process"'),
    ('href="#contacts"', 'href="/kontakty/"'),
]:
    footer, count = replace_link(footer, old, new, 1)
    footer_changes[old] = {"new":new,"replacements":count}

# A dedicated canonical is emitted by the existing shared head component.
route_wrapper = """<?php
declare(strict_types=1);

require_once dirname(__DIR__) . '/includes/bootstrap.php';
require APP_ROOT . '/pages/contacts.php';
"""
contacts_path = "kontakty/index.php"
assert not api.exists(contacts_path), "Contacts route unexpectedly appeared after the read-only inventory; refusing to overwrite it."
assert not api.exists("pages/contacts.php"), "Contacts template unexpectedly appeared; refusing to overwrite it."
assert not api.exists("assets/css/contacts.css"), "Contacts stylesheet unexpectedly appeared; refusing to overwrite it."

# Validate local modifications before writing them to the live website.
assert canonical_line in reviews_page
assert 'href="/kontakty/"' in reviews_page
assert 'href="/kontakty/"' in header and 'href="/kontakty/"' in footer
assert 'href="/#advantages"' in header and 'href="/#process"' in header
assert 'href="/#advantages"' in footer and 'href="/#process"' in footer
assert 'href="tel:+79152925564"' in contacts_page
assert 'href="mailto:alex_stroy2015@mail.ru"' in contacts_page
assert 'href="https://wa.me/79152925564"' in contacts_page
assert 'href="https://max.ru/"' in contacts_page

# Write only the requested Contacts page plus the existing Reviews/nav files.
write_text("pages/contacts.php", contacts_page)
write_text(contacts_path, route_wrapper)
write_text("assets/css/contacts.css", contacts_css)
write_text("pages/reviews.php", reviews_page, create_parents=False)
write_text("includes/header.php", header, create_parents=False)
write_text("includes/footer.php", footer, create_parents=False)

report["created_files"] = ["pages/contacts.php", contacts_path, "assets/css/contacts.css"]
report["modified_existing_files"] = ["pages/reviews.php", "includes/header.php", "includes/footer.php"]
report["checks"]["navigation_replacements"] = {"header":header_changes,"footer":footer_changes}
report["checks"]["review_quote_preserved"] = expected_quote in read_text("pages/reviews.php") or expected_quote in read_text("includes/reviews-content.php")
report["checks"]["reviews_template_has_unique_canonical"] = read_text("pages/reviews.php").count(canonical_line) == 1

# Read-after-write verification and source checks.
for path in report["created_files"] + report["modified_existing_files"]:
    actual = api.read_bytes(path)
    if path == "pages/contacts.php":
        expected = contacts_page.encode("utf-8")
    elif path == contacts_path:
        expected = route_wrapper.encode("utf-8")
    elif path == "assets/css/contacts.css":
        expected = contacts_css.encode("utf-8")
    elif path == "pages/reviews.php":
        expected = reviews_page.encode("utf-8")
    elif path == "includes/header.php":
        expected = header.encode("utf-8")
    else:
        expected = footer.encode("utf-8")
    assert hashlib.sha256(actual).hexdigest() == hashlib.sha256(expected).hexdigest(), f"Read-after-write hash mismatch for {path}"

# Live-browser QA: route status, canonical/meta, exact textual testimonial, links, media, console and responsive layout.
chrome = shutil.which("chrome") or shutil.which("chrome.exe")
if not chrome:
    for candidate in [r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if Path(candidate).exists():
            chrome = candidate
            break
if not chrome:
    raise RuntimeError("Chrome executable was not found for browser QA.")

errors, request_failures, same_site_http_errors = [], [], []
page_reports = {}
checked_link_statuses = {}
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, executable_path=chrome, args=["--no-sandbox", "--disable-dev-shm-usage"])
    context = browser.new_context(viewport={"width":1440,"height":1000})
    page = context.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("requestfailed", lambda req: request_failures.append({"url":req.url,"failure":req.failure}))
    page.on("response", lambda resp: same_site_http_errors.append({"url":resp.url,"status":resp.status}) if resp.status >= 400 and urlparse(resp.url).netloc.endswith("servis-remstroi.ru") else None)

    all_links = set()
    for route in ["/", "/kontakty/", "/otzyvy/", "/video-otzyvy/"]:
        response = page.goto(SITE + route, wait_until="networkidle", timeout=90000)
        page.wait_for_timeout(250)
        assert response is not None and response.status == 200, f"{route} did not return HTTP 200."
        title = page.title()
        h1 = [x.strip() for x in page.locator("h1").all_text_contents() if x.strip()]
        canonical = page.locator('link[rel="canonical"]').get_attribute("href") if page.locator('link[rel="canonical"]').count() else None
        description = page.locator('meta[name="description"]').get_attribute("content") if page.locator('meta[name="description"]').count() else None
        page_reports[route] = {"http_status":response.status,"title":title,"h1":h1,"canonical":canonical,"description":description}
        for href in page.locator("a[href]").evaluate_all("(xs) => xs.map(a => a.href)"):
            parsed = urlparse(href)
            if parsed.netloc == "servis-remstroi.ru" and parsed.path and parsed.scheme in ("http","https"):
                all_links.add(parsed.path + (("?" + parsed.query) if parsed.query else ""))

        # Ensure the page-level stylesheet actually loaded and responsive CSS is applied.
        if route in ("/kontakty/","/otzyvy/"):
            stylesheet = "/assets/css/contacts.css" if route == "/kontakty/" else "/assets/css/reviews.css"
            style_link = page.locator(f'link[rel="stylesheet"][href="{stylesheet}"]')
            assert style_link.count() == 1, f"Expected page stylesheet was not linked on {route}."
            assert style_link.evaluate("(el) => !!el.sheet"), f"Page stylesheet failed to load on {route}."
            assert h1 == (["Контакты"] if route == "/kontakty/" else ["Отзывы"]), f"Unexpected H1 on {route}: {h1}"

        if route == "/kontakty/":
            assert canonical == SITE + "/kontakty/", "Contacts canonical URL is incorrect."
            assert "alex_stroy2015@mail.ru" in page.locator("body").inner_text()
            assert "8 (915) 292-55-64" in page.locator("body").inner_text()
            expected_hrefs = {"tel:+79152925564","mailto:alex_stroy2015@mail.ru","https://wa.me/79152925564","https://max.ru/"}
            actual_hrefs = set(page.locator(".ct-contact-card[href]").evaluate_all("(xs)=>xs.map(a=>a.getAttribute('href'))"))
            assert expected_hrefs.issubset(actual_hrefs), f"Missing or incorrect contact hrefs: {expected_hrefs - actual_hrefs}"
            assert page.locator("[data-open-callback]").count() >= 1
            assert page.locator("[data-open-contacts]").count() >= 1
            assert page.locator(".ct-related-links a[href='/otzyvy/']").count() == 1

        if route == "/otzyvy/":
            assert canonical == SITE + "/otzyvy/", "Reviews canonical URL is incorrect."
            cards = page.locator(".rv-review-card")
            assert cards.count() == 1, f"Expected exactly one real text review, found {cards.count()}."
            review_text = cards.first.inner_text()
            assert expected_quote in review_text, "The exact homepage textual review was not reproduced."
            assert "Анна и Сергей" in review_text and "Московская область" in review_text
            assert "ПРИМЕР НАПРАВЛЕНИЯ" not in cards.first.inner_text()
            assert page.locator("a[href='/kontakty/']").count() >= 1
            assert page.locator("a[href='/video-otzyvy/']").count() >= 1
            assert page.locator(".rv-directions-section .rv-direction-card").count() == 6

        # Force lazy images to load before image validation.
        page.evaluate("document.querySelectorAll('img[loading=lazy]').forEach(img => img.loading='eager')")
        page.wait_for_timeout(350)
        broken_images = page.locator("img").evaluate_all("(xs)=>xs.filter(i=>i.complete && i.naturalWidth===0).map(i=>i.currentSrc || i.src)")
        if route in ("/kontakty/","/otzyvy/"):
            assert not broken_images, f"Broken local images on {route}: {broken_images[:10]}"

        # Validate layout at common desktop/mobile breakpoints.
        for width in [1440,1024,768,390,360]:
            page.set_viewport_size({"width":width,"height":900})
            page.wait_for_timeout(80)
            dimensions = page.evaluate("() => ({width:document.documentElement.clientWidth,scrollWidth:document.documentElement.scrollWidth})")
            assert dimensions["scrollWidth"] <= dimensions["width"], f"Horizontal overflow on {route} at {width}px: {dimensions}"
        page_reports[route]["broken_images"] = broken_images

    # Test every unique same-site page URL linked from the four routes above.
    for path in sorted(all_links):
        if path.startswith("/submit-application.php"):
            # Never submit the live form; this endpoint's GET is expected to return 405.
            continue
        if path.startswith("/#") or path == "/":
            request_path = "/"
        else:
            request_path = path.split("#",1)[0]
        if not request_path:
            request_path = "/"
        if request_path in checked_link_statuses:
            continue
        result = context.request.get(SITE + request_path, timeout=25000)
        checked_link_statuses[request_path] = result.status
        assert result.status < 400, f"Broken internal link {request_path}: HTTP {result.status}"

    # Fragment links that target the homepage must refer to an existing homepage id.
    page.goto(SITE + "/", wait_until="domcontentloaded", timeout=60000)
    home_ids = set(page.locator("[id]").evaluate_all("(xs)=>xs.map(x=>x.id)"))
    expected_home_ids = {"advantages","process","contacts","top"}
    assert expected_home_ids.issubset(home_ids), "One or more global navigation anchor targets are absent from the homepage."
    browser.close()

# Check no homepage-only hash links remain in the shared header/footer.
header_after = read_text("includes/header.php")
footer_after = read_text("includes/footer.php")
for content, label in [(header_after,"header"),(footer_after,"footer")]:
    for bad in ['href="#advantages"','href="#process"','href="#contacts"']:
        assert bad not in content, f"Broken shared {label} anchor remains: {bad}"
    assert 'href="/kontakty/"' in content, f"Contacts link is missing from shared {label}."

assert not errors, f"JavaScript errors detected: {errors[:10]}"
assert not request_failures, f"Failed browser requests detected: {request_failures[:10]}"
assert not same_site_http_errors, f"Same-site HTTP errors detected: {same_site_http_errors[:10]}"

report["checks"]["live_pages"] = page_reports
report["checks"]["internal_link_count"] = len(checked_link_statuses)
report["checks"]["internal_links"] = checked_link_statuses
report["checks"]["browser_errors"] = errors
report["checks"]["request_failures"] = request_failures
report["checks"]["same_site_http_errors"] = same_site_http_errors
report["checks"]["responsive_widths"] = [1440,1024,768,390,360]
report["checks"]["reviews_page_contains_all_homepage_text_reviews"] = {
    "homepage_real_text_review_count":1,
    "reviews_page_real_text_review_count":1,
    "exact_quote_match":True,
    "service_direction_cards_separate_from_testimonials":True
}
report["status"] = "success"
(artifacts / "contacts-reviews-deployment-and-link-qa.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("CONTACTS_AND_TEXT_REVIEWS_PUBLISHED=SUCCESS")
print(json.dumps({
    "status":report["status"],
    "created_files":report["created_files"],
    "modified_existing_files":report["modified_existing_files"],
    "routes":page_reports,
    "internal_link_count":len(checked_link_statuses),
    "responsive_widths":report["checks"]["responsive_widths"],
    "genuine_text_review_count":1,
    "broken_internal_links":[],
    "same_site_http_errors":[],
    "database_modified":False,
    "form_handler_modified":False
},ensure_ascii=False,indent=2))
