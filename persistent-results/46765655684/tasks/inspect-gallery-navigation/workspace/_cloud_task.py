from __future__ import annotations
import json, os, sys, re
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api = SiteFilesApiClient.from_environment()

def read(path: str) -> str:
    return api.read_bytes(path).decode("utf-8", errors="replace")

def contexts(path: str, needles: list[str], radius: int = 900) -> dict[str, list[str]]:
    text = read(path)
    lower = text.lower()
    result = {}
    seen = set()
    for needle in needles:
        pos = 0
        spans = []
        while True:
            i = lower.find(needle.lower(), pos)
            if i < 0:
                break
            a, b = max(0, i-radius), min(len(text), i+radius)
            key = (a,b)
            if key not in seen:
                spans.append(text[a:b])
                seen.add(key)
            pos = i + len(needle)
            if len(spans) >= 10:
                break
        if spans:
            result[needle] = spans
    return result

result = {"status":"failed","files":{},"credentials_emitted":False,"site_files_modified":False,"database_modified":False}
try:
    result["files"]["page_gallery_sections"] = contexts(
        "pages/service-zalivka-fundamentov.php",
        ["$galleryImagePaths", "$gallery =", "gallery-grid", "lightbox", "gallery-modal", "gallery-track", "gallery-pagination", "showModal", "addEventListener('keydown", "touchstart", "pointerdown", "gallery-item", "about-section"],
        1100
    )
    result["files"]["page_end_and_shared_includes"] = contexts(
        "pages/service-zalivka-fundamentov.php",
        ["include APP_ROOT", "require APP_ROOT", "include_once", "pageStylesheet", "gallery"],
        700
    )
    result["files"]["css_gallery_rules"] = contexts(
        "assets/css/service-zalivka-fundamentov.css",
        [".gallery", "lightbox", "gallery-grid", "gallery-modal", "gallery-image", "gallery-prev", "gallery-next", "@media"],
        650
    )
    result["files"]["service_catalog"] = read("includes/service-catalog.php")
    header = read("includes/header.php")
    footer = read("includes/footer.php")
    result["files"]["navigation_excerpt"] = {
        "header_our_works_occurrences": [m.start() for m in re.finditer("Наши работы|#about", header, re.I)],
        "header_our_works_contexts": contexts("includes/header.php", ["Наши работы", "#about", "service-catalog.php"], 600),
        "footer_about_contexts": contexts("includes/footer.php", ["О компании", "Наши услуги", "#about"], 600),
    }
    result["status"] = "success"
except Exception:
    result["error"] = "Could not extract gallery and navigation patterns; raw details suppressed."

out=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)
(out/"page-gallery-navigation-patterns.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print("GALLERY_AND_NAV_INSPECTION="+result["status"].upper())
print(json.dumps({
    "status":result["status"],
    "page_gallery_keywords":list(result.get("files",{}).get("page_gallery_sections",{})),
    "css_gallery_keywords":list(result.get("files",{}).get("css_gallery_rules",{})),
    "service_catalog_excerpt":result.get("files",{}).get("service_catalog","")[:5000],
    "navigation_excerpt":result.get("files",{}).get("navigation_excerpt",{}),
    "credentials_emitted":False,"site_files_modified":False,"database_modified":False
},ensure_ascii=False,indent=2))
if result["status"] != "success": raise SystemExit(1)
