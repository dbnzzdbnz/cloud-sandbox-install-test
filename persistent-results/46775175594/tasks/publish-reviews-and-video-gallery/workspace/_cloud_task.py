import os, sys, json, subprocess, tempfile, shutil, hashlib, re
from pathlib import Path
from io import BytesIO

sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

client = SiteFilesApiClient.from_environment()
workspace = Path(os.environ["CLOUD_TASK_WORKSPACE"])
artifacts = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
backup_dir = artifacts / "pre-change-backup"
backup_dir.mkdir(parents=True, exist_ok=True)

videos = [
    "WhatsApp Video 2026-12-01 at 17.43.53.mp4",
    "WhatsApp Video 2026-12-01 at 17.46.16.mp4",
    "WhatsApp Video 2026-12-01 at 17.49.29.mp4",
    "WhatsApp Video 2026-12-01 at 18.05.12.mp4",
    "WhatsApp Video 2026-12-01 at 18.07.49.mp4",
    "WhatsApp Video 2026-12-01 at 18.11.00.mp4",
    "WhatsApp Video 2026-12-01 at 18.13.08.mp4",
    "WhatsApp Video 2026-12-01 at 18.13.13.mp4",
    "WhatsApp Video 2026-12-01 at 18.13.19.mp4",
    "WhatsApp Video 2026-12-01 at 19.09.15.mp4",
    "WhatsApp Video 2026-12-01 at 19.34.52.mp4",
    "WhatsApp Video 2026-12-01 at 20.00.02.mp4",
    "WhatsApp Video 2026-12-01 at 20.00.28.mp4",
    "WhatsApp Video 2026-12-01 at 20.49.04.mp4",
]

# Save exact originals of shared templates before editing.
changed_existing = ["includes/header.php", "includes/footer.php", "includes/head.php"]
for rel in changed_existing:
    raw = client.read_bytes(rel)
    target = backup_dir / rel.replace("/", "__")
    target.write_bytes(raw)

# Check routes and destination folders before making changes.
for route in ["otzyvy/index.php", "video-otzyvy/index.php"]:
    if client.exists(route):
        (backup_dir / route.replace("/", "__")).write_bytes(client.read_bytes(route))

for directory in ["assets/videos/testimonials", "assets/images/video-testimonials/posters"]:
    try:
        client.mkdir(directory, parents=True)
    except Exception:
        # Existing folders are fine; verify they are readable.
        client.list_dir(directory, limit=5)

# Install a bundled FFmpeg binary and Pillow for actual frame extraction.
subprocess.run(
    [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "imageio-ffmpeg", "pillow"],
    check=True, capture_output=True, text=True
)
import imageio_ffmpeg
from PIL import Image
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

gallery_items = []
copied_video_bytes = 0
poster_total_bytes = 0
poster_work = workspace / "video-posters"
poster_work.mkdir(parents=True, exist_ok=True)

for number, filename in enumerate(videos, start=1):
    source = "001/" + filename
    video_name = f"video-{number:03d}.mp4"
    poster_name = f"video-{number:03d}.webp"
    video_target = "assets/videos/testimonials/" + video_name
    poster_target = "assets/images/video-testimonials/posters/" + poster_name

    source_stat = client.stat(source)
    source_size = int(source_stat.get("size", -1))
    if source_size <= 0:
        raise RuntimeError(f"Source MP4 is missing or has an invalid size: {source}")

    if client.exists(video_target):
        target_stat = client.stat(video_target)
        if int(target_stat.get("size", -2)) != source_size:
            raise RuntimeError(f"Existing destination video size does not match source: {video_target}")
    else:
        client.copy(source, video_target, create_parents=True)
        target_stat = client.stat(video_target)
        if int(target_stat.get("size", -2)) != source_size:
            raise RuntimeError(f"Copied video size mismatch: {video_target}")
    copied_video_bytes += source_size

    # Read one original MP4 at a time; extract a real frame after the opening
    # moment to avoid a possible blank first frame, preserving portrait ratio.
    original_bytes = client.read_bytes(source)
    if len(original_bytes) != source_size:
        raise RuntimeError(f"Downloaded source byte count mismatch: {source}")
    local_video = poster_work / video_name
    local_video.write_bytes(original_bytes)

    def extract_frame(seconds):
        command = [
            ffmpeg, "-hide_banner", "-loglevel", "error",
            "-ss", str(seconds), "-i", str(local_video),
            "-frames:v", "1",
            "-vf", "scale=960:960:force_original_aspect_ratio=decrease",
            "-f", "image2pipe", "-vcodec", "png", "pipe:1"
        ]
        result = subprocess.run(command, capture_output=True)
        if result.returncode != 0 or not result.stdout:
            raise RuntimeError(result.stderr.decode("utf-8", "replace")[-1400:])
        return Image.open(BytesIO(result.stdout)).convert("RGB")

    try:
        frame = extract_frame(1.2)
    except Exception:
        frame = extract_frame(0.25)

    local_poster = poster_work / poster_name
    frame.save(local_poster, format="WEBP", quality=80, method=6)
    poster_bytes = local_poster.read_bytes()
    if not poster_bytes:
        raise RuntimeError(f"Poster conversion produced an empty file: {poster_name}")
    if not client.exists(poster_target):
        client.write_bytes(poster_target, poster_bytes, create_parents=True)
    else:
        # A previous interrupted run may have created it. Refresh the managed
        # poster from the same source frame rather than leave a stale preview.
        client.write_bytes(poster_target, poster_bytes, create_parents=True)

    poster_total_bytes += len(poster_bytes)
    gallery_items.append({
        "title": f"Видеоотзыв № {number}",
        "src": "/assets/videos/testimonials/" + video_name,
        "poster": "/assets/images/video-testimonials/posters/" + poster_name,
        "width": frame.width,
        "height": frame.height,
        "bytes": source_size,
    })
    local_video.unlink(missing_ok=True)

reviews_content = r'''<?php
declare(strict_types=1);

return [
    'reviews' => [
        [
            'name' => 'Анна и Сергей',
            'place' => 'Московская область',
            'avatar' => '/assets/images/reviews/servis-review-couple.png',
            'source' => 'ОТЗЫВ НА САЙТЕ',
            'quote' => '«Отличная команда! Ремонтировали наш деревянный дом — результат превзошёл ожидания. Быстро, качественно, красиво!»',
            'rating' => 5,
            'rating_note' => 'Оценка клиента: 5/5',
        ],
    ],
    'directions' => [
        [
            'title' => 'Фундаментные работы',
            'subtitle' => 'Основание деревянного дома',
            'image' => '/assets/images/services/service-foundation.png',
            'description' => 'Проверка состояния основания, выявление проблемных узлов и подбор решения с учётом конструкции дома и особенностей участка.',
        ],
        [
            'title' => 'Кровельные работы',
            'subtitle' => 'Кровля и стропильная система',
            'image' => '/assets/images/services/service-roof.png',
            'description' => 'Осмотр стропильной системы и кровельного покрытия, ремонт повреждённых элементов и защита конструкции от влаги.',
        ],
        [
            'title' => 'Наружная отделка',
            'subtitle' => 'Фасад и защита древесины',
            'image' => '/assets/images/services/service-exterior.png',
            'description' => 'Подготовка деревянных стен, восстановление отдельных участков и нанесение защитно-декоративного покрытия.',
        ],
        [
            'title' => 'Внутренняя отделка',
            'subtitle' => 'Интерьер деревянного дома',
            'image' => '/assets/images/services/service-interior.png',
            'description' => 'Отделка с вниманием к стыкам, геометрии, фактуре древесины и аккуратному монтажу каждой детали.',
        ],
        [
            'title' => 'Ремонт и реконструкция',
            'subtitle' => 'Обновление деревянного дома',
            'image' => '/assets/images/services/service-renovation.png',
            'description' => 'Комплексное обновление деревянного дома: диагностика, восстановление конструктивных узлов и ремонт отделки.',
        ],
        [
            'title' => 'Пристройки и террасы',
            'subtitle' => 'Терраса рядом с домом',
            'image' => '/assets/images/services/service-terrace.png',
            'description' => 'Устройство террасы с аккуратным сопряжением с основным домом, подбором материалов и защитой деревянных элементов.',
        ],
    ],
];
'''

video_include = "<?php\ndeclare(strict_types=1);\n\nreturn " + repr(gallery_items) + ";\n"
# repr() is valid Python syntax, not PHP; build a safe PHP literal with json_decode.
video_include = "<?php\ndeclare(strict_types=1);\n\nreturn json_decode(" + repr(json.dumps(gallery_items, ensure_ascii=False)) + ", true, 512, JSON_THROW_ON_ERROR);\n"

reviews_page = r'''<?php
declare(strict_types=1);

$pageMetaTitle = 'Отзывы клиентов — Servis-Remstroi';
$pageMetaDescription = 'Опубликованный отзыв клиентов Servis-Remstroi и направления ремонта и строительства деревянных домов.';
$pageStylesheet = '/assets/css/reviews.css';
$pageHeroTitle = 'Отзывы';
$pageHeroBreadcrumbs = [];

$e = static function ($value): string {
    return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
};
$reviewData = require APP_ROOT . '/includes/reviews-content.php';
$reviews = is_array($reviewData['reviews'] ?? null) ? $reviewData['reviews'] : [];
$directions = is_array($reviewData['directions'] ?? null) ? $reviewData['directions'] : [];
?>
<!doctype html>
<html lang="ru">
<?php require APP_ROOT . '/includes/head.php'; ?>
<body>
<?php require APP_ROOT . '/includes/header.php'; ?>
<main id="top" class="rv-page">
    <?php require APP_ROOT . '/includes/page-hero.php'; ?>

    <section class="rv-intro">
        <div class="wrap rv-intro-inner">
            <div class="rv-intro-copy">
                <span class="rv-kicker">ОТЗЫВЫ КЛИЕНТОВ</span>
                <h2>Слова тех, кто доверил нам свой дом</h2>
                <p>Здесь собран отзыв, который уже опубликован на главной странице сайта. Мы сохраняем исходный текст и не добавляем неподтверждённые оценки или комментарии.</p>
                <a class="rv-video-link" href="/video-otzyvy/">Смотреть видеоотзывы <span aria-hidden="true">→</span></a>
            </div>
            <div class="rv-proof" aria-label="Оценка в опубликованном отзыве — пять из пяти">
                <strong>5.0</strong>
                <span class="rv-stars" aria-hidden="true">★★★★★</span>
                <small>оценка в отзыве</small>
            </div>
        </div>
    </section>

    <section class="rv-clients-section" aria-labelledby="rv-clients-title">
        <div class="wrap">
            <div class="rv-section-heading">
                <div>
                    <span class="rv-kicker">ОПУБЛИКОВАННЫЙ ОТЗЫВ</span>
                    <h2 id="rv-clients-title">Отзывы клиентов</h2>
                </div>
                <p>На сайте размещён один текстовый отзыв. Новые отзывы будут добавляться сюда по мере публикации.</p>
            </div>

            <div class="rv-review-list">
                <?php foreach ($reviews as $review): ?>
                    <article class="rv-review-card">
                        <div class="rv-review-person">
                            <img src="<?= $e($review['avatar']) ?>" alt="<?= $e($review['name']) ?>" width="112" height="112" loading="lazy" decoding="async">
                            <span class="rv-client-label">Клиенты компании</span>
                            <h3><?= $e($review['name']) ?></h3>
                            <p><?= $e($review['place']) ?></p>
                        </div>
                        <div class="rv-review-copy">
                            <div class="rv-review-topline">
                                <span><?= $e($review['source']) ?></span>
                                <span class="rv-stars" aria-label="<?= (int) $review['rating'] ?> из 5">★★★★★</span>
                            </div>
                            <span class="rv-quote-mark" aria-hidden="true">“</span>
                            <blockquote><?= $e($review['quote']) ?></blockquote>
                            <div class="rv-review-bottomline">
                                <span><?= $e($review['name']) ?> · <?= $e($review['place']) ?></span>
                                <strong><?= $e($review['rating_note']) ?></strong>
                            </div>
                        </div>
                    </article>
                <?php endforeach; ?>
            </div>
        </div>
    </section>

    <section class="rv-directions-section" aria-labelledby="rv-directions-title">
        <div class="wrap">
            <div class="rv-section-heading">
                <div>
                    <span class="rv-kicker">НАПРАВЛЕНИЯ РАБОТ</span>
                    <h2 id="rv-directions-title">С чем помогает наша команда</h2>
                </div>
                <p>Эти карточки также представлены на главной странице. Это описание услуг и примеры направлений, а не дополнительные отзывы клиентов.</p>
            </div>
            <div class="rv-directions-grid">
                <?php foreach ($directions as $direction): ?>
                    <article class="rv-direction-card">
                        <img src="<?= $e($direction['image']) ?>" alt="<?= $e($direction['title']) ?>" loading="lazy" decoding="async">
                        <div class="rv-direction-copy">
                            <span>ПРИМЕР НАПРАВЛЕНИЯ</span>
                            <h3><?= $e($direction['title']) ?></h3>
                            <small><?= $e($direction['subtitle']) ?></small>
                            <p><?= $e($direction['description']) ?></p>
                        </div>
                    </article>
                <?php endforeach; ?>
            </div>
            <div class="rv-bottom-link">
                <a href="/video-otzyvy/" class="rv-video-link">Перейти к видеоотзывам <span aria-hidden="true">→</span></a>
            </div>
        </div>
    </section>
</main>
<?php require APP_ROOT . '/includes/footer.php'; ?>
<?php require APP_ROOT . '/includes/after-footer.php'; ?>
</body>
</html>
'''

video_page = r'''<?php
declare(strict_types=1);

$pageMetaTitle = 'Видеоотзывы клиентов — Servis-Remstroi';
$pageMetaDescription = 'Посмотрите видеоотзывы клиентов Servis-Remstroi. Реальные видеоролики, которые можно открыть прямо на странице.';
$pageStylesheet = '/assets/css/video-testimonials.css';
$pageHeroTitle = 'Видеоотзывы';
$pageHeroBreadcrumbs = [
    ['label' => 'Отзывы', 'url' => '/otzyvy/'],
];

$e = static function ($value): string {
    return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
};
$videoTestimonials = require APP_ROOT . '/includes/video-testimonials.php';
$videoTestimonials = is_array($videoTestimonials) ? $videoTestimonials : [];
$videoJson = json_encode(
    $videoTestimonials,
    JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE | JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT
);
if (!is_string($videoJson)) {
    $videoJson = '[]';
}
?>
<!doctype html>
<html lang="ru">
<?php require APP_ROOT . '/includes/head.php'; ?>
<body>
<?php require APP_ROOT . '/includes/header.php'; ?>
<main id="top" class="vt-page">
    <?php require APP_ROOT . '/includes/page-hero.php'; ?>

    <section class="vt-intro">
        <div class="wrap vt-intro-inner">
            <div>
                <span class="vt-kicker">ВИДЕО ОТ НАШИХ КЛИЕНТОВ</span>
                <h2>Посмотрите видеоотзывы</h2>
                <p>Короткий путь узнать впечатления из первых уст. Нажмите на кадр — ролик откроется в удобном плеере поверх страницы.</p>
            </div>
            <div class="vt-total">
                <strong><?= number_format(count($videoTestimonials), 0, ',', ' ') ?></strong>
                <span>видеороликов</span>
            </div>
        </div>
    </section>

    <section class="vt-gallery-section" aria-labelledby="vt-gallery-title">
        <div class="wrap">
            <div class="vt-section-heading">
                <div>
                    <span class="vt-kicker">ГАЛЕРЕЯ ВИДЕО</span>
                    <h2 id="vt-gallery-title">Видеоотзывы клиентов</h2>
                </div>
                <p>Все видео запускаются только после нажатия. Пока плеер закрыт, ролики не загружаются.</p>
            </div>

            <div class="vt-gallery-grid" data-vt-gallery>
                <?php foreach ($videoTestimonials as $index => $item): ?>
                    <?php $number = $index + 1; ?>
                    <button class="vt-card" type="button" data-vt-open data-index="<?= $index ?>" aria-label="Смотреть видеоотзыв №<?= $number ?>">
                        <span class="vt-card-visual">
                            <img
                                src="<?= $e($item['poster']) ?>"
                                alt="Кадр из видеоотзыва №<?= $number ?>"
                                width="<?= (int) $item['width'] ?>"
                                height="<?= (int) $item['height'] ?>"
                                loading="<?= $number <= 3 ? 'eager' : 'lazy' ?>"
                                decoding="async"
                            >
                            <span class="vt-card-shade" aria-hidden="true"></span>
                            <span class="vt-play" aria-hidden="true">
                                <svg viewBox="0 0 24 24"><path d="M8 5.8c0-.8.9-1.3 1.6-.9l9.1 6.1c.6.4.6 1.3 0 1.8l-9.1 6.1c-.7.4-1.6-.1-1.6-.9V5.8Z"/></svg>
                            </span>
                            <span class="vt-card-tag">ВИДЕООТЗЫВ</span>
                        </span>
                        <span class="vt-card-info">
                            <strong>Видеоотзыв № <?= $number ?></strong>
                            <span>Смотреть видео <b aria-hidden="true">↗</b></span>
                        </span>
                    </button>
                <?php endforeach; ?>
            </div>

            <div class="vt-back-link">
                <a href="/otzyvy/">← Вернуться к текстовым отзывам</a>
            </div>
        </div>
    </section>

    <script type="application/json" id="vt-gallery-data"><?= $videoJson ?></script>

    <dialog class="vt-dialog" data-vt-dialog aria-label="Просмотр видеоотзыва">
        <div class="vt-dialog-panel">
            <div class="vt-dialog-toolbar">
                <div>
                    <span>ОТЗЫВЫ КЛИЕНТОВ</span>
                    <strong data-vt-title>Видеоотзыв</strong>
                </div>
                <button class="vt-dialog-close" type="button" data-vt-close aria-label="Закрыть видео">×</button>
            </div>
            <video class="vt-player" data-vt-player controls playsinline preload="none"></video>
            <p class="vt-player-hint" data-vt-hint>Видео начнёт воспроизводиться после открытия</p>
        </div>
    </dialog>
</main>
<?php require APP_ROOT . '/includes/footer.php'; ?>
<?php require APP_ROOT . '/includes/after-footer.php'; ?>
<script src="/assets/js/video-testimonials.js" defer></script>
</body>
</html>
'''

reviews_css = r'''/* Reviews page — Servis-Remstroi visual language */
.rv-page{padding-bottom:clamp(54px,7vw,100px)}
.rv-intro{padding:42px 0 34px;background:linear-gradient(135deg,#fbfaf4 0%,#f2f5e9 100%);border-bottom:1px solid #e8eadf}
.rv-intro-inner{display:flex;align-items:center;justify-content:space-between;gap:36px}
.rv-kicker{display:inline-block;margin-bottom:12px;color:#6b852d;font-size:11px;font-weight:900;letter-spacing:.16em;text-transform:uppercase}
.rv-intro h2,.rv-section-heading h2{margin:0;color:#26351b;font-family:inherit;font-weight:850;letter-spacing:-.035em;line-height:1.08}
.rv-intro h2{font-size:clamp(30px,4vw,48px)}
.rv-intro p{max-width:760px;margin:17px 0 0;color:#626957;font-size:15px;line-height:1.75}
.rv-proof{display:flex;flex:0 0 auto;min-width:160px;flex-direction:column;align-items:center;justify-content:center;padding:22px 26px;border:1px solid #e2e8d5;border-radius:20px;background:#fff;box-shadow:0 12px 32px rgba(49,62,27,.06)}
.rv-proof strong{color:#4e751e;font-size:38px;font-weight:900;line-height:1}
.rv-proof small{margin-top:8px;color:#737966;font-size:12px;font-weight:700}
.rv-stars{color:#e8b900;letter-spacing:2px;font-size:20px}
.rv-video-link{display:inline-flex;align-items:center;gap:12px;margin-top:22px;padding:12px 18px;border:1px solid #dbe5cc;border-radius:999px;background:#fff;color:#315d13;font-size:13px;font-weight:900;box-shadow:0 6px 18px rgba(49,62,27,.07);transition:transform .2s,box-shadow .2s,border-color .2s}
.rv-video-link:hover{transform:translateY(-2px);border-color:#b8ca9d;box-shadow:0 10px 24px rgba(49,62,27,.12)}
.rv-video-link span{font-size:19px}
.rv-clients-section,.rv-directions-section{padding:45px 0 0}
.rv-section-heading{display:flex;align-items:flex-end;justify-content:space-between;gap:28px;margin-bottom:22px}
.rv-section-heading h2{font-size:clamp(27px,3vw,38px)}
.rv-section-heading p{max-width:490px;margin:0 0 3px;color:#707665;font-size:13px;line-height:1.7}
.rv-review-list{display:grid;gap:18px}
.rv-review-card{position:relative;display:grid;grid-template-columns:220px minmax(0,1fr);gap:30px;align-items:center;padding:clamp(24px,3.8vw,42px);border:1px solid #e5e9db;border-radius:24px;background:#fff;box-shadow:0 14px 36px rgba(43,54,25,.07)}
.rv-review-person{display:flex;flex-direction:column;align-items:flex-start}
.rv-review-person img{width:112px;height:112px;margin-bottom:16px;border:4px solid #fff;border-radius:24px;object-fit:cover;box-shadow:0 8px 22px rgba(41,66,21,.14),0 0 0 1px rgba(115,151,62,.16)}
.rv-client-label{color:#87966e;font-size:10px;font-weight:900;letter-spacing:.1em;text-transform:uppercase}
.rv-review-person h3{margin:7px 0 0;color:#2c4b1f;font-size:20px;font-weight:900;line-height:1.25}
.rv-review-person p{margin:5px 0 0;color:#7a856f;font-size:12px;font-weight:650}
.rv-review-copy{position:relative;min-width:0;padding:4px 0}
.rv-review-topline{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:18px;color:#8b9b70;font-size:10px;font-weight:950;letter-spacing:.14em}
.rv-review-topline .rv-stars{font-size:15px;letter-spacing:1.5px}
.rv-quote-mark{position:absolute;top:24px;right:4px;color:rgba(150,185,73,.15);font-family:Georgia,serif;font-size:100px;font-weight:900;line-height:1;pointer-events:none}
.rv-review-copy blockquote{position:relative;z-index:1;max-width:900px;margin:0 0 24px;color:#394b2f;font-size:clamp(19px,2.1vw,27px);font-weight:650;line-height:1.55;letter-spacing:-.025em}
.rv-review-bottomline{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;padding-top:16px;border-top:1px solid #edf0e8;color:#78836c;font-size:12px;font-weight:750}
.rv-review-bottomline strong{color:#456b22;font-size:12px}
.rv-directions-section{margin-top:14px;padding-top:48px;border-top:1px solid #e9ebdf}
.rv-directions-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
.rv-direction-card{overflow:hidden;border:1px solid #e7eadf;border-radius:19px;background:#fff;box-shadow:0 8px 24px rgba(43,54,25,.05);transition:transform .2s,box-shadow .2s}
.rv-direction-card:hover{transform:translateY(-3px);box-shadow:0 15px 32px rgba(43,54,25,.11)}
.rv-direction-card>img{display:block;width:100%;height:174px;object-fit:cover;background:#eef0e8}
.rv-direction-copy{padding:19px 20px 21px}
.rv-direction-copy>span{display:inline-flex;align-items:center;min-height:22px;padding:0 9px;border:1px solid rgba(117,154,58,.22);border-radius:7px;background:rgba(232,241,211,.62);color:#638b2b;font-size:9px;font-weight:950;letter-spacing:.1em}
.rv-direction-copy h3{margin:11px 0 5px;color:#2d4b20;font-size:18px;font-weight:900;line-height:1.25}
.rv-direction-copy small{color:#82916f;font-size:11px;font-weight:750}
.rv-direction-copy p{margin:12px 0 0;color:#64705b;font-size:13px;line-height:1.65}
.rv-bottom-link{display:flex;justify-content:center;margin-top:30px}
.rv-bottom-link .rv-video-link{margin-top:0}
.rv-video-link:focus-visible{outline:3px solid #9bbd60;outline-offset:3px}
@media(max-width:900px){.rv-directions-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.rv-section-heading{align-items:flex-start;flex-direction:column;gap:12px}.rv-section-heading p{max-width:680px}}
@media(max-width:640px){.rv-intro-inner{align-items:flex-start;flex-direction:column;gap:20px}.rv-proof{flex-direction:row;gap:12px;min-width:0;padding:13px 17px}.rv-proof small{margin-top:0}.rv-review-card{grid-template-columns:1fr;gap:20px;padding:22px}.rv-review-person{display:grid;grid-template-columns:78px minmax(0,1fr);column-gap:15px;align-items:center}.rv-review-person img{grid-row:1/4;width:78px;height:78px;margin:0;border-radius:18px}.rv-client-label{align-self:end;font-size:9px}.rv-review-person h3{margin:3px 0 0;font-size:17px}.rv-review-person p{margin:2px 0 0;font-size:11px}.rv-review-topline{margin-bottom:14px}.rv-review-copy blockquote{font-size:18px}.rv-directions-grid{grid-template-columns:1fr}.rv-direction-card{display:grid;grid-template-columns:118px minmax(0,1fr);align-items:stretch}.rv-direction-card>img{height:100%;min-height:170px}.rv-direction-copy{padding:15px}.rv-direction-copy h3{font-size:16px}.rv-direction-copy p{font-size:12px;margin-top:9px}.rv-bottom-link{margin-top:22px}}
@media(max-width:380px){.rv-direction-card{grid-template-columns:1fr}.rv-direction-card>img{height:170px}.rv-proof strong{font-size:32px}.rv-review-bottomline{align-items:flex-start;flex-direction:column;gap:6px}}
@media(prefers-reduced-motion:reduce){.rv-video-link,.rv-direction-card{transition:none}}
'''

video_css = r'''/* Video testimonials gallery — aligned with the site's portfolio surfaces */
.vt-page{padding-bottom:clamp(54px,7vw,100px)}
.vt-intro{padding:42px 0 34px;background:linear-gradient(135deg,#fbfaf4 0%,#f2f5e9 100%);border-bottom:1px solid #e8eadf}
.vt-intro-inner{display:flex;align-items:center;justify-content:space-between;gap:36px}
.vt-kicker{display:inline-block;margin-bottom:12px;color:#6b852d;font-size:11px;font-weight:900;letter-spacing:.16em;text-transform:uppercase}
.vt-intro h2,.vt-section-heading h2{margin:0;color:#26351b;font-family:inherit;font-weight:850;letter-spacing:-.035em;line-height:1.08}
.vt-intro h2{font-size:clamp(30px,4vw,48px)}
.vt-intro p{max-width:760px;margin:17px 0 0;color:#626957;font-size:15px;line-height:1.75}
.vt-total{display:flex;flex:0 0 auto;flex-direction:column;align-items:center;justify-content:center;min-width:160px;padding:22px 26px;border:1px solid #e2e8d5;border-radius:20px;background:#fff;box-shadow:0 12px 32px rgba(49,62,27,.06)}
.vt-total strong{color:#4e751e;font-size:38px;font-weight:900;line-height:1}
.vt-total span{margin-top:8px;color:#737966;font-size:12px;font-weight:700}
.vt-gallery-section{padding:44px 0 0}
.vt-section-heading{display:flex;align-items:flex-end;justify-content:space-between;gap:28px;margin-bottom:24px}
.vt-section-heading h2{font-size:clamp(27px,3vw,38px)}
.vt-section-heading p{max-width:440px;margin:0 0 3px;color:#707665;font-size:13px;line-height:1.65}
.vt-gallery-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px}
.vt-card{display:block;min-width:0;padding:0;overflow:hidden;border:1px solid #e7eadf;border-radius:20px;background:#fff;text-align:left;cursor:pointer;box-shadow:0 9px 26px rgba(43,54,25,.055);transition:transform .22s,box-shadow .22s,border-color .22s}
.vt-card:hover{transform:translateY(-4px);border-color:#cddab8;box-shadow:0 17px 36px rgba(43,54,25,.13)}
.vt-card:focus-visible,.vt-dialog button:focus-visible,.vt-back-link a:focus-visible{outline:3px solid #9bbd60;outline-offset:3px}
.vt-card-visual{position:relative;display:grid;place-items:center;overflow:hidden;aspect-ratio:4/5;background:radial-gradient(circle at 50% 30%,#3b4630,#171d14 76%)}
.vt-card-visual img{display:block;width:100%;height:100%;object-fit:contain;transition:transform .45s}
.vt-card:hover .vt-card-visual img{transform:scale(1.025)}
.vt-card-shade{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.03) 48%,rgba(0,0,0,.3) 100%);pointer-events:none}
.vt-play{position:absolute;display:grid;width:68px;height:68px;place-items:center;border:1px solid rgba(255,255,255,.75);border-radius:50%;background:rgba(255,255,255,.9);box-shadow:0 8px 24px rgba(0,0,0,.24);transition:transform .22s,background .22s}
.vt-play svg{width:25px;height:25px;margin-left:4px;fill:#2c5e17}
.vt-card:hover .vt-play{transform:scale(1.08);background:#ffe16a}
.vt-card-tag{position:absolute;left:14px;bottom:14px;display:inline-flex;align-items:center;min-height:25px;padding:0 10px;border:1px solid rgba(255,255,255,.45);border-radius:999px;background:rgba(26,42,18,.72);color:#fff;font-size:9px;font-weight:900;letter-spacing:.14em;backdrop-filter:blur(8px)}
.vt-card-info{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:15px 17px}
.vt-card-info strong{color:#304b23;font-size:14px;font-weight:900}
.vt-card-info>span{flex:none;color:#73805f;font-size:11px;font-weight:800;white-space:nowrap}
.vt-card-info b{margin-left:4px;color:#598a24;font-size:16px}
.vt-back-link{display:flex;justify-content:center;margin-top:30px}
.vt-back-link a{color:#61744a;font-size:13px;font-weight:850;transition:color .18s}
.vt-back-link a:hover{color:#315d13}
.vt-dialog{width:min(94vw,1120px);max-width:94vw;max-height:94vh;padding:0;overflow:visible;border:1px solid rgba(255,255,255,.16);border-radius:22px;background:#11170e;color:#fff;box-shadow:0 30px 100px rgba(0,0,0,.48)}
.vt-dialog::backdrop{background:rgba(7,11,5,.88);backdrop-filter:blur(6px)}
.vt-dialog-panel{padding:16px 18px 14px}
.vt-dialog-toolbar{display:flex;align-items:center;justify-content:space-between;gap:20px;padding:0 0 13px}
.vt-dialog-toolbar>div{display:grid;gap:4px}
.vt-dialog-toolbar span{color:#b4c39f;font-size:9px;font-weight:900;letter-spacing:.16em}
.vt-dialog-toolbar strong{color:#fff;font-size:16px;font-weight:850}
.vt-dialog-close{display:grid;flex:0 0 42px;width:42px;height:42px;place-items:center;border:1px solid rgba(255,255,255,.25);border-radius:50%;background:rgba(255,255,255,.08);color:#fff;font-size:29px;line-height:1;cursor:pointer;transition:background .18s,transform .18s}
.vt-dialog-close:hover{transform:rotate(90deg);background:rgba(255,255,255,.16)}
.vt-player{display:block;width:100%;max-height:76vh;min-height:180px;border-radius:13px;background:#050705;object-fit:contain}
.vt-player-hint{margin:10px 2px 0;color:#aab59c;font-size:11px;line-height:1.5;text-align:center}
@media(max-width:900px){.vt-gallery-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.vt-section-heading{align-items:flex-start;flex-direction:column;gap:12px}.vt-section-heading p{max-width:680px}}
@media(max-width:560px){.vt-intro-inner{align-items:flex-start;flex-direction:column;gap:20px}.vt-total{flex-direction:row;gap:12px;min-width:0;padding:13px 17px}.vt-total span{margin-top:0}.vt-gallery-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.vt-card{border-radius:15px}.vt-card-visual{aspect-ratio:4/5}.vt-play{width:52px;height:52px}.vt-play svg{width:20px;height:20px}.vt-card-info{align-items:flex-start;flex-direction:column;gap:5px;padding:12px}.vt-card-info strong{font-size:12px}.vt-card-info>span{font-size:10px}.vt-card-tag{left:9px;bottom:9px;min-height:22px;padding-inline:8px;font-size:8px}.vt-dialog{width:96vw;max-width:96vw;border-radius:17px}.vt-dialog-panel{padding:12px}.vt-player{max-height:70vh;min-height:140px}}
@media(max-width:340px){.vt-gallery-grid{grid-template-columns:1fr}.vt-card-visual{aspect-ratio:4/5}}
@media(prefers-reduced-motion:reduce){.vt-card,.vt-card-visual img,.vt-play,.vt-dialog-close{transition:none}}
'''

nav_css = r'''/* Reviews dropdown — desktop hover, mobile tap */
.nav-reviews{position:relative;display:flex;align-items:center;flex:none}
.nav-reviews-toggle{position:relative;isolation:isolate;overflow:hidden;display:inline-flex;align-items:center;justify-content:center;gap:10px;min-height:41px;padding:9px 13px;border:1px solid rgba(47,91,19,.18);border-radius:999px;background:rgba(255,255,255,.7);color:#29441d;font:inherit;font-size:13.44px;font-weight:850;white-space:nowrap;box-shadow:0 4px 12px rgba(35,65,18,.09),inset 0 1px 0 rgba(255,255,255,.9);cursor:pointer;transition:transform .2s ease,background .2s ease,border-color .2s ease,box-shadow .2s ease}
.nav-reviews-toggle:hover,.nav-reviews.is-open .nav-reviews-toggle{color:#2e6a10;transform:translateY(-2px);background:#fff;border-color:rgba(91,143,32,.42);box-shadow:0 8px 18px rgba(35,65,18,.14)}
.nav-reviews-chevron{color:#6b8c38;font-size:17px;line-height:1;transition:transform .2s ease}
.nav-reviews-toggle[aria-expanded="true"] .nav-reviews-chevron{transform:rotate(180deg)}
.nav-reviews-menu{position:absolute;z-index:28;top:calc(100% + 10px);left:0;display:grid;min-width:205px;padding:8px;border:1px solid rgba(255,255,255,.95);border-radius:17px;background:rgba(255,250,235,.98);box-shadow:0 18px 44px rgba(25,49,10,.2),inset 0 1px 0 #fff;backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px);opacity:0;visibility:hidden;transform:translateY(7px);transition:opacity .18s ease,transform .18s ease,visibility .18s}
.nav-reviews-menu:before{content:"";position:absolute;left:0;right:0;top:-12px;height:13px}
.nav-reviews-menu a{position:relative;display:flex;align-items:center;min-height:42px;padding:10px 12px;border-radius:11px;color:#355522;font-size:13px;font-weight:800;white-space:nowrap;transition:background .18s,color .18s,transform .18s}
.nav-reviews-menu a:hover{background:#edf4df;color:#245c12;transform:translateX(2px)}
@media(min-width:1101px){
 .nav-reviews:hover .nav-reviews-menu,.nav-reviews:focus-within .nav-reviews-menu,.nav-reviews.is-open .nav-reviews-menu{opacity:1;visibility:visible;transform:translateY(0)}
}
@media(max-width:1100px){
 .nav-reviews{display:flex;width:100%;flex-direction:column;align-items:stretch;margin-bottom:3px}
 .nav-reviews-toggle{display:flex;width:100%;min-height:44px;justify-content:space-between;padding:11px 14px;border:1px solid rgba(47,91,19,.1);border-radius:13px;background:rgba(255,255,255,.84);color:#2e481d;font-size:14.56px;box-shadow:none}
 .nav-reviews-toggle:hover,.nav-reviews.is-open .nav-reviews-toggle{transform:none;background:#eef4df;color:#28520f;box-shadow:none}
 .nav-reviews-menu{position:static;display:none;min-width:0;width:100%;margin-top:6px;padding:6px;border:1px solid rgba(58,91,31,.1);border-radius:13px;background:rgba(255,255,255,.72);box-shadow:none;backdrop-filter:none;-webkit-backdrop-filter:none;opacity:1;visibility:visible;transform:none}
 .nav-reviews.is-open .nav-reviews-menu{display:grid}
 .nav-reviews-menu a{min-height:40px;padding:9px 12px;border-radius:9px;font-size:13px;white-space:normal}
}
@media(prefers-reduced-motion:reduce){.nav-reviews-toggle,.nav-reviews-chevron,.nav-reviews-menu,.nav-reviews-menu a{transition:none!important}}
'''

nav_js = r'''(function(){
    'use strict';
    var group = document.querySelector('[data-nav-reviews]');
    if (!group) return;
    var button = group.querySelector('.nav-reviews-toggle');
    if (!button) return;

    function setOpen(open) {
        group.classList.toggle('is-open', !!open);
        button.setAttribute('aria-expanded', open ? 'true' : 'false');
    }

    button.addEventListener('click', function(event) {
        event.preventDefault();
        event.stopPropagation();
        setOpen(button.getAttribute('aria-expanded') !== 'true');
    });

    document.addEventListener('click', function(event) {
        if (!group.contains(event.target)) setOpen(false);
    });

    group.addEventListener('keydown', function(event) {
        if (event.key === 'Escape') {
            setOpen(false);
            button.focus();
        }
    });
})();'''

video_js = r'''(function(){
    'use strict';
    var dataNode = document.getElementById('vt-gallery-data');
    var grid = document.querySelector('[data-vt-gallery]');
    var dialog = document.querySelector('[data-vt-dialog]');
    if (!dataNode || !grid || !dialog) return;

    var items = [];
    try { items = JSON.parse(dataNode.textContent || '[]'); } catch (error) { return; }
    if (!Array.isArray(items) || !items.length) return;

    var player = dialog.querySelector('[data-vt-player]');
    var closeButton = dialog.querySelector('[data-vt-close]');
    var title = dialog.querySelector('[data-vt-title]');
    var hint = dialog.querySelector('[data-vt-hint]');
    var lastTrigger = null;

    function clearPlayer() {
        player.pause();
        player.removeAttribute('src');
        player.removeAttribute('poster');
        player.load();
        hint.textContent = 'Видео начнёт воспроизводиться после открытия';
        if (lastTrigger && lastTrigger.isConnected) lastTrigger.focus();
    }

    function openVideo(index, trigger) {
        if (!Number.isInteger(index) || index < 0 || index >= items.length) return;
        var item = items[index];
        lastTrigger = trigger || document.activeElement;
        player.pause();
        player.removeAttribute('src');
        player.removeAttribute('poster');
        player.poster = item.poster;
        player.src = item.src;
        title.textContent = item.title || ('Видеоотзыв № ' + (index + 1));
        hint.textContent = 'Загрузка видео…';
        if (!dialog.open) dialog.showModal();
        closeButton.focus();
        player.load();

        var playRequest = player.play();
        if (playRequest && typeof playRequest.catch === 'function') {
            playRequest.catch(function() {
                hint.textContent = 'Нажмите кнопку воспроизведения в плеере';
            });
        }
    }

    grid.addEventListener('click', function(event) {
        var card = event.target.closest('[data-vt-open]');
        if (!card || !grid.contains(card)) return;
        var index = Number(card.getAttribute('data-index'));
        if (Number.isInteger(index)) openVideo(index, card);
    });

    closeButton.addEventListener('click', function() {
        if (dialog.open) dialog.close();
        else clearPlayer();
    });

    dialog.addEventListener('click', function(event) {
        if (event.target === dialog) dialog.close();
    });

    dialog.addEventListener('close', clearPlayer);
    player.addEventListener('playing', function() { hint.textContent = ''; });
    player.addEventListener('error', function() {
        hint.textContent = 'Не удалось воспроизвести видео. Попробуйте открыть ролик ещё раз.';
    });
})();'''

navigation_html = '''<div class="nav-reviews" data-nav-reviews>
    <button class="nav-reviews-toggle" type="button" aria-expanded="false" aria-haspopup="true" aria-controls="reviews-submenu">
      <span>Отзывы</span><span class="nav-reviews-chevron" aria-hidden="true">⌄</span>
    </button>
    <div class="nav-reviews-menu" id="reviews-submenu" aria-label="Раздел отзывов">
      <a href="/otzyvy/">Отзывы</a>
      <a href="/video-otzyvy/">Видеоотзывы</a>
    </div>
  </div>'''

# Prepare generated PHP data includes using JSON decoded into an array, safely escaping embedded data.
video_json_for_php = json.dumps(gallery_items, ensure_ascii=False).replace("\\", "\\\\").replace("'", "\\'")
video_include = "<?php\ndeclare(strict_types=1);\n\nreturn json_decode('" + video_json_for_php + "', true, 512, JSON_THROW_ON_ERROR);\n"

files = {
    "includes/reviews-content.php": reviews_content,
    "includes/video-testimonials.php": video_include,
    "pages/reviews.php": reviews_page,
    "pages/video-testimonials.php": video_page,
    "otzyvy/index.php": "<?php\ndeclare(strict_types=1);\n\nrequire_once dirname(__DIR__) . '/includes/bootstrap.php';\nrequire APP_ROOT . '/pages/reviews.php';\n",
    "video-otzyvy/index.php": "<?php\ndeclare(strict_types=1);\n\nrequire_once dirname(__DIR__) . '/includes/bootstrap.php';\nrequire APP_ROOT . '/pages/video-testimonials.php';\n",
    "assets/css/reviews.css": reviews_css,
    "assets/css/video-testimonials.css": video_css,
    "assets/css/reviews-navigation.css": nav_css,
    "assets/js/reviews-navigation.js": nav_js,
    "assets/js/video-testimonials.js": video_js,
}
for path, content in files.items():
    client.write_bytes(path, content.encode("utf-8"), create_parents=True)

# Update shared header navigation without changing the existing services menu.
header = client.read_bytes("includes/header.php").decode("utf-8-sig")
old_nav = '<a href="#reviews">Отзывы</a>'
if old_nav not in header:
    raise RuntimeError("Could not find the existing Reviews navigation entry; header was not patched.")
if header.count(old_nav) != 1:
    raise RuntimeError("Reviews navigation entry is not unique; refusing an ambiguous header change.")
header = header.replace(old_nav, navigation_html, 1)
if header.lower().count("</header>") != 1:
    raise RuntimeError("Expected exactly one closing header tag.")
close_index = header.lower().rfind("</header>") + len("</header>")
header = header[:close_index] + '\n<script src="/assets/js/reviews-navigation.js" defer></script>' + header[close_index:]
client.write_bytes("includes/header.php", header.encode("utf-8"), create_parents=False)

# Link the shared dropdown stylesheet from the common head include.
head = client.read_bytes("includes/head.php").decode("utf-8-sig")
if "reviews-navigation.css" not in head:
    head_end = head.lower().rfind("</head>")
    if head_end < 0:
        raise RuntimeError("Could not find </head> in the shared head include.")
    head = head[:head_end] + '\n<link rel="stylesheet" href="/assets/css/reviews-navigation.css">' + head[head_end:]
client.write_bytes("includes/head.php", head.encode("utf-8"), create_parents=False)

# Add both review destinations to the site footer navigation.
footer = client.read_bytes("includes/footer.php").decode("utf-8-sig")
old_footer = '<a href="#reviews">Отзывы</a>'
new_footer = '<a href="/otzyvy/">Отзывы</a><a href="/video-otzyvy/">Видеоотзывы</a>'
if old_footer not in footer:
    raise RuntimeError("Could not find the existing footer Reviews link.")
if footer.count(old_footer) != 1:
    raise RuntimeError("Footer Reviews link is not unique; refusing an ambiguous footer change.")
footer = footer.replace(old_footer, new_footer, 1)
client.write_bytes("includes/footer.php", footer.encode("utf-8"), create_parents=False)

# Verify the new pages, all media destinations and original source files.
checks = {
    "videos": [],
    "posters": [],
    "pages": {},
    "menu": {},
}
for number, filename in enumerate(videos, start=1):
    video_path = f"assets/videos/testimonials/video-{number:03d}.mp4"
    poster_path = f"assets/images/video-testimonials/posters/video-{number:03d}.webp"
    checks["videos"].append({"path": video_path, "size": client.stat(video_path).get("size")})
    checks["posters"].append({"path": poster_path, "size": client.stat(poster_path).get("size")})
for path in ["otzyvy/index.php", "video-otzyvy/index.php", "pages/reviews.php", "pages/video-testimonials.php"]:
    checks["pages"][path] = {"exists": client.exists(path), "bytes": client.stat(path).get("size")}
for path in ["includes/header.php", "includes/footer.php", "includes/head.php"]:
    checks["menu"][path] = {"bytes": client.stat(path).get("size")}
source_preserved = all(client.exists("001/" + name) for name in videos)
if not source_preserved:
    raise RuntimeError("At least one original MP4 source file is missing after deployment.")

report = {
    "status": "success",
    "video_count": len(videos),
    "poster_count": len(gallery_items),
    "copied_video_bytes": copied_video_bytes,
    "poster_total_bytes": poster_total_bytes,
    "poster_format": "WebP",
    "poster_frame_source": "Actual source MP4 frame extracted at 1.2 seconds (fallback 0.25 seconds if needed)",
    "poster_dimensions": [{"name": f"video-{i+1:03d}.webp", "width": item["width"], "height": item["height"]} for i,item in enumerate(gallery_items)],
    "source_files_preserved": source_preserved,
    "checks": checks,
    "created_files": list(files.keys()),
    "modified_existing_files": ["includes/header.php", "includes/footer.php", "includes/head.php"],
    "backup_files": [str(p.relative_to(artifacts)).replace("\\","/") for p in backup_dir.rglob("*") if p.is_file()],
}
(artifacts / "deployment-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
