import os,sys,json,hashlib
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

client=SiteFilesApiClient.from_environment()
artifacts=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
backup=artifacts/"pre-change-backup"
backup.mkdir(parents=True,exist_ok=True)

existing_files=[
    "uslugi/krovelnye-raboty/remont-protechek/index.php",
    "submit-application.php",
    "includes/head.php",
]
originals={}
for rel in existing_files:
    raw=client.read_bytes(rel)
    originals[rel]=raw
    (backup/rel.replace("/","__")).write_bytes(raw)
# Recover the exact pre-canonical head from the immediately preceding canonical-only change.
head_backup_path=backup/"includes__head.php"
head_backup_text=originals["includes/head.php"].decode("utf-8-sig").replace("\r\n","\n").replace("\r","\n")
canonical_backup_block="""<?php if (isset($pageCanonicalUrl) && is_string($pageCanonicalUrl) && $pageCanonicalUrl !== ''): ?>
<link rel="canonical" href="<?= htmlspecialchars($pageCanonicalUrl, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?>">
<?php endif; ?>"""
head_backup_text=head_backup_text.replace("\n"+canonical_backup_block+"\n","\n")
head_backup_path.write_bytes(head_backup_text.encode("utf-8"))
# Original route wrapper was replaced in the previous interrupted attempt.
original_route="""<?php
declare(strict_types=1);
require_once dirname(__DIR__, 3) . '/includes/bootstrap.php';
$servicePageType = 'service';
$serviceCategorySlug = 'krovelnye-raboty';
$serviceSlug = 'remont-protechek';
require APP_ROOT . '/pages/service-placeholder.php';
"""
(backup/"uslugi__krovelnye-raboty__remont-protechek__index.php").write_bytes(original_route.encode("utf-8"))

# Do not overwrite any new page-specific files if this deployment was interrupted.
page_path="pages/service-remont-protechek.php"
css_path="assets/css/service-remont-protechek.css"
js_path="assets/js/service-remont-protechek.js"
for directory in ["pages","assets/css","assets/js"]:
    client.list_dir(directory,limit=5)

# Add a canonical link to the common head only when a page explicitly provides one.
head=originals["includes/head.php"].decode("utf-8-sig")
canonical_block="""<?php if (isset($pageCanonicalUrl) && is_string($pageCanonicalUrl) && $pageCanonicalUrl !== ''): ?>
<link rel="canonical" href="<?= htmlspecialchars($pageCanonicalUrl, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8') ?>">
<?php endif; ?>"""
if "pageCanonicalUrl" not in head:
    head_end=head.lower().rfind("</head>")
    if head_end<0:
        raise RuntimeError("Cannot locate closing </head> in includes/head.php")
    head=head[:head_end]+"\n"+canonical_block+"\n"+head[head_end:]
# Keep the existing route and extend it to require one dedicated, service-specific page.
route="""<?php
declare(strict_types=1);
require_once dirname(__DIR__, 3) . '/includes/bootstrap.php';
require APP_ROOT . '/pages/service-remont-protechek.php';
"""
# Extend the existing, server-side endpoint with a strict service-catalog lookup.
endpoint=originals["submit-application.php"].decode("utf-8-sig").replace("\r\n","\n").replace("\r","\n")
old_types="""$formType=clean_application_value($_POST['form_type']??'',24);
if(!in_array($formType,['callback','foundation'],true)){"""
new_types="""$formType=clean_application_value($_POST['form_type']??'',24);
if(!in_array($formType,['callback','foundation','service'],true)){"""
if endpoint.count(old_types)!=1:
    raise RuntimeError("Expected unique form-type validation block in submit-application.php")
endpoint=endpoint.replace(old_types,new_types,1)

old_branch="""if($formType==='callback'){
    $typeValue=clean_application_value($_POST['service']??'Нужна консультация',120);
    if(!in_array($typeValue,$serviceOptions,true)) $typeValue='Нужна консультация';
    $requestTitle='Обратный звонок / консультация';
    $typeLabel='Направление работ';
    $details='';
}else{
    $typeValue=clean_application_value($_POST['foundation']??$foundationOptions[0],120);
    if(!in_array($typeValue,$foundationOptions,true)) $typeValue=$foundationOptions[0];
    $requestTitle='Заливка фундаментов';
    $typeLabel='Тип основания';
}"""
new_branch="""if($formType==='callback'){
    $typeValue=clean_application_value($_POST['service']??'Нужна консультация',120);
    if(!in_array($typeValue,$serviceOptions,true)) $typeValue='Нужна консультация';
    $requestTitle='Обратный звонок / консультация';
    $typeLabel='Направление работ';
    $details='';
}elseif($formType==='service'){
    $submittedCategorySlug=clean_application_value($_POST['service_category']??'',80);
    $submittedServiceSlug=clean_application_value($_POST['service_slug']??'',80);
    $catalog=require APP_ROOT.'/includes/service-catalog.php';
    $matchedCategory=null;
    $matchedService=null;
    foreach($catalog as $catalogCategory){
        if(($catalogCategory['slug']??'')!==$submittedCategorySlug) continue;
        $matchedCategory=$catalogCategory;
        foreach(($catalogCategory['services']??[]) as $catalogService){
            if(($catalogService['slug']??'')===$submittedServiceSlug){
                $matchedService=$catalogService;
                break;
            }
        }
        break;
    }
    if(!is_array($matchedCategory)||!is_array($matchedService)){
        render_application_response(422,'Не удалось проверить услугу','Обновите страницу и отправьте заявку ещё раз.','/uslugi/');
    }
    $typeValue=(string)$matchedCategory['title'].' / '.(string)$matchedService['title'];
    $requestTitle=(string)$matchedService['title'];
    $typeLabel='Услуга';
}else{
    $typeValue=clean_application_value($_POST['foundation']??$foundationOptions[0],120);
    if(!in_array($typeValue,$foundationOptions,true)) $typeValue=$foundationOptions[0];
    $requestTitle='Заливка фундаментов';
    $typeLabel='Тип основания';
}"""
if endpoint.count(old_branch)!=1:
    raise RuntimeError("Expected unique callback/foundation routing block in submit-application.php")
endpoint=endpoint.replace(old_branch,new_branch,1)
page = r'''<?php
declare(strict_types=1);

$pageMetaTitle = 'Ремонт протечек кровли в Москве и области — Servis-Remstroi';
$pageMetaDescription = 'Поиск причины протечки и ремонт кровельных узлов: крепёж, стыки, примыкания, ендовы и водоотвод. Осмотр кровли, согласование состава работ и расчёт по объекту.';
$pageCanonicalUrl = 'https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/';
$pageStylesheet = '/assets/css/service-remont-protechek.css';
$pageHeroTitle = 'Ремонт протечек';
$pageHeroBreadcrumbs = [
    ['label' => 'Услуги', 'url' => '/uslugi/'],
    ['label' => 'Кровельные работы', 'url' => '/uslugi/krovelnye-raboty/'],
];

$e = static function ($value): string {
    return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
};
$pagePath = '/uslugi/krovelnye-raboty/remont-protechek/';

$icon = static function (string $name): string {
    $paths = [
        'search' => '<circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 5 5"/>',
        'drop' => '<path d="M12 3S5.5 10 5.5 14.5a6.5 6.5 0 0 0 13 0C18.5 10 12 3 12 3Z"/><path d="M9 15.5a3 3 0 0 0 3 3"/>',
        'shield' => '<path d="M12 3 20 6v5.5c0 5-3.4 8.2-8 10.5-4.6-2.3-8-5.5-8-10.5V6l8-3Z"/><path d="m8.5 12 2.2 2.2 4.8-5"/>',
        'layers' => '<path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 12 9 5 9-5M3 16l9 5 9-5"/>',
        'ruler' => '<path d="m4 16 12-12 5 5L9 21l-5-5Z"/><path d="m13 7 3 3M10 10l2 2M7 13l3 3"/>',
        'clipboard' => '<rect x="5" y="5" width="14" height="16" rx="2"/><path d="M9 5V4a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v1M8 11h8M8 15h8"/>',
        'wrench' => '<path d="M14.5 6.5a5 5 0 0 0-6.7 6.7L3 18l3 3 4.8-4.8a5 5 0 0 0 6.7-6.7l-3 3-3-3 3-3Z"/>',
        'wallet' => '<rect x="3" y="6" width="18" height="15" rx="2"/><path d="M3 9V7a2 2 0 0 1 2-2h13M15 14h6M16.5 14h.1"/>',
        'check' => '<path d="m5 12 4.2 4.2L19 6.5"/>',
        'arrow' => '<path d="M4 12h16M13 5l7 7-7 7"/>',
        'home' => '<path d="m3 11 9-8 9 8M5 10v11h14V10M9 21v-7h6v7"/>',
    ];
    $content = $paths[$name] ?? $paths['check'];
    return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'.$content.'</svg>';
};

$advantages = [
    ['icon'=>'search','title'=>'Сначала находим причину','text'=>'Осматриваем покрытие и узлы, через которые вода может попадать под кровлю. Не ограничиваемся местом, где появилось пятно внутри дома.'],
    ['icon'=>'layers','title'=>'Учитываем устройство крыши','text'=>'Способ ремонта зависит от покрытия, основания, подкровельного слоя и конкретного узла. Универсальная замазка подходит не для каждой ситуации.'],
    ['icon'=>'shield','title'=>'Согласуем границы работ','text'=>'Объясняем, что можно восстановить локально, а где обнаружены повреждения, требующие отдельного ремонта или замены элементов.'],
    ['icon'=>'clipboard','title'=>'Понятный объём и смета','text'=>'Разбираем доступ к месту ремонта, материалы, дополнительные операции и факторы, влияющие на стоимость.'],
];

$stages = [
    ['title'=>'Уточняем симптомы','text'=>'Когда появляется вода, при каком направлении дождя, в какой комнате и на каком участке потолка заметны следы. Эти сведения помогают подготовить осмотр.'],
    ['title'=>'Осматриваем кровлю','text'=>'Проверяем покрытие, крепёж, стыки, конёк, ендовы, примыкания к стенам и трубам, проходки и состояние водоотвода.'],
    ['title'=>'Проверяем подкровельную часть','text'=>'При безопасном доступе осматриваем чердак или доступные внутренние участки: следы влаги, подкровельную мембрану, обрешётку и соседние элементы.'],
    ['title'=>'Определяем вариант ремонта','text'=>'Разделяем локальный дефект и системную проблему. Подбираем совместимый способ восстановления с учётом материала покрытия и состояния узла.'],
    ['title'=>'Выполняем согласованные работы','text'=>'Меняем повреждённые или изношенные элементы, восстанавливаем крепления, стыки и примыкания в пределах согласованной сметы.'],
    ['title'=>'Проверяем результат','text'=>'Осматриваем отремонтированный узел, крепёж, нахлёсты и путь отвода воды. Объясняем, какие участки требуют дальнейшего наблюдения или отдельного ремонта.'],
];

$faqs = [
    ['q'=>'Почему вода появляется не прямо под местом протечки?','a'=>'Вода может пройти по подкровельной мембране, обрешётке, стропильной детали или внутренней поверхности покрытия и выйти в другом месте. Поэтому точку пятна на потолке нельзя автоматически считать местом повреждения кровли.'],
    ['q'=>'Почему крыша протекает только при косом дожде или сильном ветре?','a'=>'При ветровом дожде вода может попадать в стык или примыкание с направления, при котором обычный дождь туда почти не попадает. Важно сообщить, при какой погоде проявляется проблема, и проверить соответствующий узел.'],
    ['q'=>'Можно ли просто промазать место протечки герметиком?','a'=>'Иногда герметик является частью ремонта конкретного узла, но не универсальным способом. Если причина — повреждённый крепёж, трещина покрытия, неверный нахлёст или неисправный фартук примыкания, нужно восстановить сам узел, а не только закрыть видимый след.'],
    ['q'=>'Нужно ли менять всю кровлю из-за одной протечки?','a'=>'Не всегда. Если дефект локальный, а покрытие и подкровельный слой в остальном сохранны, может быть достаточно ремонта отдельного участка. При множественных протечках, большой коррозии, хрупком покрытии или повреждении основания потребуется более широкий объём работ.'],
    ['q'=>'Что сфотографировать перед обращением?','a'=>'Полезны общий вид крыши с земли, участок покрытия, где предполагается проблема, следы воды внутри и доступная часть чердака. Не поднимайтесь на мокрую или заснеженную крышу ради фотографии — достаточно безопасных кадров с земли или из помещения.'],
    ['q'=>'Можно ли ремонтировать крышу во время дождя?','a'=>'Для диагностики иногда важно понять, как вода попадает внутрь во время осадков. Но сами наружные ремонтные операции зависят от безопасных погодных условий и требований к материалам: многие герметизирующие составы наносят только на подходящее сухое основание.'],
    ['q'=>'Как отличить протечку от конденсата?','a'=>'Важны сезонность, влажность, вентиляция подкровельного пространства, расположение пятен и их связь с осадками. Следы влаги могут возникать не только из-за повреждения покрытия, поэтому при осмотре нужно учитывать и внутреннюю конструкцию крыши.'],
    ['q'=>'От чего зависит стоимость ремонта протечки?','a'=>'На смету влияют высота и уклон крыши, тип покрытия, доступ к узлу, количество повреждений, состояние подкровельного слоя и необходимость менять элементы обрешётки, фартуки, крепёж или водосток. Точный состав работ можно определить после осмотра.'],
    ['q'=>'Что делать, если протекает возле дымохода или трубы?','a'=>'Нужно проверить примыкание по периметру проходки, фартук, соседние листы покрытия и подкровельный слой. Конкретный способ зависит от конструкции трубы, кровельного материала и состояния примыкания.'],
];

$gallery = [
    ['id'=>68,'src'=>'/assets/images/portfolio/our-works/thumbs/photo-068.webp','full'=>'/assets/images/portfolio/our-works/full/photo-068.webp','alt'=>'Фото-пример металлического кровельного покрытия на скате дома','title'=>'Металлическое покрытие','caption'=>'Фото-пример кровельного ската','width'=>1205,'height'=>1600],
    ['id'=>174,'src'=>'/assets/images/portfolio/our-works/thumbs/photo-174.webp','full'=>'/assets/images/portfolio/our-works/full/photo-174.webp','alt'=>'Фото-пример конструкции кровельного ската с обрешёткой','title'=>'Обрешётка кровли','caption'=>'Фото-пример конструкции ската','width'=>960,'height'=>1280],
    ['id'=>179,'src'=>'/assets/images/portfolio/our-works/thumbs/photo-179.webp','full'=>'/assets/images/portfolio/our-works/full/photo-179.webp','alt'=>'Фото-пример крупного плана кровельного покрытия','title'=>'Детали покрытия','caption'=>'Фото-пример поверхности кровли','width'=>720,'height'=>1280],
    ['id'=>249,'src'=>'/assets/images/portfolio/our-works/thumbs/photo-249.webp','full'=>'/assets/images/portfolio/our-works/full/photo-249.webp','alt'=>'Фото-пример работ на скате металлической кровли','title'=>'Работа на скате','caption'=>'Фото-пример кровельных работ','width'=>1280,'height'=>960],
    ['id'=>252,'src'=>'/assets/images/portfolio/our-works/thumbs/photo-252.webp','full'=>'/assets/images/portfolio/our-works/full/photo-252.webp','alt'=>'Фото-пример подкровельного слоя и элементов конструкции','title'=>'Подкровельный слой','caption'=>'Фото-пример кровельного узла','width'=>960,'height'=>1280],
];

$related = [
    ['title'=>'Кровельные работы','text'=>'Все услуги направления','url'=>'/uslugi/krovelnye-raboty/'],
    ['title'=>'Полная замена кровли','text'=>'Когда локального ремонта уже недостаточно','url'=>'/uslugi/krovelnye-raboty/polnaya-zamena-krovli/'],
    ['title'=>'Ремонт стропильной системы','text'=>'Для повреждений несущих элементов крыши','url'=>'/uslugi/krovelnye-raboty/remont-stropilnoy-sistemy/'],
    ['title'=>'Водостоки и кровельные элементы','text'=>'Водоотвод и узлы крыши','url'=>'/uslugi/krovelnye-raboty/vodostoki-i-krovelnye-elementy/'],
    ['title'=>'Металлочерепица и профнастил','text'=>'Покрытия и особенности монтажа','url'=>'/uslugi/krovelnye-raboty/metallocherepitsa-i-profnastil/'],
];
?>
<!doctype html>
<html lang="ru">
<?php require APP_ROOT . '/includes/head.php'; ?>
<body>
<?php require APP_ROOT . '/includes/header.php'; ?>
<main class="sr-page" id="top">
  <?php require APP_ROOT . '/includes/page-hero.php'; ?>

  <section class="sr-intro sr-section" aria-labelledby="sr-intro-title">
    <div class="wrap sr-intro-grid">
      <div class="sr-intro-copy">
        <span class="sr-kicker">КРОВЕЛЬНЫЕ РАБОТЫ · ДИАГНОСТИКА И ВОССТАНОВЛЕНИЕ</span>
        <h2 id="sr-intro-title">Найти путь воды — <span>первый шаг к сухому дому</span></h2>
        <p class="sr-lead">Протечка кровли не всегда находится там, где на потолке появилось мокрое пятно. Вода может пройти по стыку, подкровельному слою или элементам конструкции и проявиться в стороне от места, через которое она попала внутрь.</p>
        <p>Поэтому ремонт начинаем с осмотра покрытия и связанных с ним узлов: крепежа, нахлёстов, конька, ендов, примыканий к трубам и стенам, проходок и водоотвода. Важно определить причину, а затем выбрать подходящий для данного материала вариант восстановления.</p>
        <div class="sr-intro-actions">
          <a class="sr-button" href="#contacts">Обсудить протечку <?= $icon('arrow') ?></a>
          <a class="sr-phone-link" href="tel:+79152925564"><span class="sr-phone-icon"><?= $icon('clipboard') ?></span><span><small>Можно позвонить</small><strong>8 (915) 292-55-64</strong></span></a>
        </div>
      </div>
      <aside class="sr-intro-card">
        <div class="sr-intro-card-top"><span class="sr-intro-mark"><?= $icon('shield') ?></span><span>ПОДХОД К РАБОТЕ</span></div>
        <h3>Сначала причина — затем способ ремонта</h3>
        <ul class="sr-check-list">
          <li><?= $icon('check') ?><span>Осматриваем покрытие и уязвимые узлы</span></li>
          <li><?= $icon('check') ?><span>Учитываем материал и устройство крыши</span></li>
          <li><?= $icon('check') ?><span>Отделяем локальный дефект от системной проблемы</span></li>
          <li><?= $icon('check') ?><span>Согласуем объём и факторы стоимости</span></li>
        </ul>
        <div class="sr-intro-card-foot"><span><?= $icon('ruler') ?></span><p><strong>Бесплатный выезд и замер</strong><small>Москва и Московская область</small></p></div>
      </aside>
    </div>
  </section>

  <div class="sr-quick-nav-wrap">
    <nav class="wrap sr-quick-nav" aria-label="Навигация по странице">
      <a href="<?= $e($pagePath) ?>#sr-advantages"><?= $icon('shield') ?><span>Наш подход</span></a>
      <a href="<?= $e($pagePath) ?>#sr-scope"><?= $icon('clipboard') ?><span>Состав работ</span></a>
      <a href="<?= $e($pagePath) ?>#sr-methods"><?= $icon('layers') ?><span>Варианты ремонта</span></a>
      <a href="<?= $e($pagePath) ?>#sr-process"><?= $icon('search') ?><span>Этапы</span></a>
      <a href="<?= $e($pagePath) ?>#sr-gallery"><?= $icon('home') ?><span>Фото-примеры</span></a>
      <a href="<?= $e($pagePath) ?>#sr-faq"><?= $icon('clipboard') ?><span>Вопросы</span></a>
    </nav>
  </div>

  <section class="sr-section sr-advantages" id="sr-advantages" aria-labelledby="sr-advantages-title">
    <div class="wrap">
      <div class="sr-section-head">
        <span class="sr-kicker">ДИАГНОСТИКА ВАЖНЕЕ СЛУЧАЙНОЙ ЗАПЛАТЫ</span>
        <h2 id="sr-advantages-title">Что важно при ремонте протечки</h2>
        <p>Надёжность локального восстановления зависит от того, правильно ли определён источник воды и подходит ли выбранный способ к конкретной кровельной системе.</p>
      </div>
      <div class="sr-advantage-grid">
        <?php foreach ($advantages as $item): ?>
          <article class="sr-advantage-card">
            <span class="sr-icon"><?= $icon($item['icon']) ?></span>
            <h3><?= $e($item['title']) ?></h3>
            <p><?= $e($item['text']) ?></p>
          </article>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <section class="sr-section sr-order-section" id="contacts" aria-labelledby="sr-order-title">
    <div class="wrap">
      <div class="sr-order-shell">
        <div class="sr-order-copy">
          <span class="sr-order-eyebrow"><i aria-hidden="true"></i> ОБСУДИМ СОСТОЯНИЕ КРОВЛИ</span>
          <h2 id="sr-order-title">Расскажите, где и когда появляется вода</h2>
          <p>Опишите ситуацию и оставьте телефон. Уточним исходные данные, обсудим возможный осмотр и объясним, что понадобится для оценки объёма ремонта.</p>
          <div class="sr-order-points">
            <div><span><?= $icon('search') ?></span><p><strong>Уточним симптомы</strong><small>Когда появляется протечка и при какой погоде</small></p></div>
            <div><span><?= $icon('layers') ?></span><p><strong>Разберём конструкцию</strong><small>Тип покрытия и доступность узла</small></p></div>
            <div><span><?= $icon('wallet') ?></span><p><strong>Обсудим смету</strong><small>Без неподтверждённой цены «по фотографии»</small></p></div>
          </div>
          <div class="sr-order-phone"><span><?= $icon('clipboard') ?></span><p><small>Удобнее поговорить?</small><a href="tel:+79152925564">8 (915) 292-55-64</a></p></div>
        </div>
        <div class="sr-form-card">
          <div class="sr-form-head">
            <span class="sr-form-badge"><?= $icon('check') ?> КОНСУЛЬТАЦИЯ ПО КРОВЛЕ</span>
            <h3>Оставьте заявку</h3>
            <p>Заполните обязательные поля. Результат отправки появится после ответа сервера.</p>
          </div>
          <form class="sr-form" id="sr-order-form" action="/submit-application.php" method="post" accept-charset="UTF-8">
            <input type="hidden" name="form_type" value="service">
            <input type="hidden" name="service_category" value="krovelnye-raboty">
            <input type="hidden" name="service_slug" value="remont-protechek">
            <div class="sr-honeypot" aria-hidden="true"><label>Не заполняйте это поле<input type="text" name="website" tabindex="-1" autocomplete="off"></label></div>
            <label class="sr-field">
              <span>Как к вам обращаться <b>*</b></span>
              <input type="text" name="name" autocomplete="name" maxlength="70" placeholder="Ваше имя" required>
            </label>
            <label class="sr-field">
              <span>Номер телефона <b>*</b></span>
              <input type="tel" name="phone" autocomplete="tel" inputmode="tel" maxlength="22" placeholder="+7 (___) ___-__-__" required>
            </label>
            <label class="sr-field">
              <span>Что происходит? <small>необязательно</small></span>
              <textarea name="details" rows="3" maxlength="700" placeholder="Например: вода появляется возле дымохода после сильного дождя..."></textarea>
            </label>
            <label class="sr-consent">
              <input type="checkbox" name="agreement" value="1" required>
              <span>Даю согласие на обработку персональных данных по <a href="/privacy/" target="_blank" rel="noopener">Политике обработки персональных данных</a> <b>*</b></span>
            </label>
            <button type="submit" class="sr-submit"><span class="sr-submit-shine" aria-hidden="true"></span><span>Отправить заявку</span><?= $icon('arrow') ?></button>
            <p class="sr-form-status" id="sr-form-status" role="status" aria-live="polite"></p>
            <p class="sr-form-footnote">При недоступности сервиса отправки на странице появится сообщение. В таком случае можно связаться с нами по телефону.</p>
          </form>
        </div>
      </div>
    </div>
  </section>

  <section class="sr-editorial sr-editorial-inspection" aria-labelledby="sr-inspection-title">
    <div class="wrap sr-editorial-grid">
      <figure class="sr-editorial-visual">
        <img src="/assets/images/portfolio/our-works/full/photo-027.webp" alt="Фото-пример осмотра металлического кровельного покрытия на скате" width="1200" height="1600" loading="lazy" decoding="async">
        <figcaption><span>ФОТО-ПРИМЕР</span><strong>Осмотр покрытия и деталей ската</strong></figcaption>
        <span class="sr-photo-number" aria-hidden="true">01</span>
      </figure>
      <div class="sr-editorial-copy">
        <span class="sr-kicker">ПОИСК ИСТОЧНИКА ВОДЫ</span>
        <h2 id="sr-inspection-title">Протечка может начинаться в незаметном узле</h2>
        <p>При осмотре обращают внимание не только на видимые повреждения листа или черепицы. Важны состояние крепежа и уплотнительных шайб, правильность нахлёстов, стыки покрытия, примыкания к дымоходу и стенам, проходы вентиляции, ендовы и коньковые элементы.</p>
        <p>На внутренней стороне крыши ищут следы потёков, намокания утеплителя, древесины и подкровельного слоя. Путь воды иногда проходит вдоль конструкции, поэтому полезно сопоставить наружные дефекты с местом появления влаги внутри дома.</p>
        <div class="sr-note"><?= $icon('search') ?><p><strong>Не ориентируемся только на пятно</strong><span>Место проявления влаги — подсказка для осмотра, но не всегда точка входа воды.</span></p></div>
      </div>
    </div>
  </section>

  <section class="sr-section sr-scope" id="sr-scope" aria-labelledby="sr-scope-title">
    <div class="wrap">
      <div class="sr-section-head sr-section-head-row">
        <div><span class="sr-kicker">ЧТО ВХОДИТ В РАБОТУ</span><h2 id="sr-scope-title">Состав ремонта зависит от найденного дефекта</h2></div>
        <p>После осмотра определяем границы ремонта и отдельно согласуем операции, которые выходят за пределы локального восстановления.</p>
      </div>
      <div class="sr-scope-grid">
        <article class="sr-scope-card">
          <span class="sr-scope-num">01</span><div><h3>Осмотр покрытия</h3><p>Проверка видимых трещин, деформаций, следов коррозии, смещения элементов, крепежа и участков с нарушенной герметичностью.</p></div>
        </article>
        <article class="sr-scope-card">
          <span class="sr-scope-num">02</span><div><h3>Проверка соединений и примыканий</h3><p>Осмотр нахлёстов, конька, ендов, карнизов, фартуков, проходок и соединений кровли с вертикальными конструкциями.</p></div>
        </article>
        <article class="sr-scope-card">
          <span class="sr-scope-num">03</span><div><h3>Проверка доступной подкровельной части</h3><p>При возможности — оценка мембраны, обрешётки, утеплителя и деревянных элементов на наличие следов длительного намокания.</p></div>
        </article>
        <article class="sr-scope-card">
          <span class="sr-scope-num">04</span><div><h3>Локальное восстановление</h3><p>Замена повреждённых элементов и крепежа, восстановление примыканий, соединений и отдельных участков покрытия совместимыми материалами.</p></div>
        </article>
        <article class="sr-scope-card">
          <span class="sr-scope-num">05</span><div><h3>Согласование дополнительных работ</h3><p>Повреждение основания, обрешётки, стропил, утеплителя или большой площади покрытия может потребовать отдельного ремонта, который включается в смету только после согласования.</p></div>
        </article>
      </div>
      <div class="sr-scope-disclaimer"><strong>Важно:</strong> локальный ремонт не решает проблему, если причина связана с масштабным износом покрытия, нарушением подкровельной вентиляции или повреждением несущих элементов. В таком случае сначала обсуждается полный объём необходимых работ.</div>
    </div>
  </section>

  <section class="sr-section sr-methods" id="sr-methods" aria-labelledby="sr-methods-title">
    <div class="wrap">
      <div class="sr-section-head">
        <span class="sr-kicker">СПОСОБ ПОДБИРАЕТСЯ ПОД МАТЕРИАЛ</span>
        <h2 id="sr-methods-title">Какие узлы и покрытия могут потребовать ремонта</h2>
        <p>Материал покрытия и конструкция соединений определяют, какие детали можно восстановить локально и что потребуется заменить.</p>
      </div>
      <div class="sr-method-grid">
        <article class="sr-method-card">
          <div class="sr-method-top"><span class="sr-icon"><?= $icon('layers') ?></span><span>01 · ЛИСТОВОЕ ПОКРЫТИЕ</span></div>
          <h3>Металлочерепица и профнастил</h3>
          <p>Проверяют крепёж, уплотнительные шайбы, состояние защитного покрытия, нахлёсты и примыкания. В зависимости от дефекта меняют крепёж или повреждённый лист, восстанавливают соединение или конкретный кровельный узел.</p>
          <small>Уплотнители и крепёж должны подходить к типу покрытия и условиям монтажа.</small>
        </article>
        <article class="sr-method-card">
          <div class="sr-method-top"><span class="sr-icon"><?= $icon('shield') ?></span><span>02 · ГИБКОЕ ПОКРЫТИЕ</span></div>
          <h3>Мягкая битумная кровля</h3>
          <p>Осматривают состояние гонтов, швов, ендов и подкладочного ковра. Локально повреждённые элементы заменяют или восстанавливают системой совместимых материалов с учётом температуры и состояния основания.</p>
          <small>Если влага добралась до основания, одного поверхностного слоя может быть недостаточно.</small>
        </article>
        <article class="sr-method-card">
          <div class="sr-method-top"><span class="sr-icon"><?= $icon('drop') ?></span><span>03 · УЯЗВИМЫЕ УЗЛЫ</span></div>
          <h3>Примыкания, проходки и водоотвод</h3>
          <p>Проверяют фартуки вокруг дымоходов и вентиляционных выходов, соединения со стенами, ендовы, карниз и водосточные элементы. Ремонт должен учитывать, как вода отводится с поверхности и как устроено соединение.</p>
          <small>Нельзя закрывать герметиком без разбора узел, который требует правильного нахлёста или механического крепления.</small>
        </article>
      </div>
    </div>
  </section>

  <section class="sr-editorial sr-editorial-reverse sr-editorial-underroof" aria-labelledby="sr-underroof-title">
    <div class="wrap sr-editorial-grid">
      <figure class="sr-editorial-visual">
        <img src="/assets/images/portfolio/our-works/full/photo-240.webp" alt="Фото-пример работ с подкровельным слоем и утеплением кровли" width="1599" height="899" loading="lazy" decoding="async">
        <figcaption><span>ФОТО-ПРИМЕР</span><strong>Подкровельные слои и узлы крыши</strong></figcaption>
        <span class="sr-photo-number" aria-hidden="true">02</span>
      </figure>
      <div class="sr-editorial-copy">
        <span class="sr-kicker">НЕ ВСЯ ВЛАГА ПРИХОДИТ СНАРУЖИ</span>
        <h2 id="sr-underroof-title">Учитываем состояние слоёв под покрытием</h2>
        <p>Если вода попала под наружный материал, важно понять, куда она затем направляется. Подкровельная мембрана, утеплитель, обрешётка и стропильные элементы могут скрывать последствия намокания, даже если снаружи дефект кажется небольшим.</p>
        <p>При доступе осматриваем соседние участки и отмечаем, что требует отдельного внимания. Замена намокшего утеплителя или ремонт деревянного основания не должны незаметно добавляться к локальному ремонту: эти операции согласуются отдельно после оценки их состояния.</p>
        <div class="sr-note"><?= $icon('layers') ?><p><strong>Проверяем не только верхний слой</strong><span>Видимое устранение следа воды не заменяет оценку повреждений внутри кровельной конструкции.</span></p></div>
      </div>
    </div>
  </section>

  <section class="sr-section sr-process" id="sr-process" aria-labelledby="sr-process-title">
    <div class="wrap">
      <div class="sr-section-head">
        <span class="sr-kicker">ПОСЛЕДОВАТЕЛЬНОСТЬ РАБОТ</span>
        <h2 id="sr-process-title">Как проходит ремонт протечки</h2>
        <p>Точный порядок зависит от типа кровли, погоды, доступа к повреждённому узлу и согласованного объёма.</p>
      </div>
      <div class="sr-stage-grid">
        <?php foreach ($stages as $index => $stage): ?>
          <article class="sr-stage-card">
            <div class="sr-stage-top"><span class="sr-stage-number"><?= str_pad((string)($index+1),2,'0',STR_PAD_LEFT) ?></span><span class="sr-stage-mark"><?= $icon($index===0?'search':($index===4?'wrench':'check')) ?></span></div>
            <h3><?= $e($stage['title']) ?></h3>
            <p><?= $e($stage['text']) ?></p>
          </article>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <section class="sr-editorial-banner" aria-labelledby="sr-banner-title">
    <div class="sr-banner-image">
      <img src="/assets/images/portfolio/our-works/full/photo-249.webp" alt="Фото-пример работ на поверхности кровельного ската" width="1280" height="960" loading="lazy" decoding="async">
      <span>ФОТО-ПРИМЕР · КРОВЕЛЬНЫЕ РАБОТЫ</span>
    </div>
    <div class="sr-banner-copy">
      <span class="sr-kicker">НЕ ЗАКРЫВАТЬ СИМПТОМ</span>
      <h2 id="sr-banner-title">Ремонт должен устранять причину, а не только след воды</h2>
      <p>Если повреждён крепёж, восстановить нужно крепёжный узел. Если вода проходит через примыкание, важно разобраться с самим соединением. Поверхностная герметизация без диагностики может скрыть симптом, оставив исходную проблему.</p>
      <a href="<?= $e($pagePath) ?>#contacts" class="sr-inline-link">Обсудить осмотр кровли <?= $icon('arrow') ?></a>
    </div>
  </section>

  <section class="sr-section sr-quality" aria-labelledby="sr-quality-title">
    <div class="wrap sr-quality-grid">
      <div class="sr-quality-copy">
        <span class="sr-kicker">КОНТРОЛЬНЫЕ ТОЧКИ</span>
        <h2 id="sr-quality-title">Что важно проверить после ремонта</h2>
        <p>Состояние кровли оценивают не по одному нанесённому слою состава. Важны целостность покрытия, правильность соединений и возможность отвода воды.</p>
        <a class="sr-inline-link" href="<?= $e($pagePath) ?>#sr-process">Посмотреть этапы работ <?= $icon('arrow') ?></a>
      </div>
      <div class="sr-quality-list">
        <div class="sr-quality-item"><span><?= $icon('shield') ?></span><p><strong>Покрытие и крепёж</strong><small>Нет ли смещённых, повреждённых или ненадёжно закреплённых элементов.</small></p></div>
        <div class="sr-quality-item"><span><?= $icon('layers') ?></span><p><strong>Нахлёсты и примыкания</strong><small>Соединения собраны в соответствии с конструкцией и типом покрытия.</small></p></div>
        <div class="sr-quality-item"><span><?= $icon('drop') ?></span><p><strong>Путь воды</strong><small>Ендовы, карнизы и водоотвод не перекрыты мусором или элементами ремонта.</small></p></div>
        <div class="sr-quality-item"><span><?= $icon('clipboard') ?></span><p><strong>Состояние изнутри</strong><small>Отмечены доступные для осмотра следы намокания и участки, требующие наблюдения.</small></p></div>
      </div>
    </div>
  </section>

  <section class="sr-section sr-gallery-section" id="sr-gallery" aria-labelledby="sr-gallery-title">
    <div class="wrap">
      <div class="sr-section-head sr-gallery-heading">
        <div><span class="sr-kicker">ВИЗУАЛЬНЫЕ ПРИМЕРЫ</span><h2 id="sr-gallery-title">Кровельные покрытия и рабочие этапы</h2></div>
        <p>Подборка иллюстраций для знакомства с разными типами покрытия и узлами крыши. Это фото-примеры, а не подтверждённые кейсы именно по ремонту протечек.</p>
      </div>
      <div class="sr-gallery" data-sr-gallery>
        <div class="sr-gallery-toolbar">
          <span class="sr-gallery-count"><strong data-sr-current>01–03</strong><span> / <?= count($gallery) ?> фото</span></span>
          <div class="sr-gallery-controls">
            <button type="button" data-sr-prev aria-label="Предыдущие фотографии"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m15 5-7 7 7 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
            <button type="button" data-sr-next aria-label="Следующие фотографии"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m9 5 7 7-7 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
          </div>
        </div>
        <div class="sr-gallery-track" data-sr-track tabindex="0" aria-label="Фото-примеры кровельных покрытий. Используйте стрелки или проведите по фотографиям">
          <?php foreach ($gallery as $index => $photo): ?>
            <article class="sr-gallery-card">
              <button type="button" class="sr-gallery-open" data-sr-open="<?= (int)$index ?>" data-full="<?= $e($photo['full']) ?>" data-alt="<?= $e($photo['alt']) ?>" data-title="<?= $e($photo['title']) ?>" data-caption="<?= $e($photo['caption']) ?>" aria-label="Открыть фото-пример: <?= $e($photo['title']) ?>">
                <span class="sr-gallery-image"><img src="<?= $e($photo['src']) ?>" alt="<?= $e($photo['alt']) ?>" width="<?= (int)$photo['width'] ?>" height="<?= (int)$photo['height'] ?>" loading="lazy" decoding="async"><span class="sr-gallery-zoom" aria-hidden="true"><?= $icon('search') ?></span></span>
                <span class="sr-gallery-copy"><small>ФОТО-ПРИМЕР · <?= str_pad((string)($index+1),2,'0',STR_PAD_LEFT) ?></small><strong><?= $e($photo['title']) ?></strong><span><?= $e($photo['caption']) ?></span></span>
              </button>
            </article>
          <?php endforeach; ?>
        </div>
        <div class="sr-gallery-progress"><span data-sr-progress></span></div>
        <div class="sr-gallery-foot"><span>Перетаскивайте карточки или листайте кнопками.</span><strong><?= $icon('search') ?> Открыть фото целиком — нажмите на карточку</strong></div>
      </div>
      <p class="sr-gallery-disclaimer">Фото-примеры показывают элементы кровельных конструкций и отдельные рабочие этапы. Они не являются подтверждением выполнения компанией конкретного ремонта протечки. Для портфолио выполненных ремонтов нужны фотографии соответствующих объектов с подтверждённой принадлежностью компании.</p>
    </div>
  </section>

  <dialog class="sr-lightbox" data-sr-lightbox aria-label="Просмотр фото-примера кровельных работ">
    <div class="sr-lightbox-head"><span data-sr-light-count>01 / <?= count($gallery) ?></span><button type="button" data-sr-close aria-label="Закрыть просмотр"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button></div>
    <div class="sr-lightbox-stage">
      <button type="button" data-sr-light-prev aria-label="Предыдущее фото"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m15 5-7 7 7 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
      <img src="" alt="" data-sr-light-image>
      <button type="button" data-sr-light-next aria-label="Следующее фото"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m9 5 7 7-7 7" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg></button>
    </div>
    <div class="sr-lightbox-caption"><strong data-sr-light-title></strong><span data-sr-light-caption></span></div>
  </dialog>

  <section class="sr-section sr-estimate" id="sr-cost" aria-labelledby="sr-cost-title">
    <div class="wrap sr-estimate-grid">
      <div class="sr-estimate-copy">
        <span class="sr-kicker">ПОНЯТНЫЙ РАСЧЁТ</span>
        <h2 id="sr-cost-title">От чего зависит стоимость ремонта</h2>
        <p>Цена определяется не только размером пятна внутри помещения. Для расчёта нужно понять тип кровли, место и характер повреждения, доступ к нему и состояние связанных элементов.</p>
        <div class="sr-estimate-list">
          <div><?= $icon('layers') ?><p><strong>Тип и состояние покрытия</strong><small>Листовой металл, гибкая черепица, износ, повреждения и площадь дефекта.</small></p></div>
          <div><?= $icon('ruler') ?><p><strong>Высота и геометрия крыши</strong><small>Уклон, этажность, доступ к месту и необходимость специальных средств доступа.</small></p></div>
          <div><?= $icon('search') ?><p><strong>Сложность узла</strong><small>Примыкания, ендовы, проходки, конёк, крепёж и количество связанных дефектов.</small></p></div>
          <div><?= $icon('wrench') ?><p><strong>Дополнительные повреждения</strong><small>Состояние мембраны, обрешётки, утеплителя и деревянных элементов.</small></p></div>
          <div><?= $icon('clipboard') ?><p><strong>Материалы и объём операций</strong><small>Совместимые детали, крепёж, фартуки и восстановление водоотвода.</small></p></div>
        </div>
      </div>
      <aside class="sr-estimate-card">
        <span class="sr-estimate-icon"><?= $icon('wallet') ?></span>
        <span class="sr-estimate-eyebrow">РАСЧЁТ ПО РЕАЛЬНЫМ УСЛОВИЯМ</span>
        <h3>Без цены «на глаз»</h3>
        <p>Для первичного обсуждения полезны фотографии с безопасной точки, описание симптомов и информация о типе кровельного покрытия. Окончательный объём зависит от осмотра.</p>
        <a class="sr-button" href="#contacts">Обсудить расчёт <?= $icon('arrow') ?></a>
        <div class="sr-estimate-free"><?= $icon('ruler') ?><span><strong>Бесплатный выезд и замер</strong><small>Москва и Московская область</small></span></div>
      </aside>
    </div>
  </section>

  <section class="sr-section sr-faq-section" id="sr-faq" aria-labelledby="sr-faq-title">
    <div class="wrap sr-faq-grid">
      <div class="sr-faq-aside">
        <span class="sr-kicker">ОТВЕЧАЕМ ПО ДЕЛУ</span>
        <h2 id="sr-faq-title">Частые вопросы о протечках кровли</h2>
        <p>Если причина неочевидна или следы влаги повторяются, важно рассмотреть состояние кровли в целом, а не выбирать материал для ремонта только по виду пятна.</p>
        <div class="sr-faq-contact"><?= $icon('clipboard') ?><div><strong>Нужна консультация?</strong><span>Обсудим ситуацию и исходные данные</span><a href="tel:+79152925564">Позвонить нам <?= $icon('arrow') ?></a></div></div>
      </div>
      <div class="sr-faq-list">
        <?php foreach ($faqs as $index => $faq): ?>
          <details class="sr-faq-item" <?= $index===0?'open':'' ?>>
            <summary><span><?= str_pad((string)($index+1),2,'0',STR_PAD_LEFT) ?></span><strong><?= $e($faq['q']) ?></strong><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14M12 5v14" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></summary>
            <div class="sr-faq-answer"><p><?= $e($faq['a']) ?></p></div>
          </details>
        <?php endforeach; ?>
      </div>
    </div>
  </section>

  <section class="sr-related-section" aria-labelledby="sr-related-title">
    <div class="wrap">
      <div class="sr-related-head">
        <div><span class="sr-kicker">СВЯЗАННЫЕ УСЛУГИ</span><h2 id="sr-related-title">Другие кровельные работы</h2></div>
        <a href="/uslugi/krovelnye-raboty/">Все кровельные работы <?= $icon('arrow') ?></a>
      </div>
      <div class="sr-related-grid">
        <?php foreach ($related as $item): ?>
          <a class="sr-related-card" href="<?= $e($item['url']) ?>"><span><strong><?= $e($item['title']) ?></strong><small><?= $e($item['text']) ?></small></span><?= $icon('arrow') ?></a>
        <?php endforeach; ?>
      </div>
      <div class="sr-bottom-cta">
        <div><span class="sr-kicker">ЕСЛИ НА КРЫШЕ ПОЯВИЛАСЬ ВЛАГА</span><h2>Начните с диагностики и понятного плана</h2><p>Обсудим симптомы, доступ к участку и необходимый состав работ.</p></div>
        <a class="sr-button sr-button-yellow" href="#contacts">Оставить заявку <?= $icon('arrow') ?></a>
      </div>
    </div>
  </section>
</main>
<?php require APP_ROOT . '/includes/footer.php'; ?>
<?php require APP_ROOT . '/includes/after-footer.php'; ?>
<script src="/assets/js/service-remont-protechek.js" defer></script>
</body>
</html>
'''

css = r'''/* Service page: roof leak repair. All selectors are scoped to .sr-page. */
.sr-page{--sr-green:#245c12;--sr-deep:#153f09;--sr-lime:#78b900;--sr-yellow:#ffd400;--sr-cream:#fff9e8;--sr-ink:#2d351f;--sr-muted:#6d7664;color:var(--sr-ink);padding-bottom:clamp(54px,7vw,100px)}
.sr-page .sr-section{padding:clamp(42px,5.6vw,78px) 0}
.sr-page .sr-kicker{display:inline-flex;align-items:center;gap:8px;margin:0 0 13px;color:#759547;font-size:10px;font-weight:950;letter-spacing:.16em;line-height:1.45;text-transform:uppercase}
.sr-page .sr-intro{padding:44px 0 37px;background:linear-gradient(135deg,#fbfaf4 0%,#f1f5e8 100%);border-bottom:1px solid #e8eadf}
.sr-page .sr-intro-grid{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(270px,.7fr);align-items:center;gap:clamp(28px,5vw,70px)}
.sr-page .sr-intro-copy h2{max-width:780px;margin:0 0 18px;color:#263d1a;font-size:clamp(31px,3.8vw,48px);font-weight:900;line-height:1.08;letter-spacing:-.045em}
.sr-page .sr-intro-copy h2 span{color:#5d8a26}
.sr-page .sr-lead{max-width:820px;margin:0 0 13px;color:#35442a;font-size:clamp(17px,1.55vw,20px);font-weight:650;line-height:1.65}
.sr-page .sr-intro-copy>p:not(.sr-lead){max-width:800px;margin:0;color:#626d59;font-size:14px;line-height:1.8}
.sr-page .sr-intro-actions{display:flex;align-items:center;gap:24px;flex-wrap:wrap;margin-top:24px}
.sr-page .sr-button{display:inline-flex;min-height:50px;align-items:center;justify-content:center;gap:12px;padding:13px 22px;border:0;border-radius:999px;background:linear-gradient(110deg,#70b600,#2d8500);color:#fff;font-size:13px;font-weight:900;box-shadow:0 9px 22px rgba(49,109,25,.2);transition:transform .2s,box-shadow .2s,filter .2s}
.sr-page .sr-button:hover{transform:translateY(-2px);box-shadow:0 13px 26px rgba(49,109,25,.25);filter:saturate(1.05)}
.sr-page .sr-button svg,.sr-page .sr-inline-link svg,.sr-page .sr-related-head>a svg{width:18px;height:18px;flex:none}
.sr-page .sr-phone-link{display:inline-flex;align-items:center;gap:11px;color:#415a2d}
.sr-page .sr-phone-icon{display:grid;width:40px;height:40px;place-items:center;border:1px solid #d6e3c4;border-radius:50%;background:#fff}
.sr-page .sr-phone-icon svg{width:19px;height:19px}
.sr-page .sr-phone-link span:last-child{display:grid;gap:3px}
.sr-page .sr-phone-link small{color:#7b856d;font-size:10px;font-weight:750}
.sr-page .sr-phone-link strong{font-size:15px;font-weight:900}
.sr-page .sr-intro-card{padding:25px 26px 21px;border:1px solid rgba(255,255,255,.95);border-radius:23px;background:rgba(255,255,255,.88);box-shadow:0 16px 38px rgba(47,64,26,.075)}
.sr-page .sr-intro-card-top{display:flex;align-items:center;gap:10px;color:#80935f;font-size:9px;font-weight:950;letter-spacing:.14em}
.sr-page .sr-intro-mark{display:grid;width:37px;height:37px;place-items:center;border-radius:12px;background:#edf4df;color:#47751d}
.sr-page .sr-intro-mark svg{width:21px;height:21px}
.sr-page .sr-intro-card h3{margin:15px 0 13px;color:#2c4c1b;font-size:22px;font-weight:900;line-height:1.2;letter-spacing:-.035em}
.sr-page .sr-check-list{display:grid;gap:11px;margin:0;padding:0;list-style:none}
.sr-page .sr-check-list li{display:flex;align-items:flex-start;gap:9px;color:#59654e;font-size:12px;font-weight:700;line-height:1.55}
.sr-page .sr-check-list li svg{width:17px;height:17px;flex:none;margin-top:1px;color:#72a92f}
.sr-page .sr-intro-card-foot{display:flex;align-items:center;gap:12px;margin-top:19px;padding-top:16px;border-top:1px solid #edf0e7}
.sr-page .sr-intro-card-foot>span{display:grid;width:35px;height:35px;place-items:center;border-radius:50%;background:#fff5cf;color:#677f29}
.sr-page .sr-intro-card-foot svg{width:18px;height:18px}
.sr-page .sr-intro-card-foot p{display:grid;gap:3px;margin:0}
.sr-page .sr-intro-card-foot strong{color:#425d25;font-size:12px;font-weight:900}
.sr-page .sr-intro-card-foot small{color:#859078;font-size:10px}
.sr-page .sr-quick-nav-wrap{position:relative;z-index:2;padding:16px 0;border-bottom:1px solid #ebece3;background:rgba(255,255,255,.78)}
.sr-page .sr-quick-nav{display:flex;align-items:center;gap:8px;overflow-x:auto;padding-block:2px;scrollbar-width:thin;scrollbar-color:#bdcda7 transparent}
.sr-page .sr-quick-nav a{display:inline-flex;min-height:42px;flex:0 0 auto;align-items:center;gap:9px;padding:9px 14px;border:1px solid #e6eadf;border-radius:999px;background:#fff;color:#47642f;font-size:11px;font-weight:850;white-space:nowrap;transition:background .18s,border-color .18s,transform .18s}
.sr-page .sr-quick-nav a:hover{transform:translateY(-1px);border-color:#c5d5ad;background:#f5f8ee}
.sr-page .sr-quick-nav svg{width:17px;height:17px;color:#709543}
.sr-page .sr-section-head{max-width:820px;margin:0 0 27px}
.sr-page .sr-section-head h2,.sr-page .sr-editorial-copy h2,.sr-page .sr-quality-copy h2,.sr-page .sr-estimate-copy h2,.sr-page .sr-faq-aside h2,.sr-page .sr-related-head h2{margin:0;color:#2c4d1d;font-size:clamp(27px,3vw,39px);font-weight:900;line-height:1.1;letter-spacing:-.04em}
.sr-page .sr-section-head>p{max-width:760px;margin:13px 0 0;color:#68725f;font-size:14px;line-height:1.75}
.sr-page .sr-advantage-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:15px}
.sr-page .sr-advantage-card{min-height:218px;padding:22px 20px;border:1px solid #e8ebdf;border-radius:19px;background:#fff;box-shadow:0 10px 24px rgba(43,54,25,.045);transition:transform .2s,box-shadow .2s}
.sr-page .sr-advantage-card:hover{transform:translateY(-3px);box-shadow:0 15px 29px rgba(43,54,25,.09)}
.sr-page .sr-icon{display:grid;width:46px;height:46px;place-items:center;border:1px solid #deebcc;border-radius:14px;background:#f1f6e8;color:#4f7b25}
.sr-page .sr-icon svg{width:23px;height:23px}
.sr-page .sr-advantage-card h3{margin:16px 0 8px;color:#345322;font-size:16px;font-weight:900;line-height:1.25}
.sr-page .sr-advantage-card p{margin:0;color:#6b7563;font-size:12px;line-height:1.7}
.sr-page .sr-order-section{padding-top:15px}
.sr-page .sr-order-shell{position:relative;display:grid;grid-template-columns:minmax(0,.92fr) minmax(340px,1.08fr);gap:clamp(22px,4vw,56px);overflow:hidden;padding:clamp(24px,4vw,45px);border:1px solid rgba(255,255,255,.4);border-radius:30px;background:radial-gradient(circle at 8% 12%,rgba(154,203,62,.28),transparent 30%),radial-gradient(circle at 94% 85%,rgba(255,221,78,.15),transparent 32%),linear-gradient(115deg,#275b13 0%,#173f0a 100%);box-shadow:0 20px 48px rgba(30,66,14,.2)}
.sr-page .sr-order-shell:before{content:"";position:absolute;inset:0;pointer-events:none;background:linear-gradient(120deg,rgba(255,255,255,.07),transparent 44%);opacity:.7}
.sr-page .sr-order-copy,.sr-page .sr-form-card{position:relative;z-index:1}
.sr-page .sr-order-eyebrow{display:inline-flex;align-items:center;gap:9px;color:#d9e7bd;font-size:9px;font-weight:950;letter-spacing:.16em}
.sr-page .sr-order-eyebrow i{width:7px;height:7px;border-radius:50%;background:#e5d94e;box-shadow:0 0 0 5px rgba(229,217,78,.12)}
.sr-page .sr-order-copy h2{max-width:550px;margin:17px 0 13px;color:#fff;font-size:clamp(28px,3.2vw,40px);font-weight:900;line-height:1.08;letter-spacing:-.045em}
.sr-page .sr-order-copy>p{max-width:530px;margin:0;color:rgba(255,255,255,.78);font-size:13px;line-height:1.8}
.sr-page .sr-order-points{display:grid;gap:16px;margin-top:27px}
.sr-page .sr-order-points>div{display:flex;align-items:center;gap:12px}
.sr-page .sr-order-points>div>span{display:grid;width:40px;height:40px;flex:none;place-items:center;border:1px solid rgba(255,255,255,.16);border-radius:13px;background:rgba(255,255,255,.1);color:#ffe66a}
.sr-page .sr-order-points svg{width:20px;height:20px}
.sr-page .sr-order-points p{display:grid;gap:3px;margin:0}
.sr-page .sr-order-points strong{color:#fff;font-size:13px;font-weight:900}
.sr-page .sr-order-points small{color:rgba(255,255,255,.68);font-size:11px}
.sr-page .sr-order-phone{display:flex;align-items:center;gap:12px;margin-top:28px;padding-top:19px;border-top:1px solid rgba(255,255,255,.19)}
.sr-page .sr-order-phone>span{display:grid;width:38px;height:38px;place-items:center;border-radius:50%;background:#ffdf40;color:#284b12}
.sr-page .sr-order-phone svg{width:18px;height:18px}
.sr-page .sr-order-phone p{display:grid;gap:3px;margin:0}
.sr-page .sr-order-phone small{color:rgba(255,255,255,.67);font-size:10px}
.sr-page .sr-order-phone a{color:#fff;font-size:15px;font-weight:900}
.sr-page .sr-form-card{padding:clamp(22px,3vw,31px);border:1px solid #fff;border-radius:23px;background:#fffdf6;box-shadow:0 18px 42px rgba(0,0,0,.14)}
.sr-page .sr-form-head{margin-bottom:20px}
.sr-page .sr-form-badge{display:inline-flex;align-items:center;gap:7px;color:#6f9334;font-size:9px;font-weight:950;letter-spacing:.12em}
.sr-page .sr-form-badge svg{width:16px;height:16px}
.sr-page .sr-form-head h3{margin:10px 0 6px;color:#294a18;font-size:24px;font-weight:900;letter-spacing:-.035em}
.sr-page .sr-form-head p{margin:0;color:#727968;font-size:11px;line-height:1.6}
.sr-page .sr-form{display:grid;gap:13px}
.sr-page .sr-honeypot{position:absolute!important;left:-10000px!important;top:auto!important;width:1px!important;height:1px!important;overflow:hidden!important}
.sr-page .sr-field{display:grid;gap:6px;color:#4c5b40;font-size:11px;font-weight:850}
.sr-page .sr-field>span{display:flex;align-items:baseline;gap:5px}
.sr-page .sr-field b,.sr-page .sr-consent b{color:#bc7b14}
.sr-page .sr-field small{color:#969c8d;font-size:9px;font-weight:600}
.sr-page .sr-field input,.sr-page .sr-field textarea{display:block;width:100%;min-height:46px;padding:12px 14px;border:1px solid #e0e5d7;border-radius:12px;outline:none;background:#fff;color:#2d3f22;font:600 13px Manrope,Arial,sans-serif;transition:border-color .18s,box-shadow .18s}
.sr-page .sr-field textarea{min-height:82px;resize:vertical;line-height:1.5}
.sr-page .sr-field input::placeholder,.sr-page .sr-field textarea::placeholder{color:#a1a696;font-weight:500}
.sr-page .sr-field input:focus,.sr-page .sr-field textarea:focus{border-color:#7ba941;box-shadow:0 0 0 3px rgba(123,169,65,.14)}
.sr-page .sr-consent{display:flex;align-items:flex-start;gap:9px;color:#727968;font-size:10px;line-height:1.55}
.sr-page .sr-consent input{width:16px;height:16px;flex:none;margin:1px 0 0;accent-color:#4d8220}
.sr-page .sr-consent a{color:#4d7b26;font-weight:850;text-decoration:underline;text-underline-offset:2px}
.sr-page .sr-submit{position:relative;isolation:isolate;overflow:hidden;display:flex;min-height:50px;align-items:center;justify-content:center;gap:12px;margin-top:1px;padding:12px 18px;border:0;border-radius:13px;background:linear-gradient(110deg,#79bb12,#2d8200);color:#fff;font:900 13px Manrope,Arial,sans-serif;box-shadow:0 8px 19px rgba(50,108,15,.2);cursor:pointer;transition:transform .2s,box-shadow .2s}
.sr-page .sr-submit:hover{transform:translateY(-1px);box-shadow:0 12px 23px rgba(50,108,15,.25)}
.sr-page .sr-submit:disabled{opacity:.65;cursor:wait;transform:none}
.sr-page .sr-submit>svg{width:19px;height:19px}
.sr-page .sr-submit-shine{position:absolute;z-index:-1;top:-60%;left:-90%;width:40%;height:220%;transform:skewX(-22deg);background:linear-gradient(90deg,transparent,rgba(255,255,255,.55),transparent);pointer-events:none}
.sr-page .sr-submit:hover .sr-submit-shine{animation:srButtonShine .8s ease}
@keyframes srButtonShine{to{left:150%}}
.sr-page .sr-form-status{min-height:0;margin:0;color:#4c7528;font-size:11px;line-height:1.5}
.sr-page .sr-form-footnote{margin:0;color:#92998a;font-size:9px;line-height:1.5}
.sr-page .sr-editorial{padding:clamp(40px,5.5vw,74px) 0}
.sr-page .sr-editorial-grid{display:grid;grid-template-columns:minmax(0,.95fr) minmax(0,1.05fr);gap:clamp(30px,5vw,72px);align-items:center}
.sr-page .sr-editorial-reverse .sr-editorial-visual{order:2}
.sr-page .sr-editorial-reverse .sr-editorial-copy{order:1}
.sr-page .sr-editorial-visual{position:relative;min-width:0;margin:0;padding:12px;border:1px solid #e8eadf;border-radius:25px;background:#fff;box-shadow:0 17px 40px rgba(43,54,25,.09)}
.sr-page .sr-editorial-visual img{display:block;width:100%;height:clamp(300px,38vw,470px);border-radius:17px;object-fit:cover;background:#edf0e8}
.sr-page .sr-editorial-inspection .sr-editorial-visual img{object-position:center 55%}
.sr-page .sr-editorial-underroof .sr-editorial-visual img{height:clamp(260px,31vw,390px);object-position:center}
.sr-page .sr-editorial-visual figcaption{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:13px 4px 2px}
.sr-page .sr-editorial-visual figcaption span{flex:none;padding:6px 9px;border-radius:7px;background:#f1f5e7;color:#6a8c35;font-size:8px;font-weight:950;letter-spacing:.12em}
.sr-page .sr-editorial-visual figcaption strong{color:#506143;font-size:11px;font-weight:850;text-align:right}
.sr-page .sr-photo-number{position:absolute;right:26px;top:24px;display:grid;width:41px;height:41px;place-items:center;border:1px solid rgba(255,255,255,.7);border-radius:13px;background:rgba(38,70,25,.82);color:#fff;font-size:13px;font-weight:900}
.sr-page .sr-editorial-copy h2{margin:0 0 17px}
.sr-page .sr-editorial-copy>p{margin:0 0 13px;color:#636f5a;font-size:14px;line-height:1.8}
.sr-page .sr-note{display:flex;align-items:flex-start;gap:12px;margin-top:20px;padding:15px 17px;border:1px solid #e4ebd8;border-radius:15px;background:#f7f9f1}
.sr-page .sr-note>svg{width:21px;height:21px;flex:none;color:#699638}
.sr-page .sr-note p{display:grid;gap:4px;margin:0}
.sr-page .sr-note strong{color:#46652b;font-size:11px;font-weight:900}
.sr-page .sr-note span{color:#7c866f;font-size:10px;line-height:1.55}
.sr-page .sr-scope{background:linear-gradient(135deg,#fbfaf4,#f5f6ef)}
.sr-page .sr-section-head-row{display:flex;max-width:none;align-items:flex-end;justify-content:space-between;gap:28px}
.sr-page .sr-section-head-row>div{max-width:670px}
.sr-page .sr-section-head-row>p{max-width:420px;margin:0 0 3px}
.sr-page .sr-scope-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.sr-page .sr-scope-card{display:flex;align-items:flex-start;gap:15px;min-height:142px;padding:21px;border:1px solid #e7eadf;border-radius:17px;background:#fff;box-shadow:0 7px 21px rgba(43,54,25,.04)}
.sr-page .sr-scope-num{display:grid;width:38px;height:38px;flex:none;place-items:center;border-radius:12px;background:#edf4df;color:#5d842d;font-size:11px;font-weight:950}
.sr-page .sr-scope-card h3{margin:1px 0 7px;color:#385625;font-size:14px;font-weight:900}
.sr-page .sr-scope-card p{margin:0;color:#6c7662;font-size:11px;line-height:1.7}
.sr-page .sr-scope-disclaimer{margin-top:17px;padding:16px 19px;border-left:3px solid #d5b839;border-radius:0 12px 12px 0;background:#fff7d9;color:#766a3d;font-size:11px;line-height:1.65}
.sr-page .sr-scope-disclaimer strong{color:#68531d}
.sr-page .sr-method-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px}
.sr-page .sr-method-card{padding:23px 21px;border:1px solid #e7eadf;border-radius:19px;background:#fff;box-shadow:0 9px 25px rgba(43,54,25,.05)}
.sr-page .sr-method-top{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:17px}
.sr-page .sr-method-top>span:last-child{color:#95a181;font-size:8px;font-weight:950;letter-spacing:.1em;text-align:right}
.sr-page .sr-method-card h3{margin:0 0 10px;color:#345321;font-size:17px;font-weight:900;line-height:1.25}
.sr-page .sr-method-card p{margin:0 0 14px;color:#687361;font-size:11px;line-height:1.75}
.sr-page .sr-method-card small{display:block;padding-top:13px;border-top:1px solid #edf0e8;color:#87917b;font-size:10px;line-height:1.6}
.sr-page .sr-process{background:#fff}
.sr-page .sr-stage-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px}
.sr-page .sr-stage-card{padding:21px 20px;border:1px solid #e7eadf;border-radius:18px;background:linear-gradient(145deg,#fff,#fbfcf8);box-shadow:0 8px 23px rgba(43,54,25,.045)}
.sr-page .sr-stage-top{display:flex;align-items:center;justify-content:space-between;margin-bottom:18px}
.sr-page .sr-stage-number{color:#9cad83;font-size:12px;font-weight:950;letter-spacing:.1em}
.sr-page .sr-stage-mark{display:grid;width:37px;height:37px;place-items:center;border-radius:12px;background:#edf4df;color:#5e8b2f}
.sr-page .sr-stage-mark svg{width:19px;height:19px}
.sr-page .sr-stage-card h3{margin:0 0 8px;color:#365523;font-size:15px;font-weight:900}
.sr-page .sr-stage-card p{margin:0;color:#6b7564;font-size:11px;line-height:1.75}
.sr-page .sr-editorial-banner{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.95fr);align-items:stretch;overflow:hidden;margin:12px auto clamp(42px,5.5vw,74px);width:min(calc(100% - 44px),1540px);border-radius:27px;background:linear-gradient(110deg,#f3f6e9,#fff8df);box-shadow:0 12px 33px rgba(43,54,25,.06)}
.sr-page .sr-banner-image{position:relative;min-height:340px;background:#dfe6d4}
.sr-page .sr-banner-image img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.sr-page .sr-banner-image>span{position:absolute;left:19px;bottom:18px;padding:8px 11px;border:1px solid rgba(255,255,255,.55);border-radius:8px;background:rgba(30,55,18,.78);color:#fff;font-size:8px;font-weight:950;letter-spacing:.12em}
.sr-page .sr-banner-copy{align-self:center;padding:clamp(26px,4vw,48px)}
.sr-page .sr-banner-copy h2{margin:0 0 12px;color:#2c4b1b;font-size:clamp(26px,2.8vw,36px);font-weight:900;line-height:1.12;letter-spacing:-.04em}
.sr-page .sr-banner-copy>p{margin:0;color:#66715b;font-size:13px;line-height:1.8}
.sr-page .sr-inline-link{display:inline-flex;align-items:center;gap:9px;margin-top:19px;color:#4d7c24;font-size:11px;font-weight:900}
.sr-page .sr-inline-link:hover{text-decoration:underline;text-underline-offset:4px}
.sr-page .sr-quality{background:linear-gradient(130deg,#f8f9f2,#fff)}
.sr-page .sr-quality-grid{display:grid;grid-template-columns:minmax(0,.85fr) minmax(0,1.15fr);align-items:center;gap:clamp(30px,5vw,70px)}
.sr-page .sr-quality-copy h2{margin-bottom:13px}
.sr-page .sr-quality-copy>p{margin:0;color:#697360;font-size:13px;line-height:1.8}
.sr-page .sr-quality-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:11px}
.sr-page .sr-quality-item{display:flex;align-items:flex-start;gap:12px;padding:16px;border:1px solid #e6eadf;border-radius:15px;background:#fff}
.sr-page .sr-quality-item>span{display:grid;width:36px;height:36px;flex:none;place-items:center;border-radius:11px;background:#f0f5e7;color:#6b9339}
.sr-page .sr-quality-item svg{width:19px;height:19px}
.sr-page .sr-quality-item p{display:grid;gap:5px;margin:0}
.sr-page .sr-quality-item strong{color:#405b2c;font-size:11px;font-weight:900}
.sr-page .sr-quality-item small{color:#75806b;font-size:10px;line-height:1.55}
.sr-page .sr-gallery-section{padding-top:clamp(42px,5vw,68px)}
.sr-page .sr-gallery-heading{display:flex;max-width:none;align-items:flex-end;justify-content:space-between;gap:26px}
.sr-page .sr-gallery-heading>div{max-width:680px}
.sr-page .sr-gallery-heading>p{max-width:430px;margin:0 0 2px}
.sr-page .sr-gallery{padding:17px 18px 14px;border:1px solid #e7eadf;border-radius:22px;background:#fff;box-shadow:0 12px 32px rgba(43,54,25,.055)}
.sr-page .sr-gallery-toolbar{display:flex;align-items:center;justify-content:space-between;gap:15px;margin-bottom:14px}
.sr-page .sr-gallery-count{color:#7b876c;font-size:11px;font-weight:700}
.sr-page .sr-gallery-count strong{color:#456b25;font-size:13px}
.sr-page .sr-gallery-controls{display:flex;gap:7px}
.sr-page .sr-gallery-controls button,.sr-page .sr-lightbox-head button,.sr-page .sr-lightbox-stage button{display:grid;width:39px;height:39px;place-items:center;border:1px solid #e0e7d5;border-radius:50%;background:#f8faF4;color:#47712b;cursor:pointer;transition:background .18s,border-color .18s,transform .18s}
.sr-page .sr-gallery-controls button:hover,.sr-page .sr-lightbox-stage button:hover{transform:translateY(-1px);border-color:#bfd2a4;background:#edf4df}
.sr-page .sr-gallery-controls button:disabled{opacity:.35;cursor:not-allowed;transform:none}
.sr-page .sr-gallery-controls svg,.sr-page .sr-lightbox-stage button svg{width:18px;height:18px}
.sr-page .sr-gallery-track{display:grid;grid-auto-columns:minmax(0,calc((100% - 36px)/3));grid-auto-flow:column;gap:18px;overflow-x:auto;overscroll-behavior-x:contain;scroll-behavior:smooth;scroll-snap-type:x mandatory;touch-action:pan-x pan-y;scrollbar-width:none;padding:2px 2px 9px}
.sr-page .sr-gallery-track::-webkit-scrollbar{display:none}
.sr-page .sr-gallery-card{min-width:0;scroll-snap-align:start}
.sr-page .sr-gallery-open{display:flex;width:100%;height:100%;flex-direction:column;overflow:hidden;padding:0;border:1px solid #e8ecdf;border-radius:15px;background:#fff;text-align:left;cursor:zoom-in;transition:transform .2s,box-shadow .2s,border-color .2s}
.sr-page .sr-gallery-open:hover{transform:translateY(-2px);border-color:#c7d7b1;box-shadow:0 12px 24px rgba(44,61,24,.1)}
.sr-page .sr-gallery-open:focus-visible,.sr-page .sr-gallery-controls button:focus-visible,.sr-page .sr-lightbox button:focus-visible,.sr-page .sr-quick-nav a:focus-visible{outline:3px solid #9dbd6d;outline-offset:3px}
.sr-page .sr-gallery-image{position:relative;display:block;overflow:hidden;aspect-ratio:4/3;background:#eff1ea}
.sr-page .sr-gallery-image img{display:block;width:100%;height:100%;object-fit:cover;transition:transform .4s}
.sr-page .sr-gallery-open:hover .sr-gallery-image img{transform:scale(1.035)}
.sr-page .sr-gallery-zoom{position:absolute;right:11px;bottom:11px;display:grid;width:34px;height:34px;place-items:center;border:1px solid rgba(255,255,255,.7);border-radius:50%;background:rgba(32,57,20,.78);color:#fff;opacity:0;transform:scale(.88);transition:opacity .2s,transform .2s}
.sr-page .sr-gallery-zoom svg{width:17px;height:17px}
.sr-page .sr-gallery-open:hover .sr-gallery-zoom,.sr-page .sr-gallery-open:focus-visible .sr-gallery-zoom{opacity:1;transform:scale(1)}
.sr-page .sr-gallery-copy{display:grid;gap:5px;padding:12px 13px 14px}
.sr-page .sr-gallery-copy small{color:#91a179;font-size:8px;font-weight:950;letter-spacing:.1em}
.sr-page .sr-gallery-copy strong{color:#405b2b;font-size:12px;font-weight:900}
.sr-page .sr-gallery-copy>span{color:#7a846e;font-size:10px;line-height:1.4}
.sr-page .sr-gallery-progress{height:3px;overflow:hidden;border-radius:3px;background:#edf0e7}
.sr-page .sr-gallery-progress span{display:block;width:100%;height:100%;transform-origin:left;background:#8eb64b;transition:width .12s}
.sr-page .sr-gallery-foot{display:flex;align-items:center;justify-content:space-between;gap:15px;margin-top:11px;color:#828a77;font-size:9px}
.sr-page .sr-gallery-foot strong{display:flex;align-items:center;gap:7px;color:#5a762f;font-size:9px}
.sr-page .sr-gallery-foot svg{width:15px;height:15px}
.sr-page .sr-gallery-disclaimer{max-width:1050px;margin:14px 0 0;color:#909789;font-size:9px;line-height:1.65}
.sr-page .sr-lightbox{width:min(96vw,1400px);max-width:96vw;max-height:95vh;padding:14px 17px 17px;overflow:hidden;border:1px solid rgba(255,255,255,.18);border-radius:20px;background:#12170f;color:#fff;box-shadow:0 30px 100px rgba(0,0,0,.46)}
.sr-page .sr-lightbox::backdrop{background:rgba(7,11,5,.9);backdrop-filter:blur(5px)}
.sr-page .sr-lightbox-head{display:flex;align-items:center;justify-content:space-between;gap:16px;padding-bottom:10px;color:#e4ebda}
.sr-page .sr-lightbox-head>span{font-size:12px;font-weight:850;letter-spacing:.08em}
.sr-page .sr-lightbox-head button{border-color:rgba(255,255,255,.18);background:rgba(255,255,255,.08);color:#fff}
.sr-page .sr-lightbox-head button:hover{background:rgba(255,255,255,.16)}
.sr-page .sr-lightbox-head button svg{width:18px;height:18px}
.sr-page .sr-lightbox-stage{display:flex;min-height:200px;align-items:center;justify-content:space-between;gap:12px;touch-action:pan-y;user-select:none}
.sr-page .sr-lightbox-stage img{display:block;flex:1;min-width:0;width:calc(100% - 112px);max-width:calc(100% - 112px);height:min(76vh,870px);object-fit:contain;touch-action:pan-y;user-select:none;-webkit-user-drag:none}
.sr-page .sr-lightbox-stage button{flex:0 0 42px;width:42px;height:42px;border-color:rgba(255,255,255,.18);background:rgba(255,255,255,.08);color:#fff}
.sr-page .sr-lightbox-stage button:hover{background:rgba(255,255,255,.17)}
.sr-page .sr-lightbox-caption{display:flex;align-items:center;justify-content:center;gap:9px;flex-wrap:wrap;margin:10px 0 0;color:#c3ccb8;font-size:11px;text-align:center}
.sr-page .sr-lightbox-caption strong{color:#fff;font-size:12px}
.sr-page .sr-estimate{background:linear-gradient(135deg,#f8f9f2,#fffaf0)}
.sr-page .sr-estimate-grid{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(290px,.9fr);align-items:center;gap:clamp(30px,5vw,68px)}
.sr-page .sr-estimate-copy h2{margin-bottom:13px}
.sr-page .sr-estimate-copy>p{margin:0;color:#6b7562;font-size:13px;line-height:1.8}
.sr-page .sr-estimate-list{display:grid;gap:12px;margin-top:22px}
.sr-page .sr-estimate-list>div{display:flex;align-items:flex-start;gap:11px}
.sr-page .sr-estimate-list>div>svg{width:21px;height:21px;flex:none;margin-top:1px;color:#759b42}
.sr-page .sr-estimate-list p{display:grid;gap:4px;margin:0}
.sr-page .sr-estimate-list strong{color:#496432;font-size:11px;font-weight:900}
.sr-page .sr-estimate-list small{color:#79836f;font-size:10px;line-height:1.55}
.sr-page .sr-estimate-card{position:relative;overflow:hidden;padding:29px;border:1px solid #e6ebdb;border-radius:23px;background:#fff;box-shadow:0 15px 34px rgba(43,54,25,.07)}
.sr-page .sr-estimate-icon{display:grid;width:49px;height:49px;place-items:center;border-radius:16px;background:#eff5e5;color:#618c33}
.sr-page .sr-estimate-icon svg{width:25px;height:25px}
.sr-page .sr-estimate-eyebrow{display:block;margin-top:18px;color:#93a27e;font-size:8px;font-weight:950;letter-spacing:.14em}
.sr-page .sr-estimate-card h3{margin:8px 0 10px;color:#315021;font-size:27px;font-weight:950;letter-spacing:-.04em}
.sr-page .sr-estimate-card>p{margin:0;color:#6d7862;font-size:12px;line-height:1.75}
.sr-page .sr-estimate-free{display:flex;align-items:center;gap:10px;margin-top:19px;padding-top:16px;border-top:1px solid #eef0e9}
.sr-page .sr-estimate-free>svg{width:21px;height:21px;flex:none;color:#6a913b}
.sr-page .sr-estimate-free span{display:grid;gap:3px}
.sr-page .sr-estimate-free strong{color:#4b6c2c;font-size:11px;font-weight:900}
.sr-page .sr-estimate-free small{color:#8a9480;font-size:9px}
.sr-page .sr-faq-section{background:#fff}
.sr-page .sr-faq-grid{display:grid;grid-template-columns:minmax(0,.72fr) minmax(0,1.28fr);gap:clamp(30px,5vw,70px);align-items:start}
.sr-page .sr-faq-aside>p{margin:14px 0 0;color:#69745f;font-size:12px;line-height:1.8}
.sr-page .sr-faq-contact{display:flex;align-items:flex-start;gap:12px;margin-top:21px;padding:16px;border:1px solid #e4ead9;border-radius:16px;background:#f7f9f2}
.sr-page .sr-faq-contact>svg{width:22px;height:22px;flex:none;color:#719743}
.sr-page .sr-faq-contact>div{display:grid;gap:5px}
.sr-page .sr-faq-contact strong{color:#47632f;font-size:12px;font-weight:900}
.sr-page .sr-faq-contact span{color:#7a856f;font-size:10px}
.sr-page .sr-faq-contact a{display:inline-flex;align-items:center;gap:7px;margin-top:3px;color:#507e26;font-size:10px;font-weight:900}
.sr-page .sr-faq-contact a svg{width:15px;height:15px}
.sr-page .sr-faq-list{display:grid;gap:9px}
.sr-page .sr-faq-item{overflow:hidden;border:1px solid #e8ecdf;border-radius:15px;background:#fff;transition:border-color .2s,box-shadow .2s}
.sr-page .sr-faq-item[open]{border-color:#d2dfc1;box-shadow:0 7px 19px rgba(43,54,25,.045)}
.sr-page .sr-faq-item summary{display:grid;grid-template-columns:34px minmax(0,1fr) 22px;gap:12px;align-items:center;padding:16px 17px;cursor:pointer;list-style:none}
.sr-page .sr-faq-item summary::-webkit-details-marker{display:none}
.sr-page .sr-faq-item summary>span{display:grid;width:31px;height:31px;place-items:center;border-radius:10px;background:#f0f5e8;color:#729348;font-size:9px;font-weight:950}
.sr-page .sr-faq-item summary strong{color:#3c572a;font-size:12px;font-weight:900;line-height:1.5}
.sr-page .sr-faq-item summary>svg{width:18px;height:18px;color:#789b4a;transition:transform .2s}
.sr-page .sr-faq-item[open] summary>svg{transform:rotate(45deg)}
.sr-page .sr-faq-answer{padding:0 19px 16px 63px}
.sr-page .sr-faq-answer p{margin:0;color:#69745f;font-size:11px;line-height:1.75}
.sr-page .sr-related-section{padding:clamp(42px,5vw,70px) 0 0}
.sr-page .sr-related-head{display:flex;align-items:flex-end;justify-content:space-between;gap:20px;margin-bottom:20px}
.sr-page .sr-related-head h2{font-size:clamp(24px,2.7vw,34px)}
.sr-page .sr-related-head>a{display:inline-flex;align-items:center;gap:8px;color:#577d2e;font-size:11px;font-weight:900}
.sr-page .sr-related-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:11px}
.sr-page .sr-related-card{display:flex;min-height:83px;align-items:center;justify-content:space-between;gap:12px;padding:15px 17px;border:1px solid #e7eadf;border-radius:15px;background:#fff;transition:transform .2s,border-color .2s,box-shadow .2s}
.sr-page .sr-related-card:hover{transform:translateY(-2px);border-color:#cfddbd;box-shadow:0 9px 20px rgba(43,54,25,.07)}
.sr-page .sr-related-card>span{display:grid;gap:5px}
.sr-page .sr-related-card strong{color:#405b2b;font-size:11px;font-weight:900;line-height:1.4}
.sr-page .sr-related-card small{color:#849078;font-size:9px;line-height:1.4}
.sr-page .sr-related-card>svg{width:17px;height:17px;flex:none;color:#70933e}
.sr-page .sr-bottom-cta{display:flex;align-items:center;justify-content:space-between;gap:26px;margin-top:29px;padding:clamp(22px,3.4vw,36px);border-radius:22px;background:linear-gradient(110deg,#2c6415,#163f09);color:#fff;box-shadow:0 13px 30px rgba(33,71,16,.16)}
.sr-page .sr-bottom-cta .sr-kicker{margin-bottom:8px;color:#d5e4bd}
.sr-page .sr-bottom-cta h2{margin:0 0 7px;color:#fff;font-size:clamp(22px,2.5vw,31px);font-weight:900;line-height:1.12;letter-spacing:-.035em}
.sr-page .sr-bottom-cta p{margin:0;color:rgba(255,255,255,.72);font-size:11px;line-height:1.6}
.sr-page .sr-button-yellow{flex:none;background:linear-gradient(110deg,#ffe66a,#ffd21a);color:#2c4d14;box-shadow:0 7px 19px rgba(0,0,0,.14)}
.sr-page .sr-button-yellow:hover{box-shadow:0 10px 23px rgba(0,0,0,.2)}
@media(max-width:1050px){
 .sr-page .sr-intro-grid{grid-template-columns:minmax(0,1.15fr) minmax(250px,.85fr);gap:25px}
 .sr-page .sr-advantage-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
 .sr-page .sr-order-shell{grid-template-columns:minmax(0,.85fr) minmax(310px,1.15fr);gap:24px;padding:26px}
 .sr-page .sr-method-grid{grid-template-columns:1fr}
 .sr-page .sr-method-card{padding:19px}
 .sr-page .sr-method-card p{font-size:12px}
 .sr-page .sr-stage-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media(max-width:760px){
 .sr-page .sr-intro-grid{grid-template-columns:1fr}
 .sr-page .sr-intro-card{max-width:590px}
 .sr-page .sr-order-shell{grid-template-columns:1fr;padding:24px}
 .sr-page .sr-order-copy h2{max-width:650px}
 .sr-page .sr-editorial-grid{grid-template-columns:1fr;gap:25px}
 .sr-page .sr-editorial-reverse .sr-editorial-visual,.sr-page .sr-editorial-reverse .sr-editorial-copy{order:initial}
 .sr-page .sr-editorial-visual{max-width:590px}
 .sr-page .sr-editorial-visual img{height:clamp(250px,65vw,390px)}
 .sr-page .sr-scope-grid{grid-template-columns:1fr}
 .sr-page .sr-section-head-row,.sr-page .sr-gallery-heading{align-items:flex-start;flex-direction:column;gap:12px}
 .sr-page .sr-section-head-row>p,.sr-page .sr-gallery-heading>p{max-width:720px}
 .sr-page .sr-quality-grid,.sr-page .sr-estimate-grid,.sr-page .sr-faq-grid{grid-template-columns:1fr;gap:28px}
 .sr-page .sr-quality-list{grid-template-columns:repeat(2,minmax(0,1fr))}
 .sr-page .sr-related-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
 .sr-page .sr-gallery-track{grid-auto-columns:minmax(0,calc((100% - 14px)/2));gap:14px}
 .sr-page .sr-editorial-banner{grid-template-columns:1fr;width:min(calc(100% - 36px),680px)}
 .sr-page .sr-banner-image{min-height:280px}
}
@media(max-width:520px){
 .sr-page .sr-intro{padding:30px 0 28px}
 .sr-page .sr-intro-copy h2{font-size:34px}
 .sr-page .sr-lead{font-size:16px}
 .sr-page .sr-intro-actions{align-items:flex-start;flex-direction:column;gap:16px}
 .sr-page .sr-intro-card{padding:20px}
 .sr-page .sr-quick-nav{padding-inline:18px}
 .sr-page .sr-advantage-grid{gap:10px}
 .sr-page .sr-advantage-card{min-height:0;padding:17px 15px}
 .sr-page .sr-advantage-card h3{font-size:14px}
 .sr-page .sr-advantage-card p{font-size:10px}
 .sr-page .sr-order-shell{padding:18px;border-radius:22px}
 .sr-page .sr-form-card{padding:20px 16px;border-radius:18px}
 .sr-page .sr-stage-grid{grid-template-columns:1fr;gap:10px}
 .sr-page .sr-stage-card{padding:18px}
 .sr-page .sr-quality-list{grid-template-columns:1fr}
 .sr-page .sr-gallery{padding:12px}
 .sr-page .sr-gallery-track{grid-auto-columns:minmax(0,82%);gap:12px}
 .sr-page .sr-gallery-foot{align-items:flex-start;flex-direction:column;gap:8px}
 .sr-page .sr-gallery-disclaimer{font-size:8px}
 .sr-page .sr-gallery-image{aspect-ratio:4/3}
 .sr-page .sr-lightbox{width:96vw;max-width:96vw;padding:10px;border-radius:15px}
 .sr-page .sr-lightbox-stage{gap:6px}
 .sr-page .sr-lightbox-stage img{width:calc(100% - 82px);max-width:calc(100% - 82px);height:min(70vh,760px)}
 .sr-page .sr-lightbox-stage button{flex-basis:34px;width:34px;height:34px}
 .sr-page .sr-faq-item summary{grid-template-columns:29px minmax(0,1fr) 18px;gap:9px;padding:14px 12px}
 .sr-page .sr-faq-answer{padding:0 14px 14px 50px}
 .sr-page .sr-related-head{align-items:flex-start;flex-direction:column;gap:9px}
 .sr-page .sr-related-grid{grid-template-columns:1fr}
 .sr-page .sr-bottom-cta{align-items:flex-start;flex-direction:column;padding:23px}
 .sr-page .sr-bottom-cta .sr-button{width:100%}
}
@media(max-width:360px){
 .sr-page .sr-advantage-grid{grid-template-columns:1fr}
 .sr-page .sr-advantage-card{min-height:0}
 .sr-page .sr-form-head h3{font-size:22px}
}
@media(prefers-reduced-motion:reduce){
 .sr-page .sr-button,.sr-page .sr-advantage-card,.sr-page .sr-method-card,.sr-page .sr-related-card,.sr-page .sr-gallery-open,.sr-page .sr-gallery-image img,.sr-page .sr-gallery-zoom,.sr-page .sr-faq-item summary>svg{transition:none!important}
 .sr-page .sr-submit:hover .sr-submit-shine{animation:none}
}
'''

js = r'''(function(){
    'use strict';
    var root=document.querySelector('.sr-page');
    if(!root) return;

    var form=root.querySelector('#sr-order-form');
    if(form && form.dataset.ready!=='1'){
        form.dataset.ready='1';
        var phone=form.querySelector('input[name="phone"]');
        var submit=form.querySelector('button[type="submit"]');
        var status=form.querySelector('[role="status"]');
        if(phone){
            phone.addEventListener('input',function(){this.setCustomValidity('');});
            phone.addEventListener('blur',function(){
                if(!this.value.trim()) return;
                var digits=this.value.replace(/\D/g,'');
                if(digits.length<10 || digits.length>15){
                    this.setCustomValidity('Введите номер телефона с кодом страны или города.');
                }else{
                    this.setCustomValidity('');
                }
            });
        }
        form.addEventListener('submit',function(event){
            if(!form.reportValidity()){
                event.preventDefault();
                return;
            }
            if(phone){
                var digits=phone.value.replace(/\D/g,'');
                if(digits.length<10 || digits.length>15){
                    event.preventDefault();
                    phone.setCustomValidity('Введите номер телефона с кодом страны или города.');
                    phone.reportValidity();
                    return;
                }
                phone.setCustomValidity('');
            }
            if(submit){
                submit.disabled=true;
                submit.setAttribute('aria-busy','true');
            }
            if(status) status.textContent='Отправляем заявку…';
        });
    }

    var gallery=root.querySelector('[data-sr-gallery]');
    if(!gallery || gallery.dataset.ready==='1') return;
    gallery.dataset.ready='1';
    var track=gallery.querySelector('[data-sr-track]');
    var cards=Array.prototype.slice.call(gallery.querySelectorAll('.sr-gallery-card'));
    var previous=gallery.querySelector('[data-sr-prev]');
    var next=gallery.querySelector('[data-sr-next]');
    var current=gallery.querySelector('[data-sr-current]');
    var progress=gallery.querySelector('[data-sr-progress]');
    var dialog=root.querySelector('[data-sr-lightbox]');
    var lightImage=dialog&&dialog.querySelector('[data-sr-light-image]');
    var lightCount=dialog&&dialog.querySelector('[data-sr-light-count]');
    var lightTitle=dialog&&dialog.querySelector('[data-sr-light-title]');
    var lightCaption=dialog&&dialog.querySelector('[data-sr-light-caption]');
    var lightIndex=0;
    var lastTrigger=null;

    if(!track || !cards.length) return;

    function step(){
        var style=window.getComputedStyle(track);
        return (cards[0].getBoundingClientRect().width || 1) +
            (parseFloat(style.columnGap)||parseFloat(style.gap)||0);
    }
    function update(){
        var max=Math.max(0,track.scrollWidth-track.clientWidth);
        var unit=step();
        var start=Math.min(cards.length,Math.max(1,Math.floor((track.scrollLeft+unit*.15)/unit)+1));
        var visible=Math.max(1,Math.round(track.clientWidth/unit));
        if(current) current.textContent=String(start).padStart(2,'0')+'–'+String(Math.min(cards.length,start+visible-1)).padStart(2,'0');
        if(progress) progress.style.width=(max?Math.min(100,track.scrollLeft/max*100):100)+'%';
        if(previous) previous.disabled=track.scrollLeft<=3;
        if(next) next.disabled=track.scrollLeft>=max-3;
    }
    function move(direction){
        track.scrollBy({left:step()*direction,behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
    }
    previous&&previous.addEventListener('click',function(){move(-1);});
    next&&next.addEventListener('click',function(){move(1);});
    track.addEventListener('scroll',update,{passive:true});
    window.addEventListener('resize',update);

    function showPhoto(index){
        if(!dialog || !lightImage) return;
        lightIndex=(index+cards.length)%cards.length;
        var button=cards[lightIndex].querySelector('[data-sr-open]');
        if(!button) return;
        lightImage.src=button.getAttribute('data-full') || '';
        lightImage.alt=button.getAttribute('data-alt') || 'Фото-пример кровельных работ';
        if(lightTitle) lightTitle.textContent=button.getAttribute('data-title') || '';
        if(lightCaption) lightCaption.textContent=button.getAttribute('data-caption') || '';
        if(lightCount) lightCount.textContent=String(lightIndex+1).padStart(2,'0')+' / '+String(cards.length).padStart(2,'0');
    }
    function open(index,trigger){
        if(!dialog) return;
        lastTrigger=trigger || document.activeElement;
        showPhoto(index);
        if(!dialog.open) dialog.showModal();
        var close=dialog.querySelector('[data-sr-close]');
        close&&close.focus();
    }
    function close(){
        if(dialog&&dialog.open) dialog.close();
    }
    gallery.addEventListener('click',function(event){
        var button=event.target.closest('[data-sr-open]');
        if(!button || !gallery.contains(button)) return;
        event.preventDefault();
        open(Number(button.getAttribute('data-sr-open'))||0,button);
    });
    function lightMove(direction){showPhoto(lightIndex+direction);}
    var closeButton=dialog&&dialog.querySelector('[data-sr-close]');
    var lightPrev=dialog&&dialog.querySelector('[data-sr-light-prev]');
    var lightNext=dialog&&dialog.querySelector('[data-sr-light-next]');
    closeButton&&closeButton.addEventListener('click',close);
    lightPrev&&lightPrev.addEventListener('click',function(){lightMove(-1);});
    lightNext&&lightNext.addEventListener('click',function(){lightMove(1);});
    dialog&&dialog.addEventListener('click',function(event){if(event.target===dialog) close();});
    dialog&&dialog.addEventListener('keydown',function(event){
        if(event.key==='ArrowLeft'){event.preventDefault();lightMove(-1);}
        if(event.key==='ArrowRight'){event.preventDefault();lightMove(1);}
    });
    dialog&&dialog.addEventListener('close',function(){
        if(lightImage) lightImage.removeAttribute('src');
        if(lastTrigger&&lastTrigger.isConnected) lastTrigger.focus();
    });
    track.addEventListener('keydown',function(event){
        if(event.key==='ArrowRight'){event.preventDefault();move(1);}
        if(event.key==='ArrowLeft'){event.preventDefault();move(-1);}
    });
    update();
})();'''

# Validate the page is substantive and contains unique local anchors before writing.
if len(page)<8500:
    raise RuntimeError(f"Pilot page content is unexpectedly short ({len(page)} characters).")
if page.count('<h1')!=0:
    raise RuntimeError("The page must use the shared page-hero H1 only.")
for anchor in ["sr-advantages","contacts","sr-scope","sr-methods","sr-process","sr-gallery","sr-cost","sr-faq"]:
    if f'id="{anchor}"' not in page:
        raise RuntimeError(f"Missing target anchor {anchor}")

client.write_bytes(page_path,page.encode("utf-8"),create_parents=True)
client.write_bytes(css_path,css.encode("utf-8"),create_parents=True)
client.write_bytes(js_path,js.encode("utf-8"),create_parents=True)

# Re-read and fingerprint the deployed files; do not touch the reference page or shared nav/footer.
verified={}
# Commit the prepared shared-file changes and new page assets only after all transformations pass.
client.write_bytes("includes/head.php",head.encode("utf-8"),create_parents=False)
client.write_bytes("submit-application.php",endpoint.encode("utf-8"),create_parents=False)
client.write_bytes("uslugi/krovelnye-raboty/remont-protechek/index.php",route.encode("utf-8"),create_parents=False)

for rel in [page_path,css_path,js_path,"includes/head.php","submit-application.php","uslugi/krovelnye-raboty/remont-protechek/index.php"]:
    raw=client.read_bytes(rel)
    verified[rel]={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    if not raw:
        raise RuntimeError(f"Deployed file is empty: {rel}")

report={
    "status":"success",
    "pilot_url":"https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/",
    "content_characters":len(page),
    "faq_count":len(faqs),
    "benefit_count":len(advantages),
    "stage_count":len(stages),
    "gallery_count":len(gallery),
    "related_links":len(related),
    "gallery_images":[{"id":x["id"],"src":x["src"],"width":x["width"],"height":x["height"]} for x in gallery],
    "canonical":True,
    "form_post":"/submit-application.php",
    "form_type":"service",
    "service_identity_from_server_catalog":True,
    "shared_head_modified_for_canonical":True,
    "endpoint_extended_for_catalog_whitelisted_service":True,
    "common_header_footer_modified":False,
    "reference_page_modified":False,
    "route_config_htaccess_database_modified":False,
    "backups":[str(p.relative_to(artifacts)).replace("\\","/") for p in backup.rglob("*") if p.is_file()],
    "deployed_file_fingerprints":verified
}
(artifacts/"pilot-deployment-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
