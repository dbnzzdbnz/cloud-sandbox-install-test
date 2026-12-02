<?php
$navigationServiceCatalog = require APP_ROOT . '/includes/service-catalog.php';
$navigationEscape = static function ($value): string {
    return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
};
?>
<header class="site-header"><div class="wrap header-inner"><a class="brand" href="/" aria-label="Servis-Remstroi — главная"><img src="assets/images/branding/servis-logo-6-transparent.png" alt="Servis-Remstroi — ремонт и строительство от фундамента до кровли"></a>








<button class="mobile-menu-toggle" type="button" aria-label="Открыть меню" aria-controls="primary-nav" aria-expanded="false">








  <span class="mobile-menu-lines" aria-hidden="true"><i></i><i></i><i></i></span><span class="mobile-menu-label">Меню</span>








</button>








<nav class="nav" id="primary-nav" aria-label="Основная навигация">








  <div class="nav-services">








    <button class="nav-services-toggle" type="button" aria-expanded="false" aria-controls="services-mega"><span class="nav-services-hamburger" aria-hidden="true"><i></i><i></i><i></i></span><span class="nav-services-label">Услуги</span></button>








    <div class="mega-menu" id="services-mega" hidden>
      <div class="mega-menu-head">
        <div>
          <span class="mega-eyebrow">НАПРАВЛЕНИЯ РАБОТ</span>
          <h2>Всё для надёжного дома</h2>
          <p>Шесть основных направлений — от устройства фундамента до завершающей отделки.</p>
        </div>
        <a class="mega-menu-cta" href="/uslugi/">Все услуги <span aria-hidden="true">→</span></a>
      </div>
      <div class="mega-grid">
        <?php foreach ($navigationServiceCatalog as $navigationCategory): ?>
          <details class="mega-card">
            <summary>
              <img class="mega-icon" src="<?= $navigationEscape($navigationCategory['image']) ?>" alt="" loading="lazy" decoding="async">
              <span class="mega-card-heading">
                <strong><a href="/uslugi/<?= $navigationEscape($navigationCategory['slug']) ?>/"><?= $navigationEscape($navigationCategory['title']) ?></a></strong>
                <small><?= $navigationEscape($navigationCategory['description']) ?></small>
              </span>
            </summary>
            <div class="mega-links">
              <?php foreach ($navigationCategory['services'] as $navigationService): ?>
                <a href="/uslugi/<?= $navigationEscape($navigationCategory['slug']) ?>/<?= $navigationEscape($navigationService['slug']) ?>/" data-service="<?= $navigationEscape($navigationService['title']) ?>"><?= $navigationEscape($navigationService['title']) ?></a>
              <?php endforeach; ?>
            </div>
          </details>
        <?php endforeach; ?>
      </div>
      <div class="mega-menu-foot"><span>Не нашли нужную работу?</span><a class="mega-menu-works-link" href="/nashi-raboty/">Наши работы <b aria-hidden="true">→</b></a><a href="/kontakty/">Расскажите, что требуется сделать <b aria-hidden="true">→</b></a></div>








    </div>








  </div>








  <a href="/#advantages">Преимущества</a>








  <a href="/#process">Этапы</a>








  <a href="/nashi-raboty/">Наши работы</a>








  <div class="nav-reviews" data-nav-reviews>
    <button class="nav-reviews-toggle" type="button" aria-expanded="false" aria-haspopup="true" aria-controls="reviews-submenu">
      <span>Отзывы</span><span class="nav-reviews-chevron" aria-hidden="true">⌄</span>
    </button>
    <div class="nav-reviews-menu" id="reviews-submenu" aria-label="Раздел отзывов">
      <a href="/otzyvy/">Отзывы</a>
      <a href="/video-otzyvy/">Видеоотзывы</a>
    </div>
  </div>








  <a href="/kontakty/">Контакты</a>








</nav>

















<div class="header-contact">








  <button class="header-contact-trigger" type="button" data-open-contacts aria-haspopup="dialog" aria-controls="contact-drawer" aria-expanded="false">








    <span class="header-phone-symbol" aria-hidden="true">








      <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M5.2 3.8h3.1l1.5 4.1-2 1.8a15 15 0 0 0 6.5 6.5l1.8-2 4.1 1.5v3.1c0 1-.8 1.8-1.8 1.8A15.4 15.4 0 0 1 3.4 5.6c0-1 .8-1.8 1.8-1.8Z" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>








    </span>








    <span class="header-contact-copy"><strong>8 (915) 292-55-64</strong><small>Москва и Подмосковье</small></span>








  </button>








  <a class="header-social header-social-wa" href="https://wa.me/79152925564" target="_blank" rel="noopener noreferrer" aria-label="Написать в WhatsApp">








    <img src="assets/images/icons/social-whatsapp.svg" alt="" width="34" height="34">








  </a>








  <a class="header-social header-social-max" href="https://max.ru/" target="_blank" rel="noopener noreferrer" aria-label="Открыть MAX">








    <img src="assets/images/icons/social-max.svg" alt="" width="34" height="34">








  </a>








  <button class="round-action" type="button" data-open-callback>Обратный звонок</button>








</div>








</div></header>
<script src="/assets/js/reviews-navigation.js" defer></script>