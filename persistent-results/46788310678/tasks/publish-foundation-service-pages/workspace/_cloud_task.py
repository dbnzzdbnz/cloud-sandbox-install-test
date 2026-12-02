
from pathlib import Path
from io import BytesIO
import os, sys, json, hashlib, shutil, subprocess, traceback
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

api = SiteFilesApiClient.from_environment()
workspace = Path(os.environ["CLOUD_TASK_WORKSPACE"])
artifacts = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
artifacts.mkdir(parents=True, exist_ok=True)

index_specs = json.loads("[{\"path\":\"uslugi/fundamentnye-raboty/lentochnye-fundamenty/index.php\",\"content\":\"<?php\\ndeclare(strict_types=1);\\nrequire_once dirname(__DIR__, 3) . '/includes/bootstrap.php';\\n$servicePageType = 'service';\\n$serviceCategorySlug = 'fundamentnye-raboty';\\n$serviceSlug = 'lentochnye-fundamenty';\\nrequire dirname(__DIR__) . '/foundation-service-template.php';\\n\"},{\"path\":\"uslugi/fundamentnye-raboty/monolitnye-osnovaniya/index.php\",\"content\":\"<?php\\ndeclare(strict_types=1);\\nrequire_once dirname(__DIR__, 3) . '/includes/bootstrap.php';\\n$servicePageType = 'service';\\n$serviceCategorySlug = 'fundamentnye-raboty';\\n$serviceSlug = 'monolitnye-osnovaniya';\\nrequire dirname(__DIR__) . '/foundation-service-template.php';\\n\"},{\"path\":\"uslugi/fundamentnye-raboty/remont-staryh-fundamentov/index.php\",\"content\":\"<?php\\ndeclare(strict_types=1);\\nrequire_once dirname(__DIR__, 3) . '/includes/bootstrap.php';\\n$servicePageType = 'service';\\n$serviceCategorySlug = 'fundamentnye-raboty';\\n$serviceSlug = 'remont-staryh-fundamentov';\\nrequire dirname(__DIR__) . '/foundation-service-template.php';\\n\"},{\"path\":\"uslugi/fundamentnye-raboty/usilenie-i-ukreplenie/index.php\",\"content\":\"<?php\\ndeclare(strict_types=1);\\nrequire_once dirname(__DIR__, 3) . '/includes/bootstrap.php';\\n$servicePageType = 'service';\\n$serviceCategorySlug = 'fundamentnye-raboty';\\n$serviceSlug = 'usilenie-i-ukreplenie';\\nrequire dirname(__DIR__) . '/foundation-service-template.php';\\n\"},{\"path\":\"uslugi/fundamentnye-raboty/gidroizolyatsiya-fundamenta/index.php\",\"content\":\"<?php\\ndeclare(strict_types=1);\\nrequire_once dirname(__DIR__, 3) . '/includes/bootstrap.php';\\n$servicePageType = 'service';\\n$serviceCategorySlug = 'fundamentnye-raboty';\\n$serviceSlug = 'gidroizolyatsiya-fundamenta';\\nrequire dirname(__DIR__) . '/foundation-service-template.php';\\n\"},{\"path\":\"uslugi/fundamentnye-raboty/uteplenie-tsokolya/index.php\",\"content\":\"<?php\\ndeclare(strict_types=1);\\nrequire_once dirname(__DIR__, 3) . '/includes/bootstrap.php';\\n$servicePageType = 'service';\\n$serviceCategorySlug = 'fundamentnye-raboty';\\n$serviceSlug = 'uteplenie-tsokolya';\\nrequire dirname(__DIR__) . '/foundation-service-template.php';\\n\"},{\"path\":\"uslugi/fundamentnye-raboty/otmostka-vokrug-doma/index.php\",\"content\":\"<?php\\ndeclare(strict_types=1);\\nrequire_once dirname(__DIR__, 3) . '/includes/bootstrap.php';\\n$servicePageType = 'service';\\n$serviceCategorySlug = 'fundamentnye-raboty';\\n$serviceSlug = 'otmostka-vokrug-doma';\\nrequire dirname(__DIR__) . '/foundation-service-template.php';\\n\"}]")
for spec in index_specs:
    spec["slug"] = Path(spec["path"]).parent.name
template_text = (workspace / "input/foundation-service-template.php").read_text(encoding="utf-8")
data_text = (workspace / "input/foundation-services-data.php").read_text(encoding="utf-8")
service_dir = "uslugi/fundamentnye-raboty"
new_files = [
    service_dir + "/foundation-service-template.php",
    service_dir + "/foundation-services-data.php",
]
image_sources = {
    "strip-finished.webp": "assets/images/fundament/zalivka-gallery/strip_finished.jpg",
    "slab-rebar.webp": "assets/images/fundament/zalivka-gallery/slab_rebar.jpg",
    "foundation-formwork.webp": "assets/images/fundament/zalivka-gallery/foundation_formwork.jpg",
    "fresh-belt.webp": "assets/images/fundament/zalivka-gallery/fresh_belt.png",
    "slab-poured.webp": "assets/images/fundament/zalivka-gallery/slab_poured.png",
    "worker-rebar.webp": "assets/images/fundament/zalivka-gallery/worker_rebar.png",
    "slab-edge.webp": "assets/images/fundament/zalivka-gallery/slab_edge.png",
    "insulated-strip.webp": "assets/images/fundament/zalivka-gallery/insulated_strip.png",
}
image_dir = "assets/images/fundament/foundation-pages"
parent_items = api.list_dir("assets/images/fundament", limit=200).get("items", [])
if not any(item.get("name") == "foundation-pages" and item.get("type") == "directory" for item in parent_items):
    api.mkdir(image_dir, parents=True)
try:
    from PIL import Image, ImageOps
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "pillow"], check=True)
    from PIL import Image, ImageOps

# Read-only preflight and source backups before any publication.
route_backups = {}
for spec in index_specs:
    path = spec["path"]
    original = api.read_bytes(path)
    text = original.decode("utf-8-sig")
    slug = spec["slug"]
    expected = "$serviceSlug = '" + slug + "';"
    if expected not in text or "service-placeholder.php" not in text:
        raise RuntimeError("Unexpected route wrapper content; refusing to overwrite: " + path)
    remote_hash = api.hash(path).get("sha256")
    local_hash = hashlib.sha256(original).hexdigest()
    if remote_hash and remote_hash != local_hash:
        raise RuntimeError("Route wrapper changed during preflight: " + path)
    route_backups[path] = original
    backup_path = artifacts / "pre-change-backup" / path
    backup_path.parent.mkdir(parents=True, exist_ok=True)
    backup_path.write_bytes(original)

for path in new_files:
    if api.exists(path):
        raise RuntimeError("Refusing to overwrite an unexpected existing file: " + path)

# Prepare optimized local WebP assets and verify source files before upload.
prepared_images = {}
image_report = []
for filename, source_path in image_sources.items():
    source_bytes = api.read_bytes(source_path)
    with Image.open(BytesIO(source_bytes)) as source_image:
        image = ImageOps.exif_transpose(source_image).convert("RGB")
        image.thumbnail((1440, 1440), Image.Resampling.LANCZOS)
        buffer = BytesIO()
        image.save(buffer, format="WEBP", quality=82, method=6)
        payload = buffer.getvalue()
        width, height = image.size
    target = image_dir + "/" + filename
    if api.exists(target):
        raise RuntimeError("Refusing to overwrite existing image asset: " + target)
    prepared_images[target] = payload
    image_report.append({
        "source": source_path, "target": target, "width": width, "height": height,
        "source_bytes": len(source_bytes), "webp_bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest()
    })

# Replace only the existing page-placeholder include in the seven known service wrappers.
updated_wrappers = {}
for path, original in route_backups.items():
    text = original.decode("utf-8-sig")
    updated = text.replace(
        "require APP_ROOT . '/pages/service-placeholder.php';",
        "require dirname(__DIR__) . '/foundation-service-template.php';"
    )
    if updated == text or "service-placeholder.php" in updated:
        raise RuntimeError("Could not safely update the expected placeholder include in " + path)
    updated_wrappers[path] = updated.encode("utf-8")

# The actual upload phase. Any failure rolls back only files created/changed by this task.
created = []
changed_wrappers = []
try:
    for target, payload in prepared_images.items():
        local_file = workspace / ("prepared-" + Path(target).name)
        local_file.write_bytes(payload)
        api.upload_file(target, local_file, overwrite=False, create_parents=True)
        created.append(target)
        verify = api.hash(target).get("sha256")
        if verify and verify != hashlib.sha256(payload).hexdigest():
            raise RuntimeError("WebP SHA-256 verification failed: " + target)

    api.write_bytes(new_files[1], data_text.encode("utf-8"), create_parents=True)
    created.append(new_files[1])
    if api.read_bytes(new_files[1]) != data_text.encode("utf-8"):
        raise RuntimeError("Service content data file failed read-back verification.")

    api.write_bytes(new_files[0], template_text.encode("utf-8"), create_parents=True)
    created.append(new_files[0])
    if api.read_bytes(new_files[0]) != template_text.encode("utf-8"):
        raise RuntimeError("Shared page template failed read-back verification.")

    for path, updated in updated_wrappers.items():
        current_hash = api.hash(path).get("sha256")
        old_hash = hashlib.sha256(route_backups[path]).hexdigest()
        if current_hash and current_hash != old_hash:
            raise RuntimeError("Route wrapper changed just before write; refusing overwrite: " + path)
        api.write_bytes(path, updated, create_parents=False)
        changed_wrappers.append(path)
        if api.read_bytes(path) != updated:
            raise RuntimeError("Route wrapper failed read-back verification: " + path)

    # Browser QA for all seven desktop and mobile pages.
    from playwright.sync_api import sync_playwright
    base = "https://servis-remstroi.ru"
    qa = []
    browser_errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome", headless=True)
        try:
            context = browser.new_context(viewport={"width": 1440, "height": 1000})
            for spec in index_specs:
                slug = spec["slug"]
                url = base + "/" + spec["path"].replace("/index.php", "/")
                page = context.new_page()
                page_errors = []
                image_responses = []
                page.on("response", lambda response, arr=image_responses: arr.append({"url": response.url, "status": response.status}) if "/foundation-pages/" in response.url else None)
                page.on("pageerror", lambda exc, arr=page_errors: arr.append(str(exc)))
                response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
                page.wait_for_selector("main.sf-page", timeout=20000)
                page.evaluate("""async () => { const images = Array.from(document.querySelectorAll('main img')); for (const image of images) { image.loading = 'eager'; image.scrollIntoView({block:'center'}); if (!image.complete) { await new Promise(resolve => { image.addEventListener('load', resolve, {once:true}); image.addEventListener('error', resolve, {once:true}); setTimeout(resolve, 20000); }); } } window.scrollTo(0,0); }""")
                desktop = page.evaluate("""() => ({
                  title: document.title,
                  h1: Array.from(document.querySelectorAll('h1')).map(x=>x.innerText.trim()),
                  h2: document.querySelectorAll('main h2').length,
                  faqs: document.querySelectorAll('.sf-faq-item').length,
                  images: Array.from(document.images).filter(x=>x.closest('main')).map(x=>({src:x.getAttribute('src'),ok:x.complete&&x.naturalWidth>0,width:x.naturalWidth,alt:x.alt})),
                  formCategory: document.querySelector('form [name="service_category"]')?.value || null,
                  formSlug: document.querySelector('form [name="service_slug"]')?.value || null,
                  formType: document.querySelector('form [name="form_type"]')?.value || null,
                  canonical: document.querySelector('link[rel="canonical"]')?.href || null,
                  description: document.querySelector('meta[name="description"]')?.content || null,
                  sections: document.querySelectorAll('main.sf-page section').length
                })""")
                if response is None or response.status != 200:
                    raise RuntimeError(f"{slug}: HTTP status {getattr(response,'status',None)}")
                if len(desktop["h1"]) != 1 or not desktop["h1"][0].strip():
                    raise RuntimeError(f"{slug}: expected one non-empty H1, got {desktop['h1']}")
                if desktop["formCategory"] != "fundamentnye-raboty" or desktop["formSlug"] != slug or desktop["formType"] != "service":
                    raise RuntimeError(f"{slug}: service form metadata incorrect: {desktop['formCategory']}/{desktop['formSlug']}/{desktop['formType']}")
                if len(desktop["images"]) < 2 or any(not item["ok"] for item in desktop["images"]) or any(item["status"] != 200 for item in image_responses):
                    raise RuntimeError(f"{slug}: not all page images loaded: {desktop['images']}")
                if desktop["faqs"] < 6 or desktop["h2"] < 8 or desktop["sections"] < 8:
                    raise RuntimeError(f"{slug}: content sections/FAQ are incomplete: {desktop}")
                if not desktop["canonical"] or not desktop["description"]:
                    raise RuntimeError(f"{slug}: SEO meta tags missing.")
                if page_errors:
                    raise RuntimeError(f"{slug}: JavaScript errors: {page_errors}")

                # Responsive viewport and overflow check.
                page.set_viewport_size({"width":390,"height":844})
                page.wait_for_timeout(200)
                mobile = page.evaluate("() => ({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,images:document.querySelectorAll('main img').length})")
                if mobile["scrollWidth"] > mobile["width"] + 2:
                    raise RuntimeError(f"{slug}: mobile horizontal overflow: {mobile}")
                if slug == "lentochnye-fundamenty":
                    page.screenshot(path=str(artifacts / "foundation-services-desktop.png"), full_page=True)
                    page.set_viewport_size({"width":390,"height":844})
                    page.screenshot(path=str(artifacts / "foundation-services-mobile.png"), full_page=True)
                qa.append({
                    "slug":slug,"url":url,"http_status":response.status,
                    "title":desktop["title"],"h1":desktop["h1"][0],"h2_count":desktop["h2"],
                    "section_count":desktop["sections"],"faq_count":desktop["faqs"],
                    "image_count":len(desktop["images"]),"images_loaded":sum(1 for x in desktop["images"] if x["ok"]),
                    "form_slug":desktop["formSlug"],"canonical":desktop["canonical"],
                    "image_responses":image_responses,"mobile_scroll_width":mobile["scrollWidth"],"mobile_width":mobile["width"],
                    "js_errors":page_errors
                })
                page.close()
            context.close()
        finally:
            browser.close()

    report = {
        "status":"success","service_pages":len(qa),"pages":qa,
        "images":image_report,"new_files":new_files + list(prepared_images.keys()),
        "protected_paths_modified":[],"database_modified":False,
        "original_route_wrappers_backed_up":len(route_backups),
        "images_total_source_bytes":sum(x["source_bytes"] for x in image_report),
        "images_total_webp_bytes":sum(x["webp_bytes"] for x in image_report)
    }
    (artifacts / "foundation-services-deployment-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("FOUNDATION_SERVICES_DEPLOYMENT=SUCCESS")
    print(json.dumps(report,ensure_ascii=False,indent=2))
except Exception:
    # Roll back only paths this task wrote; originals are preserved in artifacts.
    rollback_errors=[]
    for path in reversed(changed_wrappers):
        try:
            api.write_bytes(path, route_backups[path], create_parents=False)
        except Exception as rollback_exc:
            rollback_errors.append(path + ": " + type(rollback_exc).__name__)
    for path in reversed(created):
        try:
            api.delete(path)
        except Exception as rollback_exc:
            rollback_errors.append(path + ": " + type(rollback_exc).__name__)
    (artifacts / "foundation-services-rollback.json").write_text(
        json.dumps({"rollback_errors":rollback_errors,"wrappers_restored":changed_wrappers,"created_files_removed":created},ensure_ascii=False,indent=2),
        encoding="utf-8"
    )
    raise
