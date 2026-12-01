from __future__ import annotations

import asyncio
import hashlib
import io
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

SITE = "https://servis-remstroi.ru"
SOURCE_DIR = "001"
DEST_DIR = "assets/images/portfolio/our-works"
ZIP_REMOTE = "assets/images/portfolio/our-works-import.zip"
PER_PAGE = 30

artifacts = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
workspace = Path(os.environ["CLOUD_TASK_WORKSPACE"])
artifacts.mkdir(parents=True, exist_ok=True)
workspace.mkdir(parents=True, exist_ok=True)

report: dict[str, Any] = {
    "status": "started",
    "site": SITE,
    "operation": "create paginated portfolio gallery and convert photographs to WebP",
    "source_directory": "/001/",
    "destination_directory": "/" + DEST_DIR + "/",
    "page_url": SITE + "/nashi-raboty/",
    "page_size": PER_PAGE,
    "credentials_emitted": False,
    "site_files_modified": False,
    "database_modified": False,
    "videos_touched": False,
    "original_photos_modified": False,
    "phases": {},
}

def save_report() -> None:
    (artifacts / "deployment-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

def write_artifact_text(name: str, content: str) -> None:
    path = artifacts / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

try:
    try:
        from PIL import Image, ImageOps
    except ImportError:
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "Pillow"],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=300,
        )
        from PIL import Image, ImageOps
    from PIL import Image as PILImage
except Exception:
    report["status"] = "stopped"
    report["error"] = "Pillow/WebP encoder could not be prepared; no website files have been changed."
    save_report()
    raise SystemExit(1)

try:
    api = SiteFilesApiClient.from_environment()
    api.handler_capabilities()
    ping = api.ping()
    if not isinstance(ping, dict):
        raise RuntimeError("Site Handler ping did not return a valid response.")
    caps = api.capabilities(refresh=True)
    features = caps.get("features", {}) if isinstance(caps, dict) else {}
    required = ("resumable_upload", "zip_list_test_extract", "recursive_inventory")
    missing = [feature for feature in required if not isinstance(features, dict) or features.get(feature) is not True]
    if missing:
        raise RuntimeError("The live handler does not advertise all required upload/archive/inventory capabilities.")

    # Confirm this task is still connected to the expected domain without printing the secret.
    # Site Handler derives the destination host from its per-site key.
    report["phases"]["handler"] = {"status": "success", "api_reachable": True, "handler_version": None}
    nested = api.handler_capabilities().get("capabilities", {})
    handler_meta = nested.get("handler", {}) if isinstance(nested, dict) else {}
    if isinstance(handler_meta, dict):
        report["phases"]["handler"]["handler_version"] = handler_meta.get("version")

    # Guard against overwriting any pre-existing page, generated file, image directory or upload archive.
    def child_map(path: str) -> dict[str, str]:
        listing = api.list_dir(path, limit=1000, cursor=0)
        return {
            str(item.get("name")): str(item.get("type"))
            for item in listing.get("items", [])
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        }

    # Inspect only existing parent directories. The handler intentionally rejects
    # stat() on a nested path when one of its parent directories does not exist.
    root_children = child_map("")
    page_children = child_map("pages")
    include_children = child_map("includes")
    asset_children = child_map("assets")
    css_children = child_map("assets/css")
    image_children = child_map("assets/images")

    conflicts = []
    if "nashi-raboty" in root_children:
        conflicts.append("nashi-raboty")
    if "our-works.php" in page_children:
        conflicts.append("pages/our-works.php")
    if "our-works-gallery.php" in include_children:
        conflicts.append("includes/our-works-gallery.php")
    if "our-works.css" in css_children:
        conflicts.append("assets/css/our-works.css")

    if "js" in asset_children:
        if asset_children["js"] != "directory":
            conflicts.append("assets/js (not a directory)")
        elif "our-works.js" in child_map("assets/js"):
            conflicts.append("assets/js/our-works.js")

    if "portfolio" in image_children:
        if image_children["portfolio"] != "directory":
            conflicts.append("assets/images/portfolio (not a directory)")
        else:
            portfolio_children = child_map("assets/images/portfolio")
            if "our-works" in portfolio_children:
                conflicts.append(DEST_DIR)
            if "our-works-import.zip" in portfolio_children:
                conflicts.append(ZIP_REMOTE)

    if conflicts:
        raise RuntimeError("Deployment stopped because target paths already exist: " + ", ".join(conflicts))

    # Capture current shared navigation files and validate exact patch points before staging assets.
    header_path = "includes/header.php"
    footer_path = "includes/footer.php"
    header_original = api.read_bytes(header_path)
    footer_original = api.read_bytes(footer_path)
    header_text = header_original.decode("utf-8")
    footer_text = footer_original.decode("utf-8")

    old_header_link = '<a href="#about">Наши работы</a>'
    old_mega_link = '<a href="#contacts">Расскажите, что требуется сделать <b aria-hidden="true">→</b></a>'
    old_footer_link = '<a href="#about">О компании</a>'
    if header_text.count(old_header_link) != 1:
        raise RuntimeError("The expected main navigation link could not be matched exactly once.")
    if header_text.count(old_mega_link) != 1:
        raise RuntimeError("The expected services dropdown footer link could not be matched exactly once.")
    if footer_text.count(old_footer_link) != 1:
        raise RuntimeError("The expected footer navigation link could not be matched exactly once.")

    # Preserve exact rollback copies in the Actions result artifact before touching shared files.
    backup_dir = artifacts / "pre-change-backup"
    backup_dir.mkdir(parents=True, exist_ok=True)
    (backup_dir / "includes-header.php").write_bytes(header_original)
    (backup_dir / "includes-footer.php").write_bytes(footer_original)
    report["backup"] = {
        "type": "exact copies in the completed GitHub Actions artifact and persistent results branch",
        "files": [
            "pre-change-backup/includes-header.php",
            "pre-change-backup/includes-footer.php",
        ],
    }

    # Inventory all original photos; video files are counted but never read or opened.
    source_items = api.walk_all(SOURCE_DIR, limit=500, max_depth=4, max_entries=1000, include_hidden=True)
    image_extensions = {".jpg", ".jpeg", ".png"}
    video_extensions = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".mpeg", ".mpg", ".m4v", ".3gp"}
    images = []
    video_count = 0
    other_count = 0
    for item in source_items:
        if item.get("type") != "file":
            continue
        path = item.get("path")
        if not isinstance(path, str):
            continue
        ext = PurePosixPath(path).suffix.lower()
        if ext in image_extensions:
            images.append({"path": path, "size_bytes": item.get("size")})
        elif ext in video_extensions:
            video_count += 1
        else:
            other_count += 1
    images.sort(key=lambda item: item["path"].casefold())

    if len(images) != 285:
        raise RuntimeError("Expected 285 source photos in /001; current visible image count is " + str(len(images)) + ".")
    if video_count != 14:
        raise RuntimeError("The previously inventoried 14 videos have changed; stop before deployment.")
    report["source_inventory"] = {
        "visible_entries": len(source_items),
        "photos": len(images),
        "videos_counted_only": video_count,
        "other_files_ignored": other_count,
    }
    report["videos_touched"] = False
    report["original_photos_modified"] = False

    # Stage all converted assets locally first. No remote file is changed during conversion.
    zip_local = workspace / "our-works-webp-assets.zip"
    conversion_rows: list[dict[str, Any]] = []
    source_bytes_total = 0
    output_bytes_total = 0

    def webp_bytes(image, max_size: tuple[int, int], quality: int) -> tuple[bytes, tuple[int, int]]:
        working = ImageOps.exif_transpose(image)
        if working.mode not in ("RGB", "RGBA"):
            if working.mode in ("LA", "PA"):
                working = working.convert("RGBA")
            else:
                working = working.convert("RGB")
        working.thumbnail(max_size, Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        working.save(buffer, format="WEBP", quality=quality, method=6)
        return buffer.getvalue(), working.size

    with zipfile.ZipFile(zip_local, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
        for index, item in enumerate(images, start=1):
            source_path = item["path"]
            original = api.read_bytes(source_path)
            source_bytes_total += len(original)
            try:
                with Image.open(io.BytesIO(original)) as opened:
                    opened.load()
                    if opened.format not in ("JPEG", "PNG"):
                        raise RuntimeError("Unsupported image format in the selected source set.")
                    full_data, full_size = webp_bytes(opened, (1920, 1920), 84)
                    thumb_data, thumb_size = webp_bytes(opened, (640, 640), 76)
            except Exception:
                raise RuntimeError("One of the source photographs could not be decoded; no website changes have been made.") from None

            filename = f"photo-{index:03d}.webp"
            thumb_name = "thumbs/" + filename
            full_name = "full/" + filename
            archive.writestr(thumb_name, thumb_data)
            archive.writestr(full_name, full_data)
            output_bytes_total += len(thumb_data) + len(full_data)
            conversion_rows.append({
                "index": index,
                "source": source_path,
                "thumbnail": "/" + DEST_DIR + "/" + thumb_name,
                "full": "/" + DEST_DIR + "/" + full_name,
                "width": full_size[0],
                "height": full_size[1],
                "thumb_width": thumb_size[0],
                "thumb_height": thumb_size[1],
                "source_bytes": len(original),
                "thumbnail_bytes": len(thumb_data),
                "full_bytes": len(full_data),
            })

    with zipfile.ZipFile(zip_local, "r") as archive:
        bad_member = archive.testzip()
        if bad_member is not None:
            raise RuntimeError("The staged WebP archive failed its integrity test.")
        if len(archive.namelist()) != 570:
            raise RuntimeError("The staged WebP archive does not contain exactly 570 image variants.")

    write_artifact_text("conversion-manifest.json", json.dumps(conversion_rows, ensure_ascii=False, indent=2))
    report["conversion"] = {
        "status": "staged",
        "source_photos": len(images),
        "webp_files": len(conversion_rows) * 2,
        "variants": {"thumbs": 285, "full": 285},
        "source_bytes": source_bytes_total,
        "webp_bytes": output_bytes_total,
        "bytes_saved": max(0, source_bytes_total - output_bytes_total),
        "full_max_dimension": 1920,
        "thumbnail_max_dimension": 640,
        "format": "WebP",
        "full_quality": 84,
        "thumbnail_quality": 76,
        "exif_metadata_stripped": True,
    }
    report["phases"]["conversion"] = {"status": "success"}
    save_report()

    # Build the page's static PHP image manifest from the exact converted photo set.
    php_rows = []
    for row in conversion_rows:
        php_rows.append(
            "    ["
            + "'thumb' => " + repr(row["thumbnail"]) + ", "
            + "'full' => " + repr(row["full"]) + ", "
            + "'width' => " + str(row["width"]) + ", "
            + "'height' => " + str(row["height"]) + ", "
            + "'alt' => " + repr("Фотография выполненной работы №" + str(row["index"]))
            + "],"
        )
    gallery_manifest_php = "<?php\ndeclare(strict_types=1);\n\nreturn [\n" + "\n".join(php_rows) + "\n];\n"

    page_php = r'''<?php
declare(strict_types=1);

$pageMetaTitle = 'Наши работы — фотогалерея Servis-Remstroi';
$pageMetaDescription = 'Фотогалерея строительных и ремонтных работ Servis-Remstroi. Фотографии проектов, этапов строительства и выполненных работ.';
$pageStylesheet = '/assets/css/our-works.css';
$pageHeroTitle = 'Наши работы';
$pageHeroBreadcrumbs = [
    ['label' => 'Услуги', 'url' => '/uslugi/'],
    ['label' => 'Наши работы', 'url' => '/nashi-raboty/'],
];

$e = static function ($value): string {
    return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
};

$galleryImages = require APP_ROOT . '/includes/our-works-gallery.php';
$totalImages = count($galleryImages);
$perPage = 30;
$totalPages = max(1, (int) ceil($totalImages / $perPage));
$requestedPage = filter_var($_GET['page'] ?? 1, FILTER_VALIDATE_INT);
$currentPage = is_int($requestedPage) ? max(1, $requestedPage) : 1;
if ($currentPage > $totalPages) {
    http_response_code(404);
    $currentPage = $totalPages;
}
$pageOffset = ($currentPage - 1) * $perPage;
$pageImages = array_slice($galleryImages, $pageOffset, $perPage);
$firstNumber = $totalImages > 0 ? $pageOffset + 1 : 0;
$lastNumber = $pageOffset + count($pageImages);

$pageUrl = static function (int $number): string {
    return $number <= 1 ? '/nashi-raboty/' : '/nashi-raboty/?page=' . $number;
};

$galleryJson = json_encode(
    $galleryImages,
    JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT
);
if (!is_string($galleryJson)) {
    $galleryJson = '[]';
}
?>
<!doctype html>
<html lang="ru">
<?php require APP_ROOT . '/includes/head.php'; ?>
<body>
<?php require APP_ROOT . '/includes/header.php'; ?>
<main id="top" class="ow-page">
    <?php require APP_ROOT . '/includes/page-hero.php'; ?>

    <section class="ow-intro">
        <div class="wrap ow-intro-inner">
            <div>
                <span class="ow-kicker">ПОРТФОЛИО SERVIS-REMSTROI</span>
                <h1>Фотографии наших работ</h1>
                <p>Здесь собраны фотографии строительных и ремонтных работ. Открывайте изображения, чтобы рассмотреть детали, и листайте галерею в удобном темпе.</p>
            </div>
            <div class="ow-total">
                <strong><?= number_format($totalImages, 0, ',', ' ') ?></strong>
                <span>фотографий в галерее</span>
            </div>
        </div>
    </section>

    <section class="ow-gallery-section" id="our-works-gallery" aria-labelledby="ow-gallery-title">
        <div class="wrap">
            <div class="ow-section-heading">
                <div>
                    <span class="ow-kicker">ГАЛЕРЕЯ ФОТОГРАФИЙ</span>
                    <h2 id="ow-gallery-title">Наши работы</h2>
                </div>
                <p>Показаны фотографии <?= $firstNumber ?>–<?= $lastNumber ?> из <?= $totalImages ?>. На каждой странице — до <?= $perPage ?> фотографий.</p>
            </div>

            <nav class="ow-pagination" aria-label="Страницы галереи">
                <a class="ow-page-arrow<?= $currentPage <= 1 ? ' is-disabled' : '' ?>" href="<?= $e($pageUrl(max(1, $currentPage - 1))) ?>"<?= $currentPage <= 1 ? ' aria-disabled="true" tabindex="-1"' : '' ?>>← Назад</a>
                <div class="ow-page-numbers">
                    <?php for ($number = 1; $number <= $totalPages; $number++): ?>
                        <a class="ow-page-number<?= $number === $currentPage ? ' is-current' : '' ?>" href="<?= $e($pageUrl($number)) ?>"<?= $number === $currentPage ? ' aria-current="page"' : '' ?>><?= $number ?></a>
                    <?php endfor; ?>
                </div>
                <a class="ow-page-arrow<?= $currentPage >= $totalPages ? ' is-disabled' : '' ?>" href="<?= $e($pageUrl(min($totalPages, $currentPage + 1))) ?>"<?= $currentPage >= $totalPages ? ' aria-disabled="true" tabindex="-1"' : '' ?>>Вперёд →</a>
            </nav>

            <div class="ow-gallery-grid" data-ow-gallery>
                <?php foreach ($pageImages as $localIndex => $photo): ?>
                    <?php $globalIndex = $pageOffset + $localIndex; ?>
                    <button class="ow-card" type="button" data-ow-open data-index="<?= $globalIndex ?>" aria-label="Открыть фотографию №<?= $globalIndex + 1 ?>">
                        <span class="ow-card-image">
                            <img
                                src="<?= $e($photo['thumb']) ?>"
                                alt="<?= $e($photo['alt']) ?>"
                                width="<?= (int) $photo['width'] ?>"
                                height="<?= (int) $photo['height'] ?>"
                                loading="lazy"
                                decoding="async"
                            >
                            <span class="ow-card-zoom" aria-hidden="true">+</span>
                        </span>
                        <span class="ow-card-caption">Фотография №<?= $globalIndex + 1 ?></span>
                    </button>
                <?php endforeach; ?>
            </div>

            <nav class="ow-pagination ow-pagination-bottom" aria-label="Страницы галереи">
                <a class="ow-page-arrow<?= $currentPage <= 1 ? ' is-disabled' : '' ?>" href="<?= $e($pageUrl(max(1, $currentPage - 1))) ?>"<?= $currentPage <= 1 ? ' aria-disabled="true" tabindex="-1"' : '' ?>>← Назад</a>
                <div class="ow-page-numbers">
                    <?php for ($number = 1; $number <= $totalPages; $number++): ?>
                        <a class="ow-page-number<?= $number === $currentPage ? ' is-current' : '' ?>" href="<?= $e($pageUrl($number)) ?>"<?= $number === $currentPage ? ' aria-current="page"' : '' ?>><?= $number ?></a>
                    <?php endfor; ?>
                </div>
                <a class="ow-page-arrow<?= $currentPage >= $totalPages ? ' is-disabled' : '' ?>" href="<?= $e($pageUrl(min($totalPages, $currentPage + 1))) ?>"<?= $currentPage >= $totalPages ? ' aria-disabled="true" tabindex="-1"' : '' ?>>Вперёд →</a>
            </nav>
        </div>
    </section>

    <script type="application/json" id="ow-gallery-data"><?= $galleryJson ?></script>

    <dialog class="ow-lightbox" data-ow-lightbox aria-label="Просмотр фотографий">
        <div class="ow-lightbox-toolbar">
            <span class="ow-lightbox-count" data-ow-count></span>
            <button type="button" class="ow-lightbox-close" data-ow-close aria-label="Закрыть просмотр">×</button>
        </div>
        <div class="ow-lightbox-stage" data-ow-stage>
            <button type="button" class="ow-lightbox-arrow" data-ow-prev aria-label="Предыдущая фотография">‹</button>
            <img src="" alt="" data-ow-full-image draggable="false">
            <button type="button" class="ow-lightbox-arrow" data-ow-next aria-label="Следующая фотография">›</button>
        </div>
        <div class="ow-lightbox-caption" data-ow-caption></div>
        <p class="ow-lightbox-hint">Используйте стрелки на экране, клавиатуру или перетягивание фотографии</p>
    </dialog>
</main>
<?php require APP_ROOT . '/includes/footer.php'; ?>
<?php require APP_ROOT . '/includes/after-footer.php'; ?>
<script src="/assets/js/our-works.js" defer></script>
</body>
</html>
'''

    css = r'''/* Our works gallery — visual language aligned with service pages. */
.ow-page{padding-bottom:clamp(54px,7vw,100px)}
.ow-intro{padding:42px 0 34px;background:linear-gradient(135deg,#fbfaf4 0%,#f2f5e9 100%);border-bottom:1px solid #e8eadf}
.ow-intro-inner{display:flex;align-items:center;justify-content:space-between;gap:36px}
.ow-kicker{display:inline-block;margin-bottom:12px;color:#6b852d;font-size:11px;font-weight:900;letter-spacing:.16em;text-transform:uppercase}
.ow-intro h1,.ow-section-heading h2{margin:0;color:#26351b;font-family:inherit;font-weight:850;letter-spacing:-.035em;line-height:1.08}
.ow-intro h1{font-size:clamp(30px,4vw,48px)}
.ow-intro p{max-width:760px;margin:17px 0 0;color:#626957;font-size:15px;line-height:1.75}
.ow-total{display:flex;flex:0 0 auto;flex-direction:column;align-items:center;justify-content:center;min-width:160px;padding:22px 26px;border:1px solid #e2e8d5;border-radius:20px;background:#fff;box-shadow:0 12px 32px rgba(49,62,27,.06)}
.ow-total strong{color:#4e751e;font-size:38px;font-weight:900;line-height:1}
.ow-total span{margin-top:8px;color:#737966;font-size:12px;font-weight:700}
.ow-gallery-section{padding:44px 0 0}
.ow-section-heading{display:flex;align-items:flex-end;justify-content:space-between;gap:28px;margin-bottom:22px}
.ow-section-heading h2{font-size:clamp(27px,3vw,38px)}
.ow-section-heading p{max-width:430px;margin:0 0 3px;color:#707665;font-size:13px;line-height:1.65}
.ow-pagination{display:flex;align-items:center;justify-content:space-between;gap:14px;margin:0 0 22px;padding:14px 16px;border:1px solid #e9ebdf;border-radius:16px;background:#fff}
.ow-page-numbers{display:flex;flex-wrap:wrap;justify-content:center;gap:7px}
.ow-page-number,.ow-page-arrow{display:inline-flex;min-width:38px;min-height:38px;align-items:center;justify-content:center;border:1px solid #e5e9da;border-radius:11px;background:#fbfcf8;color:#526b2b;font-size:13px;font-weight:800;text-decoration:none;transition:background .18s,border-color .18s,color .18s,transform .18s}
.ow-page-number:hover,.ow-page-arrow:hover{transform:translateY(-1px);border-color:#b9cb98;background:#f0f5e7}
.ow-page-number.is-current{border-color:#52791f;background:#52791f;color:#fff}
.ow-page-arrow{padding:0 14px;white-space:nowrap}
.ow-page-arrow.is-disabled{opacity:.35;pointer-events:none}
.ow-gallery-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
.ow-card{display:block;min-width:0;padding:0;overflow:hidden;border:1px solid #e9ebdf;border-radius:17px;background:#fff;text-align:left;cursor:zoom-in;box-shadow:0 8px 22px rgba(43,54,25,.045);transition:transform .2s,box-shadow .2s,border-color .2s}
.ow-card:hover{transform:translateY(-3px);border-color:#cddab8;box-shadow:0 15px 32px rgba(43,54,25,.11)}
.ow-card:focus-visible,.ow-page-number:focus-visible,.ow-page-arrow:focus-visible,.ow-lightbox button:focus-visible{outline:3px solid #9bbd60;outline-offset:3px}
.ow-card-image{position:relative;display:block;overflow:hidden;aspect-ratio:4/3;background:#f0f1eb}
.ow-card-image img{display:block;width:100%;height:100%;object-fit:cover;transition:transform .45s}
.ow-card:hover .ow-card-image img{transform:scale(1.035)}
.ow-card-zoom{position:absolute;right:12px;bottom:12px;display:grid;width:36px;height:36px;place-items:center;border:1px solid rgba(255,255,255,.55);border-radius:50%;background:rgba(38,53,27,.78);color:#fff;font-size:25px;font-weight:300;opacity:0;transform:scale(.88);transition:opacity .2s,transform .2s}
.ow-card:hover .ow-card-zoom,.ow-card:focus-visible .ow-card-zoom{opacity:1;transform:scale(1)}
.ow-card-caption{display:block;padding:12px 15px;color:#5a624f;font-size:12px;font-weight:750}
.ow-pagination-bottom{margin:24px 0 0}
.ow-lightbox{width:min(96vw,1500px);max-width:96vw;max-height:96vh;padding:14px 18px 17px;overflow:hidden;border:1px solid rgba(255,255,255,.17);border-radius:20px;background:#11150d;color:#fff;box-shadow:0 28px 100px rgba(0,0,0,.4)}
.ow-lightbox::backdrop{background:rgba(8,12,5,.9);backdrop-filter:blur(5px)}
.ow-lightbox-toolbar{display:flex;align-items:center;justify-content:space-between;gap:18px;padding:0 0 10px;color:#e5eadc}
.ow-lightbox-count{font-size:13px;font-weight:800;letter-spacing:.04em}
.ow-lightbox-close{display:grid;width:40px;height:40px;place-items:center;border:1px solid rgba(255,255,255,.22);border-radius:50%;background:rgba(255,255,255,.08);color:#fff;font-size:28px;line-height:1;cursor:pointer}
.ow-lightbox-stage{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:220px;touch-action:pan-y;user-select:none}
.ow-lightbox-stage img{display:block;flex:1;min-width:0;width:calc(100% - 112px);max-width:calc(100% - 112px);height:min(78vh,900px);object-fit:contain;touch-action:pan-y;user-select:none;-webkit-user-drag:none}
.ow-lightbox-arrow{display:grid;flex:0 0 44px;width:44px;height:44px;place-items:center;border:1px solid rgba(255,255,255,.2);border-radius:50%;background:rgba(255,255,255,.09);color:#fff;font-size:34px;font-weight:300;line-height:1;cursor:pointer;transition:background .18s,transform .18s}
.ow-lightbox-arrow:hover{transform:scale(1.06);background:rgba(255,255,255,.18)}
.ow-lightbox-caption{min-height:20px;margin:10px 0 0;color:#e9eddf;text-align:center;font-size:13px}
.ow-lightbox-hint{margin:7px 0 0;color:#aab39c;text-align:center;font-size:11px}
@media(max-width:900px){
 .ow-gallery-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
 .ow-section-heading{align-items:flex-start;flex-direction:column}
 .ow-section-heading p{max-width:680px}
}
@media(max-width:620px){
 .ow-intro{padding:30px 0 26px}
 .ow-intro-inner{align-items:flex-start;flex-direction:column;gap:22px}
 .ow-total{min-width:0;align-items:flex-start;padding:14px 18px}
 .ow-total strong{font-size:30px}
 .ow-gallery-section{padding-top:30px}
 .ow-gallery-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
 .ow-card{border-radius:12px}
 .ow-card-caption{padding:9px 10px;font-size:11px}
 .ow-card-zoom{right:7px;bottom:7px;width:30px;height:30px;opacity:1;font-size:21px}
 .ow-pagination{flex-wrap:wrap;padding:11px 9px;gap:9px}
 .ow-page-arrow{min-width:calc(50% - 6px);min-height:36px}
 .ow-page-numbers{order:3;width:100%;gap:5px}
 .ow-page-number{min-width:32px;min-height:34px;border-radius:9px}
 .ow-lightbox{width:100vw;max-width:100vw;max-height:100vh;height:100dvh;padding:10px;border:0;border-radius:0}
 .ow-lightbox-stage{gap:5px;min-height:0;height:calc(100dvh - 135px)}
 .ow-lightbox-stage img{width:calc(100% - 76px);max-width:calc(100% - 76px);height:100%;max-height:calc(100dvh - 145px)}
 .ow-lightbox-arrow{flex-basis:34px;width:34px;height:34px;font-size:27px}
}
'''

    js = r'''(function(){
    'use strict';
    var dataNode = document.getElementById('ow-gallery-data');
    var dialog = document.querySelector('[data-ow-lightbox]');
    var grid = document.querySelector('[data-ow-gallery]');
    if (!dataNode || !dialog || !grid) return;

    var items = [];
    try { items = JSON.parse(dataNode.textContent || '[]'); } catch (error) { return; }
    if (!Array.isArray(items) || !items.length) return;

    var image = dialog.querySelector('[data-ow-full-image]');
    var count = dialog.querySelector('[data-ow-count]');
    var caption = dialog.querySelector('[data-ow-caption]');
    var previous = dialog.querySelector('[data-ow-prev]');
    var next = dialog.querySelector('[data-ow-next]');
    var close = dialog.querySelector('[data-ow-close]');
    var stage = dialog.querySelector('[data-ow-stage]');
    var currentIndex = 0;
    var pointerStart = null;

    function preload(index) {
        if (index < 0 || index >= items.length) return;
        var preloadImage = new Image();
        preloadImage.src = items[index].full;
    }

    function show(index) {
        currentIndex = (index + items.length) % items.length;
        var item = items[currentIndex];
        image.src = item.full;
        image.alt = item.alt || ('Фотография выполненной работы №' + (currentIndex + 1));
        count.textContent = String(currentIndex + 1).padStart(3, '0') + ' / ' + String(items.length).padStart(3, '0');
        caption.textContent = 'Фотография №' + (currentIndex + 1);
        preload((currentIndex + 1) % items.length);
        preload((currentIndex - 1 + items.length) % items.length);
    }

    function open(index) {
        show(index);
        if (!dialog.open) dialog.showModal();
        close.focus();
    }

    function dismiss() {
        if (dialog.open) dialog.close();
        image.removeAttribute('src');
        pointerStart = null;
    }

    grid.addEventListener('click', function(event) {
        var card = event.target.closest('[data-ow-open]');
        if (!card || !grid.contains(card)) return;
        var index = Number(card.getAttribute('data-index'));
        if (Number.isInteger(index) && index >= 0 && index < items.length) open(index);
    });

    previous.addEventListener('click', function() { show(currentIndex - 1); });
    next.addEventListener('click', function() { show(currentIndex + 1); });
    close.addEventListener('click', dismiss);

    dialog.addEventListener('click', function(event) {
        if (event.target === dialog) dismiss();
    });

    document.addEventListener('keydown', function(event) {
        if (!dialog.open) return;
        if (event.key === 'ArrowRight') {
            event.preventDefault();
            show(currentIndex + 1);
        } else if (event.key === 'ArrowLeft') {
            event.preventDefault();
            show(currentIndex - 1);
        }
    });

    stage.addEventListener('pointerdown', function(event) {
        if (event.target.closest('button')) return;
        if (event.pointerType === 'mouse' && event.button !== 0) return;
        pointerStart = {id:event.pointerId, x:event.clientX, y:event.clientY};
        try { stage.setPointerCapture(event.pointerId); } catch (error) {}
    });

    stage.addEventListener('pointerup', function(event) {
        if (!pointerStart || event.pointerId !== pointerStart.id) return;
        var dx = event.clientX - pointerStart.x;
        var dy = event.clientY - pointerStart.y;
        pointerStart = null;
        if (Math.abs(dx) >= 55 && Math.abs(dx) > Math.abs(dy) * 1.15) {
            if (dx < 0) show(currentIndex + 1);
            else show(currentIndex - 1);
        }
    });

    stage.addEventListener('pointercancel', function() { pointerStart = null; });
    stage.addEventListener('dragstart', function(event) { event.preventDefault(); });
    dialog.addEventListener('close', function() {
        pointerStart = null;
    });
})();'''

    route_index_php = r'''<?php
declare(strict_types=1);

require_once dirname(__DIR__) . '/includes/bootstrap.php';
require APP_ROOT . '/pages/our-works.php';
'''

    new_files = {
        "includes/our-works-gallery.php": gallery_manifest_php.encode("utf-8"),
        "pages/our-works.php": page_php.encode("utf-8"),
        "assets/css/our-works.css": css.encode("utf-8"),
        "assets/js/our-works.js": js.encode("utf-8"),
        "nashi-raboty/index.php": route_index_php.encode("utf-8"),
    }

    # Create the new media directory and deploy the checked WebP archive.
    if not api.exists("assets/images/portfolio"):
        api.mkdir("assets/images/portfolio", parents=True)
    api.mkdir(DEST_DIR, parents=True)
    report["phases"]["asset_directory"] = {"status": "created", "path": "/" + DEST_DIR + "/"}

    api.upload_file(ZIP_REMOTE, zip_local, overwrite=False, create_parents=True, chunk_bytes=1024 * 1024)
    zip_test = api.zip_test(ZIP_REMOTE)
    if zip_test.get("valid") is not True and zip_test.get("status") not in ("success", "valid"):
        raise RuntimeError("The uploaded WebP archive did not pass the hosting ZIP integrity test.")
    api.zip_extract(ZIP_REMOTE, DEST_DIR, overwrite=False)
    api.delete(ZIP_REMOTE)

    extracted = api.walk_all(DEST_DIR, limit=500, max_depth=4, max_entries=1000, include_hidden=True)
    extracted_files = [item for item in extracted if item.get("type") == "file"]
    extracted_paths = {item.get("path") for item in extracted_files}
    expected_paths = set()
    for row in conversion_rows:
        expected_paths.add(row["thumbnail"].lstrip("/"))
        expected_paths.add(row["full"].lstrip("/"))
    if extracted_paths != expected_paths:
        missing = sorted(expected_paths - extracted_paths)[:10]
        extra = sorted(extracted_paths - expected_paths)[:10]
        raise RuntimeError("The host-side extracted WebP inventory differs from the staged package. Missing=" + repr(missing) + " extra=" + repr(extra))

    # Verify a selection of actual server-side WebP bytes using the RIFF/WEBP signatures.
    sample_indices = sorted(set([0, 1, 29, 149, 284]))
    sample_checks = []
    for index in sample_indices:
        row = conversion_rows[index]
        sample_path = row["full"].lstrip("/")
        sample = api.read_chunk(sample_path, offset=0, limit=16)
        raw = __import__("base64").b64decode(sample["content_base64"])
        if len(raw) < 12 or raw[0:4] != b"RIFF" or raw[8:12] != b"WEBP":
            raise RuntimeError("A sampled converted file does not have a WebP signature.")
        sample_checks.append(sample_path)

    report["conversion"]["uploaded_and_extracted_files"] = len(extracted_files)
    report["conversion"]["webp_sample_checks"] = sample_checks
    report["phases"]["asset_upload"] = {"status": "success", "files": len(extracted_files), "temporary_zip_removed": True}
    report["site_files_modified"] = True
    save_report()

    # Write only new page-related files; the old service page and its gallery are left untouched.
    api.mkdir("nashi-raboty", parents=True)
    written = []
    for path, content in new_files.items():
        result = api.write_bytes(path, content, create_parents=True)
        written.append({
            "path": "/" + path,
            "bytes": len(content),
            "sha256": hashlib.sha256(content).hexdigest(),
            "server_result": result,
        })
    report["new_page_files"] = written
    report["phases"]["page_files"] = {"status": "success", "count": len(written)}
    save_report()

    # Live smoke tests before adding global navigation links.
    try:
        from playwright.sync_api import sync_playwright
        browser_errors: list[str] = []
        chrome_path = str(Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Google" / "Chrome" / "Application" / "chrome.exe")
        if not Path(chrome_path).exists():
            chrome_path = None

        with sync_playwright() as playwright:
            launch_args = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
            if chrome_path:
                launch_args["executable_path"] = chrome_path
            browser = playwright.chromium.launch(**launch_args)
            page = browser.new_page(viewport={"width": 1365, "height": 900})
            page.on("pageerror", lambda exc: browser_errors.append(str(exc)))
            response = page.goto(SITE + "/nashi-raboty/", wait_until="domcontentloaded", timeout=90000)
            if response is None or response.status != 200:
                status = response.status if response else None
                browser.close()
                raise RuntimeError("The new portfolio URL returned HTTP status " + repr(status))
            page.locator(".ow-card").first.wait_for(timeout=30000)
            first_count = page.locator(".ow-card").count()
            if first_count != 30:
                browser.close()
                raise RuntimeError("Page 1 does not display exactly 30 photographs.")
            first_image = page.locator(".ow-card img").first
            page.wait_for_function(
                "() => { const i=document.querySelector('.ow-card img'); return i && i.complete && i.naturalWidth > 0; }",
                timeout=30000,
            )
            first_photo_loaded = first_image.evaluate("(img) => ({width:img.naturalWidth,height:img.naturalHeight})"

            )
            page.locator(".ow-card").first.click()
            page.locator("[data-ow-lightbox][open]").wait_for(timeout=10000)
            lightbox_count = page.locator("[data-ow-count]").inner_text()
            page.locator("[data-ow-next]").click()
            after_button = page.locator("[data-ow-count]").inner_text()
            page.keyboard.press("ArrowRight")
            after_keyboard = page.locator("[data-ow-count]").inner_text()
            lightbox_image_loaded = page.locator("[data-ow-full-image]").evaluate("(img) => img.complete && img.naturalWidth > 0")
            page.locator("[data-ow-close]").click()
            page.goto(SITE + "/nashi-raboty/?page=2", wait_until="domcontentloaded", timeout=90000)
            page2_count = page.locator(".ow-card").count()
            page.goto(SITE + "/nashi-raboty/?page=10", wait_until="domcontentloaded", timeout=90000)
            page10_count = page.locator(".ow-card").count()
            page10_range = page.locator(".ow-section-heading p").inner_text()
            browser.close()

        if first_count != 30 or page2_count != 30 or page10_count != 15:
            raise RuntimeError("The live gallery pagination counts are incorrect.")
        if not after_button.endswith("002 / 285") or not after_keyboard.endswith("003 / 285"):
            raise RuntimeError("The enlarged-image arrows or keyboard navigation did not advance through the full gallery.")
        if not lightbox_image_loaded:
            raise RuntimeError("The enlarged WebP image failed to load.")
        if browser_errors:
            raise RuntimeError("Browser JavaScript errors were detected on the new page.")
        report["browser_smoke_test"] = {
            "status": "success",
            "http_status": 200,
            "page_1_photos": first_count,
            "page_2_photos": page2_count,
            "page_10_photos": page10_count,
            "page_10_range": page10_range,
            "first_thumbnail_dimensions": first_photo_loaded,
            "lightbox_initial_count": lightbox_count,
            "after_next_button": after_button,
            "after_keyboard_arrow": after_keyboard,
            "lightbox_image_loaded": lightbox_image_loaded,
            "javascript_errors": browser_errors,
        }
    except Exception as exc:
        report["browser_smoke_test"] = {"status": "failed", "error": str(exc)[:1000]}
        save_report()
        raise

    report["phases"]["browser_smoke_test"] = {"status": "success"}
    save_report()

    # Patch the global header and footer last. This makes the new page discoverable only after it passed smoke tests.
    new_header_text = header_text.replace(old_header_link, '<a href="/nashi-raboty/">Наши работы</a>', 1)
    new_mega_link = (
        '<a class="mega-menu-works-link" href="/nashi-raboty/">Наши работы <b aria-hidden="true">→</b></a>\n'
        + '        '
        + old_mega_link
    )
    new_header_text = new_header_text.replace(old_mega_link, new_mega_link, 1)
    new_footer_text = footer_text.replace(old_footer_link, '<a href="/nashi-raboty/">Наши работы</a>', 1)
    new_header_bytes = new_header_text.encode("utf-8")
    new_footer_bytes = new_footer_text.encode("utf-8")

    header_updated = False
    try:
        api.upload_file(
            header_path,
            io.BytesIO(new_header_bytes),
            overwrite=True,
            expected_target_sha256=hashlib.sha256(header_original).hexdigest(),
            create_parents=False,
        )
        header_updated = True
        api.upload_file(
            footer_path,
            io.BytesIO(new_footer_bytes),
            overwrite=True,
            expected_target_sha256=hashlib.sha256(footer_original).hexdigest(),
            create_parents=False,
        )
    except Exception:
        if header_updated:
            try:
                api.upload_file(
                    header_path,
                    io.BytesIO(header_original),
                    overwrite=True,
                    expected_target_sha256=hashlib.sha256(new_header_bytes).hexdigest(),
                    create_parents=False,
                )
            except Exception:
                report["rollback_warning"] = "Automatic restoration of includes/header.php did not complete; the exact original file is saved in pre-change-backup/includes-header.php."
        raise

    header_verify = api.read_bytes(header_path).decode("utf-8")
    footer_verify = api.read_bytes(footer_path).decode("utf-8")
    if header_verify.count('<a href="/nashi-raboty/">Наши работы</a>') != 1:
        raise RuntimeError("The main navigation link did not pass read-back verification.")
    if header_verify.count('class="mega-menu-works-link" href="/nashi-raboty/"') != 1:
        raise RuntimeError("The services dropdown gallery link did not pass read-back verification.")
    if footer_verify.count('<a href="/nashi-raboty/">Наши работы</a>') != 1:
        raise RuntimeError("The footer gallery link did not pass read-back verification.")

    report["navigation_updates"] = [
        {"file": "/includes/header.php", "changes": ["main desktop/mobile navigation link", "services dropdown link"]},
        {"file": "/includes/footer.php", "changes": ["footer navigation link"]},
    ]
    report["phases"]["navigation"] = {"status": "success"}
    save_report()

    # Final check on the public homepage for the shared navigation links.
    try:
        with sync_playwright() as playwright:
            launch_args = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
            if chrome_path:
                launch_args["executable_path"] = chrome_path
            browser = playwright.chromium.launch(**launch_args)
            home = browser.new_page(viewport={"width": 1365, "height": 900})
            response = home.goto(SITE + "/", wait_until="domcontentloaded", timeout=90000)
            if response is None or response.status != 200:
                raise RuntimeError("Homepage did not return HTTP 200 after navigation updates.")
            primary_links = home.locator('#primary-nav a[href="/nashi-raboty/"]').count()
            footer_links = home.locator('.footer-nav a[href="/nashi-raboty/"]').count()
            mega_links = home.locator('.mega-menu-works-link[href="/nashi-raboty/"]').count()
            browser.close()
        if primary_links != 1 or footer_links != 1 or mega_links != 1:
            raise RuntimeError("One or more global navigation links are missing after deployment.")
        report["navigation_smoke_test"] = {
            "status": "success",
            "homepage_http_status": 200,
            "primary_navigation_links": primary_links,
            "services_dropdown_links": mega_links,
            "footer_navigation_links": footer_links,
        }
    except Exception as exc:
        report["navigation_smoke_test"] = {"status": "failed", "error": str(exc)[:1000]}
        save_report()
        raise

    report["status"] = "success"
    report["site_files_modified"] = True
    report["database_modified"] = False
    report["videos_touched"] = False
    report["original_photos_modified"] = False
    report["completed_summary"] = {
        "converted_source_photos": 285,
        "created_webp_files": 570,
        "gallery_page_size": 30,
        "gallery_pages": 10,
        "last_page_photos": 15,
        "new_route": SITE + "/nashi-raboty/",
        "image_directory": "/" + DEST_DIR + "/",
        "source_directory_preserved": "/001/",
        "videos_left_untouched": 14,
        "navigation": ["main desktop/mobile menu", "services dropdown menu", "footer menu"],
    }
    save_report()

    print("OUR_WORKS_GALLERY_DEPLOYMENT=SUCCESS")
    print(json.dumps(report, ensure_ascii=False, indent=2))

except Exception as exc:
    report["status"] = "failed"
    report["error"] = str(exc)[:1500]
    report["credentials_emitted"] = False
    report["database_modified"] = False
    report["videos_touched"] = False
    report["original_photos_modified"] = False
    save_report()
    print("OUR_WORKS_GALLERY_DEPLOYMENT=FAILED")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(1)
