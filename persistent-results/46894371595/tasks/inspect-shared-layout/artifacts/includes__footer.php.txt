<?php
$footerServiceCatalog = require APP_ROOT . '/includes/service-catalog.php';
$footerEscape = static function ($value): string {
    return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
};
?>
<footer class="site-footer">


  <div class="wrap footer-wrap">


    <div class="footer-layout">


      <div class="footer-brand-block">


        <a class="footer-brand-link" href="#top" aria-label="Servis-Remstroi — наверх"><img class="footer-logo" src="assets/images/branding/servis-logo-6-transparent.png" alt="Servis-Remstroi"></a>


        <p>Ремонтируем, обновляем и строим деревянные дома — с вниманием к деталям, уважением к материалу и заботой о будущем вашего дома.</p>


        <div class="footer-area"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="10" r="2.5" stroke="currentColor" stroke-width="1.8"/></svg><span>МОСКВА И МОСКОВСКАЯ ОБЛАСТЬ</span></div>


      </div>


      <div class="footer-column"><span class="footer-heading">НАВИГАЦИЯ</span><nav class="footer-nav" aria-label="Навигация в подвале">
        <a href="/uslugi/">Услуги</a><a href="#advantages">Преимущества</a><a href="#process">Этапы работы</a><a href="/nashi-raboty/">Наши работы</a><a href="/otzyvy/">Отзывы</a><a href="/video-otzyvy/">Видеоотзывы</a><a href="#contacts">Контакты</a>
      </nav></div>


      <div class="footer-column"><span class="footer-heading">НАШИ УСЛУГИ</span><nav class="footer-service-links" aria-label="Направления работ">
        <?php foreach ($footerServiceCatalog as $footerCategory): ?>
          <a href="/uslugi/<?= $footerEscape($footerCategory['slug']) ?>/"><?= $footerEscape($footerCategory['title']) ?></a>
        <?php endforeach; ?>
      </nav></div>


      <div class="footer-column footer-contact-column"><span class="footer-heading">СВЯЖИТЕСЬ С НАМИ</span>


        <a class="footer-phone" href="tel:+79152925564"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5.2 3.8h3.1l1.5 4.1-2 1.8a15 15 0 0 0 6.5 6.5l1.8-2 4.1 1.5v3.1c0 1-.8 1.8-1.8 1.8A15.4 15.4 0 0 1 3.4 5.6c0-1 .8-1.8 1.8-1.8Z" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>8 (915) 292-55-64</a>


        <a class="footer-email" href="mailto:alex_stroy2015@mail.ru">alex_stroy2015@mail.ru</a>


        <div class="footer-hours"><span>ВРЕМЯ ДЛЯ ЗВОНКОВ</span><strong>Ежедневно · с 9:00 до 21:00</strong></div>


        <div class="footer-socials" aria-label="Мессенджеры"><a href="https://wa.me/79152925564" target="_blank" rel="noopener noreferrer" aria-label="Написать в WhatsApp"><img src="assets/images/icons/social-whatsapp.svg" alt="" width="24" height="24"></a><a href="https://max.ru/" target="_blank" rel="noopener noreferrer" aria-label="Открыть MAX"><img src="assets/images/icons/social-max.svg" alt="" width="24" height="24"></a></div>


      </div>


    </div>


    <div class="footer-project-strip"><div><span>ЕСТЬ ЗАДАЧА ДЛЯ ВАШЕГО ДОМА?</span><strong>Давайте обсудим ваш проект</strong><small>Подскажем решение и сориентируем по следующим шагам</small></div><button type="button" data-open-callback class="footer-project-button">Обсудить проект <b aria-hidden="true">→</b></button></div>


    <div class="footer-bottom-line"><span>© 2026 Servis-Remstroi. Все права защищены.</span><span class="footer-slogan">Создаём уют. Сохраняем традиции.</span></div>


  </div>


</footer>