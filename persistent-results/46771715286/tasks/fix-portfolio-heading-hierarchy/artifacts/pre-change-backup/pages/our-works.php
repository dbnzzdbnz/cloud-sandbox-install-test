<?php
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
