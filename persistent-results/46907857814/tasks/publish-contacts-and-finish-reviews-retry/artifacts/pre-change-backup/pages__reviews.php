<?php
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
