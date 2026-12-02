<?php
declare(strict_types=1);

$pageMetaTitle = 'Заливка фундаментов в Москве и области — Servis-Remstroi';
$pageMetaDescription = 'Заливка ленточных и монолитных фундаментов: подготовка основания, опалубка, армирование, бетонирование и уход за бетоном. Бесплатный выезд и замер.';
$pageStylesheet = '/assets/css/service-zalivka-fundamentov.css';
$pageHeroTitle = 'Заливка фундаментов';
$pageHeroBreadcrumbs = [
    ['label' => 'Услуги', 'url' => '/uslugi/'],
    ['label' => 'Фундаментные работы', 'url' => '/uslugi/fundamentnye-raboty/'],
];
$e = static function ($value): string {
    return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
};
$requestPath = parse_url((string) ($_SERVER['REQUEST_URI'] ?? '/'), PHP_URL_PATH);
$pageCurrentPath = is_string($requestPath) && $requestPath !== '' ? $requestPath : '/';
$icon = static function (string $name): string {
    $icons = [
        'ruler' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M8 34 34 8l7 7-26 26-7-7Z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="m27 15 6 6M21 21l4 4M15 27l6 6M33 9l6 6" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/><path d="M8 34 5 43l9-3" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        'house' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="m5 22 19-16 19 16M10 19v23h28V19M19 42V28h10v14" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/><path d="M5 42h38" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>',
        'layers' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="m5 17 19-10 19 10-19 10L5 17Z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="m8 25 16 9 16-9M8 33l16 9 16-9" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        'shield' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M24 5 40 11v11c0 10-6.7 16.7-16 21-9.3-4.3-16-11-16-21V11L24 5Z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="m16 24 5 5 11-12" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        'clipboard' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><rect x="9" y="9" width="30" height="34" rx="4" stroke="currentColor" stroke-width="2.2"/><path d="M18 9V7a3 3 0 0 1 3-3h6a3 3 0 0 1 3 3v2M16 20h16M16 28h16M16 36h10" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>',
        'shovel' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="m28 8 12 12M25 11 12 24a6 6 0 0 0 0 9l3 3a6 6 0 0 0 9 0l13-13M7 41l9-9" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/><path d="m24 7 5-5 5 5-5 5" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/></svg>',
        'grid' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><rect x="6" y="6" width="36" height="36" rx="2" stroke="currentColor" stroke-width="2.2"/><path d="M18 6v36M30 6v36M6 18h36M6 30h36" stroke="currentColor" stroke-width="2.2"/></svg>',
        'truck' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M5 12h24v23H5zM29 20h8l6 7v8H29z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><circle cx="14" cy="37" r="4" fill="#fff9e8" stroke="currentColor" stroke-width="2.2"/><circle cx="36" cy="37" r="4" fill="#fff9e8" stroke="currentColor" stroke-width="2.2"/><path d="M34 20v7h9" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/></svg>',
        'drop' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M24 5s-13 15-13 24a13 13 0 0 0 26 0C37 20 24 5 24 5Z" stroke="currentColor" stroke-width="2.2"/><path d="M17 29a7 7 0 0 0 7 7" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>',
        'calendar' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><rect x="6" y="10" width="36" height="32" rx="4" stroke="currentColor" stroke-width="2.2"/><path d="M15 6v9M33 6v9M6 19h36M15 27h6M27 27h6M15 34h6" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>',
        'chat' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M7 10a5 5 0 0 1 5-5h24a5 5 0 0 1 5 5v20a5 5 0 0 1-5 5H20L9 43v-8a5 5 0 0 1-2-5V10Z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="M15 16h18M15 23h13" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>',
        'wallet' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="M8 12h30a4 4 0 0 1 4 4v22H8a4 4 0 0 1-4-4V12a5 5 0 0 1 5-5h27" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="M32 22h10v10H32a5 5 0 0 1 0-10Z" stroke="currentColor" stroke-width="2.2"/><circle cx="33" cy="27" r="1.4" fill="currentColor"/></svg>',
        'check' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><circle cx="24" cy="24" r="18" stroke="currentColor" stroke-width="2.2"/><path d="m15 24 6 6 13-14" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
        'layers-check' => '<svg viewBox="0 0 48 48" fill="none" aria-hidden="true"><path d="m5 15 19-10 19 10-19 10L5 15ZM8 24l16 9 16-9" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/><path d="m19 39 4 4 9-10" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    ];
    return $icons[$name] ?? $icons['check'];
};
$foundationTypes = [
    ['icon' => 'layers', 'title' => 'Ленточный фундамент', 'text' => 'Железобетонная лента под несущими стенами. Геометрия, глубина и армирование определяются проектом и условиями участка.', 'tag' => 'Для стен и перегородок'],
    ['icon' => 'grid', 'title' => 'Монолитная плита', 'text' => 'Сплошное плитное основание. Важны подготовка подушки, схема армирования, закладные и организация непрерывной заливки.', 'tag' => 'Единое плитное основание'],
    ['icon' => 'house', 'title' => 'Ростверк и опоры', 'text' => 'Монолитные балки и опорные элементы, объединяющие основание. Решение выбирают по расчёту и характеристикам грунта.', 'tag' => 'По инженерным условиям'],
    ['icon' => 'shield', 'title' => 'Отдельные бетонные основания', 'text' => 'Подушки, основания под стойки, крыльцо, террасу и другие конструкции. Размеры и конструкция зависят от нагрузки.', 'tag' => 'Для отдельных конструкций'],
];
$stages = [
    ['icon' => 'chat', 'title' => 'Знакомимся с задачей', 'text' => 'Уточняем, что строится, где расположен объект, какие есть чертежи, размеры и пожелания по срокам.', 'detail' => 'Результат: понятный перечень исходных данных'],
    ['icon' => 'ruler', 'title' => 'Выезд и разметка', 'text' => 'Осматриваем площадку, проверяем подъезд, перепады высот и доступность техники. Согласуем контур и отметки.', 'detail' => 'Результат: согласованная схема работ'],
    ['icon' => 'shovel', 'title' => 'Подготовка основания', 'text' => 'Выполняем земляные работы в согласованном объёме, готовим основание и послойно уплотняем предусмотренные проектом слои.', 'detail' => 'Результат: подготовленная рабочая площадка'],
    ['icon' => 'layers', 'title' => 'Опалубка и закладные', 'text' => 'Собираем и раскрепляем опалубку, выставляем размеры и отметки. Устанавливаем предусмотренные проектом гильзы и закладные.', 'detail' => 'Результат: форма будущей конструкции'],
    ['icon' => 'grid', 'title' => 'Армирование', 'text' => 'Собираем арматурный каркас по проектной схеме, соблюдаем защитный слой и фиксируем элементы перед бетонированием.', 'detail' => 'Результат: готовый к проверке каркас'],
    ['icon' => 'truck', 'title' => 'Приём и укладка бетона', 'text' => 'Согласуем подачу смеси, укладываем бетон по технологии конструкции, уплотняем и выравниваем поверхность.', 'detail' => 'Результат: забетонированная конструкция'],
    ['icon' => 'drop', 'title' => 'Уход и приёмка', 'text' => 'Защищаем бетон от неблагоприятных условий, организуем уход. После набора необходимой прочности выполняем согласованные завершающие операции.', 'detail' => 'Результат: проверенная и переданная работа'],
];
$faqs = [
    ['q' => 'Какой фундамент лучше выбрать для моего дома?', 'a' => 'Универсального варианта нет. На выбор влияют грунты и уровень грунтовых вод, рельеф, конструкция дома и нагрузки. Тип и размеры основания должны опираться на инженерные данные и расчёт, а не только на цену или советы из интернета.'],
    ['q' => 'Можно ли залить фундамент, если готового проекта пока нет?', 'a' => 'Можно начать с консультации и осмотра участка: соберём исходные данные, уточним размеры и состав работ. Но определить несущую конструкцию, армирование и параметры бетона без расчёта нельзя. При необходимости проектные решения следует согласовать со специалистом-проектировщиком.'],
    ['q' => 'Можно ли выполнить только заливку бетона?', 'a' => 'Да, можно обсудить отдельный этап. Перед этим нужно проверить готовность основания, опалубки, арматуры, закладных и подъезда для подачи смеси. Если подготовка выполнена с нарушениями, сначала согласуем, что необходимо исправить.'],
    ['q' => 'Сколько времени занимает заливка фундамента?', 'a' => 'Срок зависит от площади и конфигурации основания, объёма земляных и подготовительных работ, способа подачи бетона, погоды и доступности техники. Само бетонирование может занять меньше времени, чем подготовка. Реальный график определяем после осмотра и согласования объёма.'],
    ['q' => 'Можно ли бетонировать зимой?', 'a' => 'Работы в холодный период требуют отдельной технологии: учитывают температуру основания и смеси, защиту от замерзания, прогрев или специальные материалы — в зависимости от проекта и погодных условий. Решение принимают заранее; обычная летняя схема без адаптации не подходит.'],
    ['q' => 'Когда можно снимать опалубку и нагружать фундамент?', 'a' => 'Это зависит от температуры, состава бетона, геометрии конструкции и требуемой прочности. Нельзя ориентироваться только на фиксированное количество дней: сроки распалубки и начала следующих работ должны соответствовать проекту и фактическому набору прочности.'],
    ['q' => 'Можно ли заливать фундамент частями?', 'a' => 'Технологические швы и перерывы нужно заранее предусмотреть и согласовать. Для некоторых конструкций требуется организовать непрерывную укладку, чтобы избежать непроектных холодных швов. Самостоятельно делить заливку на произвольные участки не стоит.'],
    ['q' => 'От чего зависит стоимость работ?', 'a' => 'На смету влияют тип и размеры фундамента, состояние участка и грунта, объём земляных работ, схема армирования, опалубка, марка и объём бетона, расстояние до объекта и способ подачи смеси. Поэтому корректную стоимость можно назвать после исходных данных и осмотра.'],
    ['q' => 'Нужно ли заранее предусмотреть вводы коммуникаций?', 'a' => 'Да. Гильзы, проходы для воды, канализации, электричества и другие закладные нужно согласовать до бетонирования. После заливки добавлять отверстия и штрабы в несущей конструкции без проверки проектировщика нельзя.'],
];
$galleryImagePaths = [
    'strip_finished' => '/assets/images/fundament/zalivka-gallery/strip_finished.jpg',
    'slab_rebar' => '/assets/images/fundament/zalivka-gallery/slab_rebar.jpg',
    'foundation_formwork' => '/assets/images/fundament/zalivka-gallery/foundation_formwork.jpg',
    'pouring_concrete' => '/assets/images/fundament/zalivka-gallery/pouring_concrete.jpg',
    'insulated_strip' => '/assets/images/fundament/zalivka-gallery/insulated_strip.png',
    'fresh_belt' => '/assets/images/fundament/zalivka-gallery/fresh_belt.png',
    'slab_poured' => '/assets/images/fundament/zalivka-gallery/slab_poured.png',
    'worker_rebar' => '/assets/images/fundament/zalivka-gallery/worker_rebar.png',
    'slab_edge' => '/assets/images/fundament/zalivka-gallery/slab_edge.png',
];
$gallery = [
    ['key' => 'strip_finished', 'title' => 'Готовая ленточная основа', 'caption' => 'Пример формы и геометрии бетонной ленты', 'alt' => 'Бетонный ленточный фундамент частного дома после устройства'],
    ['key' => 'slab_rebar', 'title' => 'Армирование плиты', 'caption' => 'Арматурная сетка перед бетонированием', 'alt' => 'Арматурная сетка монолитной фундаментной плиты'],
    ['key' => 'foundation_formwork', 'title' => 'Подготовка опалубки', 'caption' => 'Контур и элементы будущего основания', 'alt' => 'Подготовленная форма и основание под фундамент'],
    ['key' => 'pouring_concrete', 'title' => 'Укладка бетонной смеси', 'caption' => 'Пример бетонирования монолитной плиты', 'alt' => 'Свежий бетон на фундаментной плите в опалубке'],
    ['key' => 'insulated_strip', 'title' => 'Утеплённый контур', 'caption' => 'Пример опалубки с теплоизоляционными элементами', 'alt' => 'Опалубка ленточного фундамента с теплоизоляцией'],
    ['key' => 'fresh_belt', 'title' => 'Бетон в опалубке', 'caption' => 'Укладка смеси в подготовленный контур', 'alt' => 'Залитая бетонная лента в опалубке'],
    ['key' => 'slab_poured', 'title' => 'Монолитная плита', 'caption' => 'Поверхность плиты после укладки смеси', 'alt' => 'Монолитная фундаментная плита после бетонирования'],
    ['key' => 'worker_rebar', 'title' => 'Каркас перед заливкой', 'caption' => 'Армирование основания перед приёмом бетона', 'alt' => 'Арматурный каркас фундаментной плиты перед бетонированием'],
    ['key' => 'slab_edge', 'title' => 'Край бетонной плиты', 'caption' => 'Пример готовой бетонной поверхности', 'alt' => 'Боковая грань готовой монолитной бетонной плиты'],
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
        <h2 id="sf-intro-title">Надёжное основание начинается <span>с точной подготовки</span></h2>
        <p class="sf-lead">Заливка фундамента — это не просто доставка бетона на участок. Важны основание, геометрия, опалубка, армирование, закладные и правильная укладка смеси. Каждый этап влияет на работу всей конструкции.</p>
        <p>Помогаем организовать фундаментные работы в согласованном объёме: от осмотра участка и подготовки до бетонирования и завершающих операций. Сначала разбираемся в задаче, затем рассчитываем состав работ и обсуждаем смету.</p>
        <div class="sf-intro-actions">
          <button type="button" class="btn" data-open-callback>Обсудить мой фундамент <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
          <a class="sf-phone-link" href="tel:+79152925564"><?= $icon('chat') ?><span><small>Можно позвонить</small><strong>8 (915) 292-55-64</strong></span></a>
        </div>
      </div>
      <aside class="sf-intro-card">
        <div class="sf-intro-card-top">
          <span class="sf-intro-mark"><?= $icon('shield') ?></span>
          <span class="sf-intro-card-label">ПОДХОД К РАБОТЕ</span>
        </div>
        <h3>Сначала понятный план — потом бетон</h3>
        <ul class="sf-check-list">
          <li><?= $icon('check') ?><span>Уточняем конструкцию и исходные данные</span></li>
          <li><?= $icon('check') ?><span>Согласуем последовательность и границы работ</span></li>
          <li><?= $icon('check') ?><span>Проверяем готовность к бетонированию</span></li>
          <li><?= $icon('check') ?><span>Объясняем, из чего складывается стоимость</span></li>
        </ul>
        <div class="sf-intro-card-foot"><span><?= $icon('ruler') ?></span><p><strong>Бесплатный выезд и замер</strong><small>Москва и Московская область</small></p></div>
      </aside>
    </div>
  </section>

  <div class="sf-quick-nav-wrap">
    <nav class="wrap sf-quick-nav" aria-label="Навигация по странице">
      <a href="<?= $e($pageCurrentPath) ?>#advantages"><?= $icon('shield') ?><span>Наш подход</span></a>
      <a href="<?= $e($pageCurrentPath) ?>#foundation-types"><?= $icon('layers') ?><span>Виды оснований</span></a>
      <a href="<?= $e($pageCurrentPath) ?>#process"><?= $icon('clipboard') ?><span>Этапы работ</span></a>
      <a href="<?= $e($pageCurrentPath) ?>#about"><?= $icon('grid') ?><span>Галерея</span></a>
      <a href="<?= $e($pageCurrentPath) ?>#sf-faq"><?= $icon('chat') ?><span>Вопросы</span></a>
    </nav>
  </div>

  <section class="sf-section sf-advantages" id="advantages" aria-labelledby="sf-advantages-title">
    <div class="wrap">
      <div class="sf-section-head">
        <span class="sf-kicker">НЕ ТОЛЬКО БЕТОН</span>
        <h2 id="sf-advantages-title">Что важно в фундаментных работах</h2>
        <p>Надёжность складывается из последовательности: сначала основание и конструкция, затем армирование и бетон. Мы уделяем внимание не только финальной заливке, но и подготовке к ней.</p>
      </div>
      <div class="sf-benefit-grid">
        <article class="sf-benefit-card"><span class="sf-icon"><?= $icon('ruler') ?></span><h3>Геометрия и отметки</h3><p>Размеры, диагонали, высотные отметки и положение опалубки проверяются до начала бетонирования.</p><span class="sf-card-index">01</span></article>
        <article class="sf-benefit-card"><span class="sf-icon"><?= $icon('grid') ?></span><h3>Армирование по схеме</h3><p>Расположение стержней, соединения и защитный слой должны соответствовать проектным решениям.</p><span class="sf-card-index">02</span></article>
        <article class="sf-benefit-card"><span class="sf-icon"><?= $icon('truck') ?></span><h3>Подготовка подачи бетона</h3><p>Заранее учитываем подъезд, объём, порядок подачи смеси и доступность оборудования на участке.</p><span class="sf-card-index">03</span></article>
        <article class="sf-benefit-card"><span class="sf-icon"><?= $icon('drop') ?></span><h3>Уход после заливки</h3><p>Свежий бетон нужно защищать от пересыхания, осадков и температурных перепадов по условиям работ.</p><span class="sf-card-index">04</span></article>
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
            <span class="sf-order-eyebrow"><i aria-hidden="true"></i> ВАШ ПРОЕКТ НАЧИНАЕТСЯ С ДИАЛОГА</span>
            <h2 id="sf-order-title">Давайте обсудим фундамент для вашего дома</h2>
            <p class="sf-order-lead">Расскажите, что планируете строить. Уточним задачу, обсудим возможный состав работ и поможем понять, какие данные нужны для расчёта.</p>
            <div class="sf-order-benefit-list">
              <div><span class="sf-order-benefit-icon"><?= $icon('ruler') ?></span><span><strong>Бесплатный выезд и замер</strong><small>Москва и Московская область</small></span></div>
              <div><span class="sf-order-benefit-icon"><?= $icon('clipboard') ?></span><span><strong>Понятный состав работ</strong><small>Обсудим этапы и подготовку участка</small></span></div>
              <div><span class="sf-order-benefit-icon"><?= $icon('wallet') ?></span><span><strong>Расчёт по вашему объекту</strong><small>Стоимость после уточнения объёма</small></span></div>
            </div>
            <div class="sf-order-direct">
              <span class="sf-order-direct-icon"><?= $icon('chat') ?></span>
              <span><small>Удобнее поговорить?</small><a href="tel:+79152925564">8 (915) 292-55-64</a></span>
            </div>
            <div class="sf-order-decor-line" aria-hidden="true"></div>
            <span class="sf-order-side-note">От фундамента до кровли — помогаем шаг за шагом</span>
          </div>

          <div class="sf-order-form-card">
            <div class="sf-order-form-card-head">
              <span class="sf-order-form-badge"><?= $icon('check') ?> БЕСПЛАТНАЯ КОНСУЛЬТАЦИЯ</span>
              <h3>Оставьте заявку</h3>
              <p>Заполните короткую форму — заявка поступит на электронную почту. Мы свяжемся с вами по указанному телефону.</p>
            </div>
            <form class="sf-order-form-fields" id="sf-order-form-v2" action="/submit-application.php" method="post" accept-charset="UTF-8" novalidate>
              <input type="hidden" name="form_type" value="foundation">
              <div aria-hidden="true" style="position:absolute!important;left:-10000px!important;top:auto!important;width:1px!important;height:1px!important;overflow:hidden!important"><label>Не заполняйте это поле<input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>
              <label class="sf-form-field">
                <span>Как к вам обращаться <b>*</b></span>
                <input type="text" name="name" autocomplete="name" placeholder="Ваше имя" maxlength="70" required>
              </label>
              <label class="sf-form-field">
                <span>Номер телефона <b>*</b></span>
                <input type="tel" name="phone" autocomplete="tel" inputmode="tel" placeholder="+7 (___) ___-__-__" maxlength="22" required>
              </label>
              <label class="sf-form-field">
                <span>Какой фундамент планируете?</span>
                <select name="foundation">
                  <option value="Пока не определился — нужна консультация">Пока не определился</option>
                  <option value="Ленточный фундамент">Ленточный фундамент</option>
                  <option value="Монолитная плита">Монолитная плита</option>
                  <option value="Ростверк и опоры">Ростверк и опоры</option>
                  <option value="Отдельное бетонное основание">Отдельное бетонное основание</option>
                  <option value="Нужна только заливка бетона">Нужна только заливка бетона</option>
                </select>
              </label>
              <label class="sf-form-field">
                <span>Пара слов о задаче <small>необязательно</small></span>
                <textarea name="details" rows="3" maxlength="700" placeholder="Например: фундамент под дом 8×10 м, участок в Подмосковье..."></textarea>
              </label>
              <label class="sf-form-consent">
                <input type="checkbox" name="agreement" value="1" required>
                <span>Даю согласие на обработку персональных данных по <a href="/privacy/" target="_blank" rel="noopener">Политике обработки персональных данных</a></span>
              </label>
              <button type="submit" class="btn sf-order-submit-v2">
                <span class="sf-order-submit-shine" aria-hidden="true"></span>
                <span>Отправить заявку</span>
                <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
              </button>
              <p class="sf-order-form-status" id="sf-order-form-status" role="status" aria-live="polite"></p>
              <p class="sf-order-form-footnote">После успешной отправки появится подтверждение. Заявка будет направлена на два адреса электронной почты.</p>
            </form>
          </div>
        </div>
      </div>
      
    </div>
  </section>


  <section class="sf-editorial sf-editorial-prep" aria-labelledby="sf-editorial-prep-title">
    <div class="wrap sf-editorial-grid">
      <figure class="sf-editorial-visual">
        <img src="/assets/images/fundament/zalivka-gallery/foundation_formwork.jpg" alt="Фото-пример подготовленной опалубки и контура бетонного фундамента" loading="lazy" decoding="async">
        <figcaption><span>ФОТО-ПРИМЕР</span><strong>Подготовка формы перед бетонированием</strong></figcaption>
        <span class="sf-editorial-photo-mark" aria-hidden="true">01</span>
      </figure>
      <div class="sf-editorial-copy">
        <span class="sf-kicker">ПОДГОТОВКА ДО ПРИЕЗДА БЕТОНА</span>
        <h2 id="sf-editorial-prep-title">Качественная заливка начинается задолго до миксера</h2>
        <p>До подачи смеси участок и конструкция должны быть подготовлены: проверены размеры, выставлены отметки, собрана и раскреплена опалубка. Важны также заранее предусмотренные проходы для коммуникаций и закладные элементы.</p>
        <p>Такой порядок помогает избежать спешки в день бетонирования и не возвращаться к исправлению того, что можно было проверить заранее.</p>
        <div class="sf-editorial-points">
          <span><b>01</b> Контур и высотные отметки</span>
          <span><b>02</b> Устойчивость и геометрия опалубки</span>
          <span><b>03</b> Гильзы и закладные по проекту</span>
        </div>
      </div>
    </div>
  </section>

  <section class="sf-section sf-types" id="foundation-types" aria-labelledby="sf-types-title">
    <div class="wrap">
      <div class="sf-section-head sf-section-head-row">
        <div><span class="sf-kicker">РЕШЕНИЕ ПОД ЗАДАЧУ</span><h2 id="sf-types-title">Какие основания можно выполнить</h2></div>
        <p>Конструкция подбирается не по картинке и не по привычке, а с учётом грунта, нагрузок, архитектуры и инженерного расчёта.</p>
      </div>
      <div class="sf-type-grid">
        <?php foreach ($foundationTypes as $type): ?>
          <article class="sf-type-card">
            <div class="sf-type-card-top"><span class="sf-icon"><?= $icon($type['icon']) ?></span><span class="sf-type-tag"><?= $e($type['tag']) ?></span></div>
            <h3><?= $e($type['title']) ?></h3>
            <p><?= $e($type['text']) ?></p>
          </article>
        <?php endforeach; ?>
      </div>
      <div class="sf-note sf-note-green">
        <?= $icon('clipboard') ?>
        <p><strong>Не уверены, какой фундамент нужен?</strong><br>Опишите будущую постройку и покажите имеющиеся чертежи. Поможем разобраться с составом работ и подскажем, какие исходные данные нужно проверить до начала строительства.</p>
        <button type="button" class="sf-text-button" data-open-callback>Задать вопрос <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
      </div>
    </div>
  </section>


  <section class="sf-editorial sf-editorial-reverse sf-editorial-rebar" aria-labelledby="sf-editorial-rebar-title">
    <div class="wrap sf-editorial-grid">
      <figure class="sf-editorial-visual">
        <img src="/assets/images/fundament/zalivka-gallery/slab_rebar.jpg" alt="Фото-пример арматурной сетки монолитной фундаментной плиты" loading="lazy" decoding="async">
        <figcaption><span>ФОТО-ПРИМЕР</span><strong>Армирование перед укладкой бетонной смеси</strong></figcaption>
        <span class="sf-editorial-photo-mark" aria-hidden="true">02</span>
      </figure>
      <div class="sf-editorial-copy">
        <span class="sf-kicker">ТО, ЧТО ОСТАНЕТСЯ ВНУТРИ БЕТОНА</span>
        <h2 id="sf-editorial-rebar-title">Армирование важно проверить до заливки</h2>
        <p>После бетонирования каркас уже не будет виден. Поэтому до начала укладки смеси проверяют соответствие арматуры проектной схеме, фиксацию стержней, защитный слой, выпуски и расположение закладных.</p>
        <p>Количество и диаметр арматуры, шаг сетки и узлы соединения определяют расчётом. На объекте важно не заменять проектные решения догадками и «типовыми советами».</p>
        <div class="sf-editorial-callout">
          <span aria-hidden="true"><?= $icon('check') ?></span>
          <p><strong>Сначала проверка — затем бетонирование.</strong><small>Это удобная контрольная точка перед тем, как каркас станет скрытым элементом конструкции.</small></p>
        </div>
      </div>
    </div>
  </section>

  <section class="sf-section sf-process" id="process" aria-labelledby="sf-process-title">
    <div class="wrap">
      <div class="sf-section-head">
        <span class="sf-kicker">ПРОЗРАЧНАЯ ПОСЛЕДОВАТЕЛЬНОСТЬ</span>
        <h2 id="sf-process-title">Как проходит заливка фундамента</h2>
        <p>Ниже — типовая логика процесса. Конкретный порядок и состав операций зависят от проекта, типа основания и состояния участка.</p>
      </div>
      <div class="sf-process-grid">
        <?php foreach ($stages as $i => $stage): ?>
          <article class="sf-stage-card">
            <div class="sf-stage-top"><span class="sf-stage-number"><?= str_pad((string) ($i + 1), 2, '0', STR_PAD_LEFT) ?></span><span class="sf-icon"><?= $icon($stage['icon']) ?></span></div>
            <h3><?= $e($stage['title']) ?></h3>
            <p><?= $e($stage['text']) ?></p>
            <small><?= $e($stage['detail']) ?></small>
          </article>
        <?php endforeach; ?>
      </div>
      <div class="sf-process-foot">
        <span class="sf-process-foot-icon"><?= $icon('check') ?></span>
        <div><strong>Контроль до заливки экономит время после неё</strong><p>Перед укладкой бетона важно убедиться, что подготовка, опалубка, арматура и закладные готовы и соответствуют согласованным решениям.</p></div>
      </div>
    </div>
  </section>


  <section class="sf-editorial-banner" aria-labelledby="sf-editorial-pour-title">
    <div class="sf-editorial-banner-image">
      <img src="/assets/images/fundament/zalivka-gallery/pouring_concrete.jpg" alt="Фото-пример укладки бетонной смеси при устройстве монолитного основания" loading="lazy" decoding="async">
      <span>ФОТО-ПРИМЕР · БЕТОНИРОВАНИЕ</span>
    </div>
    <div class="sf-editorial-banner-copy">
      <span class="sf-kicker">ВАЖЕН КАЖДЫЙ ЭТАП</span>
      <h2 id="sf-editorial-pour-title">Залить — не значит просто заполнить опалубку</h2>
      <p>Во время бетонирования важно организовать подачу смеси, укладку, уплотнение и выравнивание с учётом конструкции и условий на площадке. После этого бетону необходим правильный уход и защита в период твердения.</p>
      <a href="<?= $e($pageCurrentPath) ?>#process" class="sf-inline-link">Посмотреть последовательность работ <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></a>
    </div>
  </section>

  <section class="sf-section sf-quality" aria-labelledby="sf-quality-title">
    <div class="wrap sf-quality-grid">
      <div class="sf-quality-copy">
        <span class="sf-kicker">КОНТРОЛЬНЫЕ ТОЧКИ</span>
        <h2 id="sf-quality-title">Что проверяют до и после бетонирования</h2>
        <p>Даже качественная бетонная смесь не исправит ошибки в подготовке. Поэтому важные параметры проверяют поэтапно, а спорные решения сверяют с проектом.</p>
        <a class="sf-inline-link" href="<?= $e($pageCurrentPath) ?>#process">Посмотреть этапы работ <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></a>
      </div>
      <div class="sf-quality-list">
        <div class="sf-quality-item"><span><?= $icon('ruler') ?></span><div><strong>Размеры и уровни</strong><small>Ширина, высота, диагонали, отметки и положение конструкции.</small></div></div>
        <div class="sf-quality-item"><span><?= $icon('grid') ?></span><div><strong>Арматурный каркас</strong><small>Схема, фиксация, защитный слой, выпуски и закладные.</small></div></div>
        <div class="sf-quality-item"><span><?= $icon('layers') ?></span><div><strong>Основание и опалубка</strong><small>Подготовка, уплотнение, устойчивость и герметичность формы.</small></div></div>
        <div class="sf-quality-item"><span><?= $icon('drop') ?></span><div><strong>Бетон и уход</strong><small>Соответствие смеси задаче, уплотнение и защита в период твердения.</small></div></div>
      </div>
    </div>
  </section>

  <section class="sf-section sf-gallery-section" id="about" aria-labelledby="sf-gallery-title">
    <div class="wrap">
      <div class="sf-section-head sf-gallery-heading">
        <div><span class="sf-kicker">ВИЗУАЛЬНЫЕ ПРИМЕРЫ</span><h2 id="sf-gallery-title">Фундаментные работы — от подготовки до готовой конструкции</h2></div>
        <p>Посмотрите на разные этапы устройства основания: армирование, опалубку, укладку смеси и готовые бетонные элементы.</p>
      </div>
      <div class="sf-gallery" data-sf-gallery>
        <div class="sf-gallery-toolbar">
          <span class="sf-gallery-count"><strong data-sf-current>01–03</strong><span> / <?= count($gallery) ?> фото</span></span>
          <div class="sf-gallery-controls">
            <button type="button" data-sf-prev aria-label="Предыдущие фотографии"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m15 5-7 7 7 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
            <button type="button" data-sf-next aria-label="Следующие фотографии"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m9 5 7 7-7 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
          </div>
        </div>
        <div class="sf-gallery-track" data-sf-track tabindex="0" aria-label="Галерея фотографий фундаментных работ">
          <?php foreach ($gallery as $i => $photo): ?>
            <article class="sf-gallery-card">
              <button type="button" class="sf-gallery-open" data-sf-open="<?= (int) $i ?>" aria-label="Открыть фото: <?= $e($photo['title']) ?>">
                <span class="sf-gallery-image"><img src="<?= $e($galleryImagePaths[$photo['key']] ?? '') ?>" alt="<?= $e($photo['alt']) ?>" loading="<?= $i < 3 ? 'eager' : 'lazy' ?>" decoding="async" <?= $i === 0 ? 'fetchpriority="high"' : '' ?>><span class="sf-gallery-zoom" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.3" stroke="currentColor" stroke-width="1.8"/><path d="m15.4 15.4 4.7 4.7" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg></span></span>
                <span class="sf-gallery-card-copy"><small><?= str_pad((string) ($i + 1), 2, '0', STR_PAD_LEFT) ?> / <?= count($gallery) ?></small><strong><?= $e($photo['title']) ?></strong><span><?= $e($photo['caption']) ?></span></span>
              </button>
            </article>
          <?php endforeach; ?>
        </div>
        <div class="sf-gallery-progress"><span data-sf-progress></span></div>
        <div class="sf-gallery-foot"><p>Перетаскивайте фотографии мышью или пальцем — либо листайте стрелками.</p><span><?= $icon('grid') ?> <strong>Открыть фото целиком</strong> — нажмите на карточку</span></div>
      </div>
      <p class="sf-gallery-disclaimer">Фотографии найдены через Яндекс.Картинки и опубликованы в открытых материалах Яндекс Услуг. Это иллюстрации строительных решений и этапов, а не подтверждённые объекты компании «Ремстрой». <a href="https://uslugi.yandex.ru/213-moscow/category?text=%D0%B7%D0%B0%D0%BB%D0%B8%D0%B2%D0%BA%D0%B0+%D0%BB%D0%B5%D0%BD%D1%82%D0%BE%D1%87%D0%BD%D0%BE%D0%B3%D0%BE+%D1%84%D1%83%D0%BD%D0%B4%D0%B0%D0%BC%D0%B5%D0%BD%D1%82%D0%B0+%D0%BF%D0%BE%D0%B4+%D0%B3%D0%B0%D1%80%D0%B0%D0%B6" target="_blank" rel="noopener noreferrer">Источник публикаций на Яндекс Услугах</a>. Для настоящего портфолио лучше заменить подборку фотографиями ваших объектов.</p>
    </div>
  </section>

  <dialog class="sf-lightbox" data-sf-lightbox aria-label="Просмотр фотографии">
    <div class="sf-lightbox-head"><span data-sf-lightbox-count>01 / <?= count($gallery) ?></span><button type="button" data-sf-close aria-label="Закрыть просмотр"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button></div>
    <div class="sf-lightbox-stage">
      <button type="button" data-sf-light-prev aria-label="Предыдущее фото"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m15 5-7 7 7 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
      <img src="" alt="" data-sf-light-image>
      <button type="button" data-sf-light-next aria-label="Следующее фото"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m9 5 7 7-7 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
    </div>
    <p class="sf-lightbox-caption" data-sf-light-caption></p>
  </dialog>

  <section class="sf-section sf-estimate" aria-labelledby="sf-estimate-title">
    <div class="wrap sf-estimate-grid">
      <div>
        <span class="sf-kicker">ПОНЯТНАЯ СМЕТА</span>
        <h2 id="sf-estimate-title">Из чего складывается стоимость</h2>
        <p>Цена зависит не только от кубатуры бетона. Чтобы расчёт отражал реальные условия участка, учитываем весь согласованный объём работ.</p>
        <div class="sf-estimate-list">
          <div><?= $icon('layers') ?><span><strong>Тип и размеры</strong><small>Лента, плита, ростверк, высота и конфигурация.</small></span></div>
          <div><?= $icon('shovel') ?><span><strong>Участок и подготовка</strong><small>Грунт, перепады, вода, земляные работы и уплотнение.</small></span></div>
          <div><?= $icon('grid') ?><span><strong>Арматура и опалубка</strong><small>Объём металла, схема каркаса, материалы и крепление.</small></span></div>
          <div><?= $icon('truck') ?><span><strong>Бетон и доставка</strong><small>Марка смеси по проекту, объём, расстояние и способ подачи.</small></span></div>
          <div><?= $icon('calendar') ?><span><strong>Условия и сроки</strong><small>Сезон, доступ техники, график и дополнительные операции.</small></span></div>
        </div>
      </div>
      <aside class="sf-estimate-card">
        <div class="sf-estimate-photo"><img src="/assets/images/fundament/zalivka-gallery/slab_poured.png" alt="Фото-пример монолитной бетонной плиты после укладки смеси" loading="lazy" decoding="async"><span>ФОТО-ПРИМЕР</span></div>
        <span class="sf-estimate-card-icon"><?= $icon('wallet') ?></span>
        <span class="sf-estimate-eyebrow">РАССЧИТАЕМ ПО ВАШЕМУ ОБЪЕКТУ</span>
        <h3>Без цены «на глаз»</h3>
        <p>Покажите проект или расскажите о будущей постройке. Уточним исходные данные, объём и состав работ, после чего обсудим смету.</p>
        <button type="button" class="btn sf-estimate-button" data-open-callback>Заказать расчёт <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
        <div class="sf-estimate-free"><?= $icon('ruler') ?><span><strong>Бесплатный выезд и замер</strong><small>по Москве и Московской области</small></span></div>
      </aside>
    </div>
  </section>

  <section class="sf-section sf-faq-section" id="sf-faq" aria-labelledby="sf-faq-title">
    <div class="wrap sf-faq-grid">
      <div class="sf-faq-aside">
        <span class="sf-kicker">ОТВЕЧАЕМ ПО ДЕЛУ</span>
        <h2 id="sf-faq-title">Частые вопросы о заливке фундамента</h2>
        <p>Собрали вопросы, которые обычно возникают до начала работ. Если ситуация нестандартная, лучше обсудить её по проекту и условиям участка.</p>
        <div class="sf-faq-contact"><?= $icon('chat') ?><div><strong>Не нашли ответ?</strong><span>Задайте вопрос специалисту</span><button type="button" data-open-callback>Связаться с нами <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button></div></div>
      </div>
      <div class="sf-faq-list">
        <?php foreach ($faqs as $i => $faq): ?>
          <details class="sf-faq-item" <?= $i === 0 ? 'open' : '' ?>>
            <summary><span><?= str_pad((string) ($i + 1), 2, '0', STR_PAD_LEFT) ?></span><strong><?= $e($faq['q']) ?></strong><svg class="sf-faq-toggle-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/><path class="sf-faq-toggle-vertical" d="M12 5v14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></summary>
            <div class="sf-faq-answer"><p><?= $e($faq['a']) ?></p></div>
          </details>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  
  <div class="wrap">
    <div class="sf-bottom-links"><a href="/uslugi/fundamentnye-raboty/"><svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M19 12H5m6-6-6 6 6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg> Все фундаментные работы</a><a href="/uslugi/">Каталог услуг <svg class="sf-inline-arrow-icon" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></a></div>
  </div>
</main>
<?php require APP_ROOT . '/includes/footer.php'; ?>
<?php require APP_ROOT . '/includes/after-footer.php'; ?>
<script id="sf-gallery-interactions">
(function(){
  var root=document.querySelector('[data-sf-gallery]');
  if(!root || root.dataset.ready==='1') return;
  root.dataset.ready='1';
  var track=root.querySelector('[data-sf-track]');
  var cards=Array.prototype.slice.call(root.querySelectorAll('.sf-gallery-card'));
  var prev=root.querySelector('[data-sf-prev]');
  var next=root.querySelector('[data-sf-next]');
  var current=root.querySelector('[data-sf-current]');
  var progress=root.querySelector('[data-sf-progress]');
  var dialog=document.querySelector('[data-sf-lightbox]');
  var lightImage=dialog&&dialog.querySelector('[data-sf-light-image]');
  var lightCaption=dialog&&dialog.querySelector('[data-sf-light-caption]');
  var lightCount=dialog&&dialog.querySelector('[data-sf-lightbox-count]');
  var lightIndex=0;
  if(!track || !cards.length) return;
  function step(){
    var first=cards[0],style=getComputedStyle(track);
    return first.getBoundingClientRect().width+(parseFloat(style.columnGap)||parseFloat(style.gap)||0);
  }
  function update(){
    var max=Math.max(0,track.scrollWidth-track.clientWidth);
    var unit=step()||1;
    var start=Math.min(cards.length,Math.max(1,Math.floor((track.scrollLeft+unit*.15)/unit)+1));
    var visible=Math.max(1,Math.round(track.clientWidth/unit));
    if(current) current.textContent=String(start).padStart(2,'0')+'–'+String(Math.min(cards.length,start+visible-1)).padStart(2,'0');
    if(progress) progress.style.width=(max?Math.min(100,track.scrollLeft/max*100):100)+'%';
    if(prev) prev.disabled=track.scrollLeft<=3;
    if(next) next.disabled=track.scrollLeft>=max-3;
  }
  function move(direction){
    track.scrollBy({left:step()*direction,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
  }
  prev&&prev.addEventListener('click',function(){move(-1);});
  next&&next.addEventListener('click',function(){move(1);});
  track.addEventListener('scroll',function(){requestAnimationFrame(update);},{passive:true});
  window.addEventListener('resize',update,{passive:true});
  if('ResizeObserver' in window) new ResizeObserver(update).observe(track);

  var dragState=null;
  var ignoreClickUntil=0;
  track.addEventListener('pointerdown',function(event){
    if(event.pointerType==='mouse' && event.button!==0) return;
    dragState={id:event.pointerId,x:event.clientX,y:event.clientY,scroll:track.scrollLeft,lastX:event.clientX,lastTime:performance.now(),velocity:0,active:false};
  });
  document.addEventListener('pointermove',function(event){
    if(!dragState || event.pointerId!==dragState.id) return;
    var dx=event.clientX-dragState.x,dy=event.clientY-dragState.y;
    if(!dragState.active){
      if(Math.max(Math.abs(dx),Math.abs(dy))<6) return;
      if(Math.abs(dy)>Math.abs(dx)){dragState=null;return;}
      dragState.active=true;track.classList.add('is-dragging');
      track.style.scrollSnapType='none';track.style.scrollBehavior='auto';
    }
    if(dragState.active){
      if(event.cancelable) event.preventDefault();
      track.scrollLeft=dragState.scroll-dx;
      var now=performance.now(),elapsed=Math.max(1,now-dragState.lastTime);
      dragState.velocity=(event.clientX-dragState.lastX)/elapsed;
      dragState.lastX=event.clientX;dragState.lastTime=now;
    }
  },{passive:false});
  function finishDrag(event){
    if(!dragState || event.pointerId!==dragState.id) return;
    var state=dragState;dragState=null;
    if(!state.active) return;
    ignoreClickUntil=Date.now()+220;track.classList.remove('is-dragging');
    track.style.scrollSnapType='';track.style.scrollBehavior='';
    var max=Math.max(0,track.scrollWidth-track.clientWidth);
    var target=Math.max(0,Math.min(max,track.scrollLeft-state.velocity*150));
    track.scrollTo({left:target,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
  }
  document.addEventListener('pointerup',finishDrag);
  document.addEventListener('pointercancel',finishDrag);
  track.addEventListener('click',function(event){
    if(Date.now()<ignoreClickUntil){event.preventDefault();event.stopImmediatePropagation();}
  },true);
  track.addEventListener('dragstart',function(event){event.preventDefault();});
  function showPhoto(index){
    if(!dialog || !lightImage) return;
    lightIndex=(index+cards.length)%cards.length;
    var button=cards[lightIndex].querySelector('[data-sf-open]');
    var img=button&&button.querySelector('img');
    var title=cards[lightIndex].querySelector('.sf-gallery-card-copy strong');
    var caption=cards[lightIndex].querySelector('.sf-gallery-card-copy span');
    if(!img) return;
    lightImage.src=img.currentSrc||img.src;
    lightImage.alt=img.alt||'Фото-пример фундаментных работ';
    if(lightCaption) lightCaption.textContent=(title?title.textContent+' — ':'')+(caption?caption.textContent:'');
    if(lightCount) lightCount.textContent=String(lightIndex+1).padStart(2,'0')+' / '+String(cards.length).padStart(2,'0');
  }
  root.addEventListener('click',function(event){
    var button=event.target.closest('[data-sf-open]');
    if(!button || !root.contains(button) || !dialog) return;
    event.preventDefault();
    showPhoto(Number(button.getAttribute('data-sf-open'))||0);
    if(!dialog.open) dialog.showModal();
  });
  function lightMove(direction){showPhoto(lightIndex+direction);}
  var close=dialog&&dialog.querySelector('[data-sf-close]');
  var lightPrev=dialog&&dialog.querySelector('[data-sf-light-prev]');
  var lightNext=dialog&&dialog.querySelector('[data-sf-light-next]');
  close&&close.addEventListener('click',function(){dialog.close();});
  lightPrev&&lightPrev.addEventListener('click',function(){lightMove(-1);});
  lightNext&&lightNext.addEventListener('click',function(){lightMove(1);});
  dialog&&dialog.addEventListener('click',function(event){
    if(event.target===dialog) dialog.close();
  });
  dialog&&dialog.addEventListener('keydown',function(event){
    if(event.key==='ArrowLeft'){event.preventDefault();lightMove(-1);}
    if(event.key==='ArrowRight'){event.preventDefault();lightMove(1);}
  });
  update();
})();
</script>

<script id="sf-order-form-v2-interactions">
(function(){
  var form=document.getElementById('sf-order-form-v2');
  if(!form || form.dataset.ready==='1') return;
  form.dataset.ready='1';
  var status=document.getElementById('sf-order-form-status');
  var phoneField=form.querySelector('input[name="phone"]');
  if(phoneField) phoneField.addEventListener('input',function(){this.setCustomValidity('');});
  form.addEventListener('submit',function(event){
    if(!form.reportValidity()){event.preventDefault();return;}
    var phoneInput=form.querySelector('input[name="phone"]');
    var digits=phoneInput ? phoneInput.value.replace(/[^0-9]/g,'') : '';
    if(phoneInput && (digits.length<10 || digits.length>15)){
      event.preventDefault();
      phoneInput.setCustomValidity('Введите номер телефона с кодом страны или города.');
      phoneInput.reportValidity();
      return;
    }
    if(phoneInput) phoneInput.setCustomValidity('');
    var submit=form.querySelector('button[type="submit"]');
    if(submit){submit.disabled=true;submit.setAttribute('aria-busy','true');}
    if(status) status.textContent='Отправляем заявку…';
  });
})();
</script>

</body>
</html>
