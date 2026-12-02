from __future__ import annotations
import os, sys, json, hashlib, re, time
from pathlib import Path
from xml.etree import ElementTree as ET
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

SITE = "https://servis-remstroi.ru"
ROUTES = ["/","/kontakty/","/nashi-raboty/","/otzyvy/","/privacy/","/uslugi/","/uslugi/fundamentnye-raboty/","/uslugi/fundamentnye-raboty/gidroizolyatsiya-fundamenta/","/uslugi/fundamentnye-raboty/lentochnye-fundamenty/","/uslugi/fundamentnye-raboty/monolitnye-osnovaniya/","/uslugi/fundamentnye-raboty/otmostka-vokrug-doma/","/uslugi/fundamentnye-raboty/remont-staryh-fundamentov/","/uslugi/fundamentnye-raboty/usilenie-i-ukreplenie/","/uslugi/fundamentnye-raboty/uteplenie-tsokolya/","/uslugi/fundamentnye-raboty/zalivka-fundamentov/","/uslugi/krovelnye-raboty/","/uslugi/krovelnye-raboty/metallocherepitsa-i-profnastil/","/uslugi/krovelnye-raboty/montazh-krovli-s-nulya/","/uslugi/krovelnye-raboty/montazh-myagkoy-krovli/","/uslugi/krovelnye-raboty/polnaya-zamena-krovli/","/uslugi/krovelnye-raboty/remont-protechek/","/uslugi/krovelnye-raboty/remont-stropilnoy-sistemy/","/uslugi/krovelnye-raboty/uteplenie-i-gidroizolyatsiya-kryshi/","/uslugi/krovelnye-raboty/vodostoki-i-krovelnye-elementy/","/uslugi/naruzhnaya-otdelka/","/uslugi/naruzhnaya-otdelka/kompleksnaya-otdelka-fasada/","/uslugi/naruzhnaya-otdelka/obnovlenie-vneshnego-vida-doma/","/uslugi/naruzhnaya-otdelka/obshivka-saydingom/","/uslugi/naruzhnaya-otdelka/otdelka-blok-hausom-i-derevom/","/uslugi/naruzhnaya-otdelka/otdelka-tsokolya/","/uslugi/naruzhnaya-otdelka/pokraska-i-zaschita-dereva/","/uslugi/naruzhnaya-otdelka/remont-i-vosstanovlenie-fasada/","/uslugi/naruzhnaya-otdelka/uteplenie-fasada/","/uslugi/pristroiki-i-dop-raboty/","/uslugi/pristroiki-i-dop-raboty/betonnye-raboty/","/uslugi/pristroiki-i-dop-raboty/naruzhnye-lestnitsy/","/uslugi/pristroiki-i-dop-raboty/navesy/","/uslugi/pristroiki-i-dop-raboty/podgotovka-osnovaniya/","/uslugi/pristroiki-i-dop-raboty/remont-kryltsa-i-vhodnoy-gruppy/","/uslugi/pristroiki-i-dop-raboty/stroitelstvo-pristroek/","/uslugi/pristroiki-i-dop-raboty/terrasy-i-verandy/","/uslugi/remont-i-rekonstrukciya/","/uslugi/remont-i-rekonstrukciya/kapitalnyy-remont/","/uslugi/remont-i-rekonstrukciya/kompleksnyy-remont-domov/","/uslugi/remont-i-rekonstrukciya/rekonstruktsiya-zdaniy/","/uslugi/remont-i-rekonstrukciya/remont-derevyannyh-domov/","/uslugi/remont-i-rekonstrukciya/remont-otdelnyh-pomescheniy/","/uslugi/remont-i-rekonstrukciya/remont-pristroek/","/uslugi/remont-i-rekonstrukciya/vosstanovlenie-konstruktsiy/","/uslugi/remont-i-rekonstrukciya/zamena-povrezhdyonnyh-elementov/","/uslugi/vnutrennyaya-otdelka/","/uslugi/vnutrennyaya-otdelka/chernovaya-i-chistovaya-otdelka/","/uslugi/vnutrennyaya-otdelka/montazh-gipsokartona/","/uslugi/vnutrennyaya-otdelka/otdelka-panelyami-i-derevom/","/uslugi/vnutrennyaya-otdelka/otdelka-potolkov/","/uslugi/vnutrennyaya-otdelka/pokraska-sten-i-potolkov/","/uslugi/vnutrennyaya-otdelka/shtukaturka-i-shpaklyovka/","/uslugi/vnutrennyaya-otdelka/ukladka-laminata-i-napolnyh-pokrytiy/","/uslugi/vnutrennyaya-otdelka/ukladka-plitki/","/video-otzyvy/"]
EXPECTED_REVIEW = "«Отличная команда! Ремонтировали наш деревянный дом — результат превзошёл ожидания. Быстро, качественно, красиво!»"
ART = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
ART.mkdir(parents=True, exist_ok=True)

api = SiteFilesApiClient.from_environment()
report = {
    "status": "started",
    "read_only_checks": True,
    "database_modified": False,
    "database_accessed": False,
    "credentials_emitted": False,
    "site_files_modified": False,
    "routes_expected": len(ROUTES),
    "routes_checked": 0,
    "http_errors": [],
    "created_files": [],
    "preexisting_files_preserved": [],
}

# Confirm the same published text review still exists on the homepage and in the reviews data.
home = api.read_bytes("pages/home.php").decode("utf-8-sig", errors="replace")
review_data = api.read_bytes("includes/reviews-content.php").decode("utf-8-sig", errors="replace")
assert home.count(EXPECTED_REVIEW) == 1, "The homepage text review is no longer present exactly once."
assert review_data.count(EXPECTED_REVIEW) == 1, "The shared reviews data must contain the exact homepage review once."
report["text_review"] = {
    "author": "Анна и Сергей",
    "place": "Московская область",
    "exact_text_matches_homepage": True,
    "homepage_occurrences": 1,
    "reviews_data_occurrences": 1,
    "review_count": 1,
}

# Read-only verify the 60 same-site URLs that were previously checked by browser QA.
http_statuses = {}
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    for route in ROUTES:
        try:
            response = context.request.get(SITE + route, timeout=30000)
            status = response.status
        except Exception as exc:
            status = None
            report["http_errors"].append({"route": route, "error": type(exc).__name__})
        http_statuses[route] = status
        if status != 200:
            report["http_errors"].append({"route": route, "status": status})
    browser.close()
report["routes_checked"] = len(http_statuses)
report["route_statuses"] = http_statuses
assert not report["http_errors"], "At least one URL failed; no SEO files will be written."

# Detect existing root files. Never overwrite an existing robots.txt or sitemap.xml.
target_paths = ["sitemap.xml", "robots.txt"]
existing = {}
for path in target_paths:
    try:
        meta = api.stat(path)
        existing[path] = True
        report["preexisting_files_preserved"].append({
            "path": path,
            "size": meta.get("size"),
            "sha256": api.hash(path).get("sha256"),
        })
    except Exception as exc:
        # Only treat the Site Handler's explicit not-found response as absence.
        from site_handler import SiteFileNotFoundError
        if isinstance(exc, SiteFileNotFoundError):
            existing[path] = False
        else:
            raise

# Build a standards-compliant sitemap using only the verified, working canonical site paths.
# These paths were all checked above; no form endpoints or query URLs are included.
ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
ET.register_namespace("", ns)
urlset = ET.Element(f"{{{ns}}}urlset")
for route in ROUTES:
    url = SITE + route
    node = ET.SubElement(urlset, f"{{{ns}}}url")
    ET.SubElement(node, f"{{{ns}}}loc").text = url
sitemap_bytes = ET.tostring(urlset, encoding="utf-8", xml_declaration=True)
# Parse our own output before any write.
parsed = ET.fromstring(sitemap_bytes)
locs = [x.text for x in parsed.findall(f"{{{ns}}}url/{{{ns}}}loc")]
assert len(locs) == len(set(locs)) == len(ROUTES), "Sitemap loc values must be unique and complete."

robots_text = (
    "User-agent: *\n"
    "Allow: /\n"
    "\n"
    "Sitemap: https://servis-remstroi.ru/sitemap.xml\n"
)
robots_bytes = robots_text.encode("utf-8")

# Only create missing files. If either exists already, leave it byte-for-byte unchanged.
to_create = []
if not existing["sitemap.xml"]:
    to_create.append(("sitemap.xml", sitemap_bytes))
if not existing["robots.txt"]:
    to_create.append(("robots.txt", robots_bytes))
report["missing_before_write"] = [p for p in target_paths if not existing[p]]

created_this_task = []
try:
    for path, content in to_create:
        if len(content) > 1024 * 1024:
            raise RuntimeError(f"Unexpectedly large root SEO file: {path}")
        result = api.write_bytes(path, content, create_parents=False)
        created_this_task.append(path)
        report["created_files"].append({
            "path": path,
            "bytes": len(content),
            "sha256": hashlib.sha256(content).hexdigest(),
            "handler_result": result,
        })
    # Re-read and compare exact bytes and hash for every newly created file.
    for path, content in to_create:
        actual = api.read_bytes(path)
        assert actual == content, f"Post-write content mismatch: {path}"
        assert api.hash(path).get("sha256") == hashlib.sha256(content).hexdigest(), f"Post-write SHA mismatch: {path}"
    report["site_files_modified"] = bool(created_this_task)
except Exception:
    # Roll back only files created during this exact task; never delete pre-existing files.
    for path in reversed(created_this_task):
        try:
            api.delete(path)
        except Exception:
            pass
    raise

# Browser verify final public response and XML/robots semantics.
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
    context = browser.new_context()
    sitemap_response = context.request.get(SITE + "/sitemap.xml", timeout=30000)
    robots_response = context.request.get(SITE + "/robots.txt", timeout=30000)
    assert sitemap_response.status == 200, f"sitemap.xml returned HTTP {sitemap_response.status}"
    assert robots_response.status == 200, f"robots.txt returned HTTP {robots_response.status}"
    sitemap_text = sitemap_response.text()
    final_xml = ET.fromstring(sitemap_text.encode("utf-8"))
    final_locs = [x.text for x in final_xml.findall(f"{{{ns}}}url/{{{ns}}}loc")]
    assert len(final_locs) == len(ROUTES)
    assert set(final_locs) == {SITE + r for r in ROUTES}
    robots_final = robots_response.text()
    assert "Sitemap: https://servis-remstroi.ru/sitemap.xml" in robots_final
    browser.close()

report["final_checks"] = {
    "sitemap_http": sitemap_response.status,
    "robots_http": robots_response.status,
    "sitemap_url_count": len(final_locs),
    "sitemap_urls_unique": len(final_locs) == len(set(final_locs)),
    "robots_has_sitemap_directive": True,
    "database_modified": False,
    "credentials_emitted": False,
}
report["status"] = "success"
(ART / "sitemap-robots-verification.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("SITEMAP_ROBOTS_TASK=SUCCESS")
print(json.dumps(report, ensure_ascii=False, indent=2))
