<?php
declare(strict_types=1);

/*
 * Общий шаблон детальных страниц фундаментных работ.
 * Данные каждой услуги хранятся отдельно в foundation-services-data.php.
 */
$allFoundationServices = require __DIR__ . '/foundation-services-data.php';
$serviceSlug = isset($serviceSlug) && is_string($serviceSlug) ? $serviceSlug : '';
if ($serviceSlug === '' || !isset($allFoundationServices[$serviceSlug])) {
    http_response_code(404);
    exit('Страница услуги не найдена.');
}
$serviceData = $allFoundationServices[$serviceSlug];

$pageMetaTitle = $serviceData['metaTitle'];
$pageMetaDescription = $serviceData['metaDescription'];
$pageCanonicalUrl = 'https://servis-remstroi.ru/uslugi/fundamentnye-raboty/' . $serviceSlug . '/';
$pageStylesheet = '/assets/css/service-zalivka-fundamentov.css';
$pageHeroTitle = $serviceData['title'];
$pageHeroBreadcrumbs = [
    ['label' => 'Услуги', 'url' => '/uslugi/'],
    ['label' => 'Фундаментные работы', 'url' => '/uslugi/fundamentnye-raboty/'],
];

$e = static function ($value): string {
    return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
};
$requestPath = parse_url((string) ($_SERVER['REQUEST_URI'] ?? '/'), PHP_URL_PATH);
$pageCurrentPath = is_string($requestPath) && $requestPath !== '' ? $requestPath : '/';

$icons = [
    'check' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><circle cx="24" cy="24" r="18" stroke="currentColor" stroke-width="2.2"/><path d="m15 24 6 6 13-14" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    'shield' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M24 5 40 11v11c0 10-6.7 16.7-16 21-9.3-4.3-16-11-16-21V11L24 5Z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="m16 24 5 5 11-12" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    'ruler' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M8 34 34 8l7 7-26 26-7-7Z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="m27 15 6 6M21 21l4 4M15 27l6 6" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>',
    'layers' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="m5 17 19-10 19 10-19 10L5 17Z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="m8 25 16 9 16-9M8 33l16 9 16-9" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    'grid' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><rect x="6" y="6" width="36" height="36" rx="2" stroke="currentColor" stroke-width="2.2"/><path d="M18 6v36M30 6v36M6 18h36M6 30h36" stroke="currentColor" stroke-width="2.2"/></svg>',
    'house' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="m5 22 19-16 19 16M10 19v23h28V19M19 42V28h10v14" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    'clipboard' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><rect x="9" y="9" width="30" height="34" rx="4" stroke="currentColor" stroke-width="2.2"/><path d="M18 9V7a3 3 0 0 1 3-3h6a3 3 0 0 1 3 3v2M16 20h16M16 28h16M16 36h10" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>',
    'truck' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M5 12h24v23H5zM29 20h8l6 7v8H29z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><circle cx="14" cy="37" r="4" fill="none" stroke="currentColor" stroke-width="2.2"/><circle cx="36" cy="37" r="4" fill="none" stroke="currentColor" stroke-width="2.2"/></svg>',
    'drop' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M24 5S11 20 11 29a13 13 0 0 0 26 0C37 20 24 5 24 5Z" stroke="currentColor" stroke-width="2.2"/><path d="M17 29a7 7 0 0 0 7 7" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>',
    'wrench' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M28 9a12 12 0 0 0-15 15L5 32l11 11 8-8a12 12 0 0 0 15-15l-8 8-8-8 5-11Z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/></svg>',
    'search' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><circle cx="21" cy="21" r="13" stroke="currentColor" stroke-width="2.2"/><path d="m31 31 11 11" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/></svg>',
    'wallet' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M8 12h30a4 4 0 0 1 4 4v22H8a4 4 0 0 1-4-4V12a5 5 0 0 1 5-5h27" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="M32 22h10v10H32a5 5 0 0 1 0-10Z" stroke="currentColor" stroke-width="2.2"/></svg>',
    'calendar' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><rect x="6" y="10" width="36" height="32" rx="4" stroke="currentColor" stroke-width="2.2"/><path d="M15 6v9M33 6v9M6 19h36M15 27h6M27 27h6" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>',
    'chat' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M7 10a5 5 0 0 1 5-5h24a5 5 0 0 1 5 5v20a5 5 0 0 1-5 5H20L9 43v-8a5 5 0 0 1-2-5V10Z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="M15 16h18M15 23h13" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>'
];
$icon = static function (string $name) use ($icons): string {
    return $icons[$name] ?? $icons['check'];
};

$relatedTitles = [
    'zalivka-fundamentov' => 'Заливка фундаментов',
    'lentochnye-fundamenty' => 'Ленточные фундаменты',
    'monolitnye-osnovaniya' => 'Монолитные основания',
    'remont-staryh-fundamentov' => 'Ремонт старых фундаментов',
    'usilenie-i-ukreplenie' => 'Усиление и укрепление',
    'gidroizolyatsiya-fundamenta' => 'Гидроизоляция фундамента',
    'uteplenie-tsokolya' => 'Утепление цоколя',
    'otmostka-vokrug-doma' => 'Отмостка вокруг дома',
];
$relatedDescriptions = [
    'zalivka-fundamentov' => 'Подготовка, армирование и бетонирование оснований.',
    'lentochnye-fundamenty' => 'Устройство ленточных конструкций под несущими стенами.',
    'monolitnye-osnovaniya' => 'Плиты и другие монолитные железобетонные основания.',
    'remont-staryh-fundamentov' => 'Оценка повреждений и восстановление существующего основания.',
    'usilenie-i-ukreplenie' => 'Проектные решения для изменения несущей способности.',
    'gidroizolyatsiya-fundamenta' => 'Защита подземной части здания от влаги.',
    'uteplenie-tsokolya' => 'Теплоизоляция и защита цокольной части.',
    'otmostka-vokrug-doma' => 'Поверхностный водоотвод по периметру дома.',
];

?>
<!doctype html>
<html lang="ru">
<?php require APP_ROOT . '/includes/head.php'; ?>
<body>
<?php require APP_ROOT . '/includes/header.php'; ?>
<main id="top" class="sf-page">
  <?php require APP_ROOT . '/includes/page-hero.php'; ?>

  <section class="sf-intro sf-section" aria-labelledby="sf-intro-title">
    <div class="wrap sf-intro-grid">
      <div class="sf-intro-copy">
        <span class="sf-kicker">ФУНДАМЕНТНЫЕ РАБОТЫ · МОСКВА И МОСКОВСКАЯ ОБЛАСТЬ</span>
        <h2 id="sf-intro-title"><?= $e($serviceData['h2']) ?></h2>
        <p class="sf-lead"><?= $e($serviceData['lead']) ?></p>
        <p><?= $e($serviceData['intro']) ?></p>
        <div class="sf-intro-actions">
          <button type="button" class="btn" data-open-callback>Обсудить задачу <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
          <a class="sf-phone-link" href="tel:+79152925564"><?= $icon('chat') ?><span><small>Можно позвонить</small><strong>8 (915) 292-55-64</strong></span></a>
        </div>
      </div>
      <aside class="sf-intro-card">
        <div class="sf-intro-card-top"><span class="sf-intro-mark"><?= $icon('shield') ?></span><span class="sf-intro-card-label">ПОДХОД К РАБОТЕ</span></div>
        <h3><?= $e($serviceData['cardTitle']) ?></h3>
        <ul class="sf-check-list">
          <?php foreach ($serviceData['checklist'] as $item): ?><li><?= $icon('check') ?><span><?= $e($item) ?></span></li><?php endforeach; ?>
        </ul>
        <div class="sf-intro-card-foot"><span><?= $icon('ruler') ?></span><p><strong>Бесплатный выезд и замер</strong><small>Москва и Московская область</small></p></div>
      </aside>
    </div>
  </section>

  <div class="sf-quick-nav-wrap">
    <nav class="wrap sf-quick-nav" aria-label="Навигация по странице">
      <a href="<?= $e($pageCurrentPath) ?>#advantages"><?= $icon('shield') ?><span>Наш подход</span></a>
      <a href="<?= $e($pageCurrentPath) ?>#scope"><?= $icon('layers') ?><span>Состав работ</span></a>
      <a href="<?= $e($pageCurrentPath) ?>#process"><?= $icon('clipboard') ?><span>Этапы</span></a>
      <a href="<?= $e($pageCurrentPath) ?>#estimate"><?= $icon('wallet') ?><span>Стоимость</span></a>
      <a href="<?= $e($pageCurrentPath) ?>#sf-faq"><?= $icon('chat') ?><span>Вопросы</span></a>
    </nav>
  </div>

  <section class="sf-section sf-advantages" id="advantages" aria-labelledby="sf-advantages-title">
    <div class="wrap">
      <div class="sf-section-head">
        <span class="sf-kicker">ЧТО ВАЖНО УЧЕСТЬ</span>
        <h2 id="sf-advantages-title"><?= $e($serviceData['title']) ?>: ключевые контрольные точки</h2>
        <p><?= $e($serviceData['benefitLead']) ?></p>
      </div>
      <div class="sf-benefit-grid">
        <?php foreach ($serviceData['benefits'] as $i => $item): ?>
          <article class="sf-benefit-card">
            <span class="sf-icon"><?= $icon((string) $item['icon']) ?></span>
            <h3><?= $e($item['title']) ?></h3>
            <p><?= $e($item['text']) ?></p>
            <span class="sf-card-index"><?= str_pad((string) ($i + 1), 2, '0', STR_PAD_LEFT) ?></span>
          </article>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <section class="sf-section sf-order-section sf-order-section-v2" id="contacts" aria-labelledby="sf-order-title">
    <div class="wrap">
      <div class="sf-order-form-v2">
        <div class="sf-order-glow sf-order-glow-one" aria-hidden="true"></div>
        <div class="sf-order-glow sf-order-glow-two" aria-hidden="true"></div>
        <div class="sf-order-grid-v2">
          <div class="sf-order-copy-v2">
            <span class="sf-order-eyebrow"><i aria-hidden="true"></i> ОБСУДИМ ВАШ ОБЪЕКТ</span>
            <h2 id="sf-order-title">Уточним задачу и состав работ</h2>
            <p class="sf-order-lead">Расскажите, что требуется сделать и где расположен объект. Уточним исходные данные, обсудим последовательность и подскажем, какие документы или фотографии помогут оценить объём.</p>
            <div class="sf-order-benefit-list">
              <div><span class="sf-order-benefit-icon"><?= $icon('ruler') ?></span><span><strong>Бесплатный выезд и замер</strong><small>Москва и Московская область</small></span></div>
              <div><span class="sf-order-benefit-icon"><?= $icon('clipboard') ?></span><span><strong>Согласованный объём</strong><small>Без расчёта по одной фотографии</small></span></div>
              <div><span class="sf-order-benefit-icon"><?= $icon('wallet') ?></span><span><strong>Смета по объекту</strong><small>После уточнения условий и состава работ</small></span></div>
            </div>
            <div class="sf-order-direct"><span class="sf-order-direct-icon"><?= $icon('chat') ?></span><span><small>Можно позвонить</small><a href="tel:+79152925564">8 (915) 292-55-64</a></span></div>
            <div class="sf-order-decor-line" aria-hidden="true"></div>
            <span class="sf-order-side-note">Фундаментные работы — с понятной последовательностью</span>
          </div>

          <div class="sf-order-form-card">
            <div class="sf-order-form-card-head">
              <span class="sf-order-form-badge"><?= $icon('check') ?> КОНСУЛЬТАЦИЯ ПО УСЛУГЕ</span>
              <h3>Оставьте заявку</h3>
              <p>Укажите имя и телефон. В сообщении можно кратко описать задачу и приложить исходные сведения при разговоре.</p>
            </div>
            <form class="sf-order-form-fields" data-foundation-service-form action="/submit-application.php" method="post" accept-charset="UTF-8" novalidate>
              <input type="hidden" name="form_type" value="service">
              <input type="hidden" name="service_category" value="fundamentnye-raboty">
              <input type="hidden" name="service_slug" value="<?= $e($serviceSlug) ?>">
              <div aria-hidden="true" style="position:absolute!important;left:-10000px!important;top:auto!important;width:1px!important;height:1px!important;overflow:hidden!important"><label>Не заполняйте это поле<input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>
              <label class="sf-form-field"><span>Как к вам обращаться <b>*</b></span><input type="text" name="name" autocomplete="name" placeholder="Ваше имя" maxlength="70" minlength="2" required></label>
              <label class="sf-form-field"><span>Номер телефона <b>*</b></span><input type="tel" name="phone" autocomplete="tel" inputmode="tel" placeholder="+7 (___) ___-__-__" maxlength="22" required></label>
              <label class="sf-form-field"><span>Пара слов о задаче <small>необязательно</small></span><textarea name="details" rows="3" maxlength="700" placeholder="Опишите объект, состояние основания или планируемые работы..."></textarea></label>
              <label class="sf-form-consent"><input type="checkbox" name="agreement" value="1" required><span>Даю согласие на обработку персональных данных по <a href="/privacy/" target="_blank" rel="noopener">Политике обработки персональных данных</a></span></label>
              <button type="submit" class="btn sf-order-submit-v2"><span class="sf-order-submit-shine" aria-hidden="true"></span><span>Отправить заявку</span><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
              <p class="sf-order-form-status" role="status" aria-live="polite"></p>
              <p class="sf-order-form-footnote">После отправки дождитесь ответа сайта. Если появится сообщение об ошибке, повторную заявку лучше не отправлять несколько раз подряд.</p>
            </form>
          </div>
        </div>
      </div>
    </div>
  </section>

  <section class="sf-section sf-types" id="scope" aria-labelledby="sf-scope-title">
    <div class="wrap">
      <div class="sf-section-head sf-section-head-row">
        <div><span class="sf-kicker">СОСТАВ И ВАРИАНТЫ</span><h2 id="sf-scope-title"><?= $e($serviceData['scopeTitle']) ?></h2></div>
        <p><?= $e($serviceData['scopeLead']) ?></p>
      </div>
      <div class="sf-type-grid">
        <?php foreach ($serviceData['scope'] as $item): ?>
          <article class="sf-type-card">
            <div class="sf-type-card-top"><span class="sf-icon"><?= $icon((string) $item['icon']) ?></span><span class="sf-type-tag"><?= $e($item['tag']) ?></span></div>
            <h3><?= $e($item['title']) ?></h3>
            <p><?= $e($item['text']) ?></p>
          </article>
        <?php endforeach; ?>
      </div>
      <div class="sf-note sf-note-green">
        <?= $icon('clipboard') ?>
        <p><strong>Параметры нельзя назначать без исходных данных.</strong><br>Если в проекте нет нужного узла или на объекте обнаружились отличия, сначала согласуем, какую информацию необходимо проверить и кто подтверждает техническое решение.</p>
        <button type="button" class="sf-text-button" data-open-callback>Задать вопрос <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
      </div>
    </div>
  </section>

  <?php foreach ($serviceData['editorials'] as $i => $editorial): ?>
    <section class="sf-editorial <?= $i === 1 ? 'sf-editorial-reverse sf-editorial-rebar' : 'sf-editorial-prep' ?>" aria-labelledby="sf-editorial-<?= $i ?>-title">
      <div class="wrap sf-editorial-grid">
        <figure class="sf-editorial-visual">
          <?php
          $imagePath = '/assets/images/fundament/foundation-pages/' . $editorial['image'];
          $imageInfo = @getimagesize(APP_ROOT . $imagePath);
          $imageWidth = is_array($imageInfo) ? (int) $imageInfo[0] : 1200;
          $imageHeight = is_array($imageInfo) ? (int) $imageInfo[1] : 900;
          ?>
          <img src="<?= $e($imagePath) ?>" alt="<?= $e($editorial['alt']) ?>" width="<?= $imageWidth ?>" height="<?= $imageHeight ?>" loading="lazy" decoding="async">
          <figcaption><span>ФОТО-ПРИМЕР</span><strong><?= $e($editorial['caption']) ?></strong></figcaption>
          <span class="sf-editorial-photo-mark" aria-hidden="true"><?= str_pad((string) ($i + 1), 2, '0', STR_PAD_LEFT) ?></span>
        </figure>
        <div class="sf-editorial-copy">
          <span class="sf-kicker"><?= $e($editorial['kicker']) ?></span>
          <h2 id="sf-editorial-<?= $i ?>-title"><?= $e($editorial['title']) ?></h2>
          <?php foreach ($editorial['paragraphs'] as $paragraph): ?><p><?= $e($paragraph) ?></p><?php endforeach; ?>
          <div class="sf-editorial-points">
            <?php foreach ($editorial['points'] as $pointIndex => $point): ?><span><b><?= str_pad((string) ($pointIndex + 1), 2, '0', STR_PAD_LEFT) ?></b> <?= $e($point) ?></span><?php endforeach; ?>
          </div>
        </div>
      </div>
    </section>
  <?php endforeach; ?>

  <section class="sf-section sf-process" id="process" aria-labelledby="sf-process-title">
    <div class="wrap">
      <div class="sf-section-head">
        <span class="sf-kicker">ПОСЛЕДОВАТЕЛЬНОСТЬ РАБОТ</span>
        <h2 id="sf-process-title">Как проходит <?= $e(mb_strtolower($serviceData['title'], 'UTF-8')) ?></h2>
        <p><?= $e($serviceData['processLead']) ?></p>
      </div>
      <div class="sf-process-grid">
        <?php foreach ($serviceData['stages'] as $i => $stage): ?>
          <article class="sf-stage-card">
            <div class="sf-stage-top"><span class="sf-stage-number"><?= str_pad((string) ($i + 1), 2, '0', STR_PAD_LEFT) ?></span><span class="sf-icon"><?= $icon(['ruler','search','shovel','layers','grid','check'][$i % 6]) ?></span></div>
            <h3><?= $e($stage['title']) ?></h3>
            <p><?= $e($stage['text']) ?></p>
            <small><?= $e($stage['detail']) ?></small>
          </article>
        <?php endforeach; ?>
      </div>
      <div class="sf-process-foot">
        <span class="sf-process-foot-icon"><?= $icon('check') ?></span>
        <div><strong>Переход к следующему этапу — после проверки предыдущего</strong><p>Если условия на площадке отличаются от согласованных или обнаружен скрытый дефект, порядок работ уточняется до продолжения операций.</p></div>
      </div>
    </div>
  </section>

  <section class="sf-section sf-quality" aria-labelledby="sf-quality-title">
    <div class="wrap sf-quality-grid">
      <div class="sf-quality-copy">
        <span class="sf-kicker">КОНТРОЛЬНЫЕ ТОЧКИ</span>
        <h2 id="sf-quality-title"><?= $e($serviceData['qualityTitle']) ?></h2>
        <p><?= $e($serviceData['qualityLead']) ?></p>
        <a class="sf-inline-link" href="<?= $e($pageCurrentPath) ?>#process">Посмотреть этапы работ <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></a>
      </div>
      <div class="sf-quality-list">
        <?php foreach ($serviceData['quality'] as $item): ?>
          <div class="sf-quality-item"><span><?= $icon('check') ?></span><div><strong><?= $e($item['title']) ?></strong><small><?= $e($item['text']) ?></small></div></div>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <section class="sf-section sf-estimate" id="estimate" aria-labelledby="sf-estimate-title">
    <div class="wrap sf-estimate-grid">
      <div>
        <span class="sf-kicker">ПОНЯТНЫЙ РАСЧЁТ</span>
        <h2 id="sf-estimate-title">Из чего складывается стоимость</h2>
        <p><?= $e($serviceData['estimateLead']) ?></p>
        <div class="sf-estimate-list">
          <?php foreach ($serviceData['costFactors'] as $item): ?><div><?= $icon('check') ?><span><strong><?= $e($item) ?></strong><small>Учитывается при уточнении объёма и условий конкретного объекта.</small></span></div><?php endforeach; ?>
        </div>
      </div>
      <aside class="sf-estimate-card">
        <span class="sf-estimate-card-icon"><?= $icon('wallet') ?></span>
        <span class="sf-estimate-eyebrow">РАСЧЁТ ПО ВАШЕМУ ОБЪЕКТУ</span>
        <h3>Без цены «на глаз»</h3>
        <p>Покажите проект или расскажите о задаче. Уточним исходные данные и согласуем состав работ до подготовки сметы.</p>
        <button type="button" class="btn sf-estimate-button" data-open-callback>Обсудить стоимость <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
        <div class="sf-estimate-free"><?= $icon('ruler') ?><span><strong>Бесплатный выезд и замер</strong><small>по Москве и Московской области</small></span></div>
      </aside>
    </div>
  </section>

  <section class="sf-section sf-faq-section" id="sf-faq" aria-labelledby="sf-faq-title">
    <div class="wrap sf-faq-grid">
      <div class="sf-faq-aside">
        <span class="sf-kicker">ОТВЕЧАЕМ ПО ДЕЛУ</span>
        <h2 id="sf-faq-title">Частые вопросы: <?= $e(mb_strtolower($serviceData['title'], 'UTF-8')) ?></h2>
        <p><?= $e($serviceData['faqLead']) ?></p>
        <div class="sf-faq-contact"><?= $icon('chat') ?><div><strong>Остался вопрос?</strong><span>Уточните детали по своему объекту</span><button type="button" data-open-callback>Связаться с нами <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button></div></div>
      </div>
      <div class="sf-faq-list">
        <?php foreach ($serviceData['faqs'] as $i => $faq): ?>
          <details class="sf-faq-item" <?= $i === 0 ? 'open' : '' ?>>
            <summary><span><?= str_pad((string) ($i + 1), 2, '0', STR_PAD_LEFT) ?></span><strong><?= $e($faq['q']) ?></strong><svg class="sf-faq-toggle-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><path class="sf-faq-toggle-vertical" d="M12 5v14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></summary>
            <div class="sf-faq-answer"><p><?= $e($faq['a']) ?></p></div>
          </details>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <section class="sf-section" aria-labelledby="sf-related-title">
    <div class="wrap">
      <div class="sf-section-head"><span class="sf-kicker">СВЯЗАННЫЕ УСЛУГИ</span><h2 id="sf-related-title">Другие фундаментные работы</h2><p>Некоторые задачи удобнее планировать в комплексе. Выберите смежную услугу или вернитесь к общему разделу.</p></div>
      <div class="sf-bottom-links sf-related-links">
        <?php foreach ($serviceData['related'] as $slug): ?>
          <a href="/uslugi/fundamentnye-raboty/<?= rawurlencode((string) $slug) ?>/"><?= $e($relatedTitles[$slug] ?? $slug) ?> <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg><small><?= $e($relatedDescriptions[$slug] ?? '') ?></small></a>
        <?php endforeach; ?>
        <a href="/uslugi/fundamentnye-raboty/">Все фундаментные работы <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></a>
      </div>
      <p class="sf-gallery-disclaimer">Фотографии на странице — иллюстративные фото-примеры из открытых материалов Яндекс Услуг. Они показывают отдельные строительные элементы и не подтверждают, что именно эти объекты выполнены компанией Servis-Remstroi. Для портфолио работ используются отдельные фотографии наших объектов.</p>
    </div>
  </section>

</main>
<?php require APP_ROOT . '/includes/footer.php'; ?>
<?php require APP_ROOT . '/includes/after-footer.php'; ?>
<script id="foundation-service-form-validation">
(function(){
  'use strict';
  var form=document.querySelector('[data-foundation-service-form]');
  if(!form || form.dataset.ready==='1') return;
  form.dataset.ready='1';
  var phone=form.querySelector('input[name="phone"]');
  var submit=form.querySelector('button[type="submit"]');
  var status=form.querySelector('[role="status"]');
  if(phone){
    phone.addEventListener('input',function(){this.setCustomValidity('');});
    phone.addEventListener('blur',function(){
      if(!this.value.trim()) return;
      var digits=this.value.replace(/\D/g,'');
      this.setCustomValidity(digits.length<10||digits.length>15?'Введите номер телефона с кодом страны или города.':'');
    });
  }
  form.addEventListener('submit',function(event){
    if(phone){
      var digits=phone.value.replace(/\D/g,'');
      if(digits.length<10||digits.length>15){
        event.preventDefault();
        phone.setCustomValidity('Введите номер телефона с кодом страны или города.');
        phone.reportValidity();
        return;
      }
    }
    if(!form.reportValidity()){
      event.preventDefault();
      return;
    }
    if(submit){submit.disabled=true;submit.setAttribute('aria-busy','true');}
    if(status) status.textContent='Проверяем и отправляем форму…';
  });
})();
</script>
</body>
</html>
