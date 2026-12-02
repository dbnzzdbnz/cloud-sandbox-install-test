<?php
declare(strict_types=1);
require_once __DIR__ . '/includes/bootstrap.php';

if (session_status() !== PHP_SESSION_ACTIVE) {
    $secure = isset($_SERVER['HTTPS']) && $_SERVER['HTTPS'] !== 'off';
    session_set_cookie_params(['lifetime'=>0,'path'=>'/','secure'=>$secure,'httponly'=>true,'samesite'=>'Lax']);
    session_start();
}

function render_application_response(int $statusCode, string $title, string $message, string $backHref): never
{
    http_response_code($statusCode);
    header('Content-Type: text/html; charset=UTF-8');
    $pageMetaTitle=$title.' — Servis-Remstroi';
    $pageMetaDescription=$message;
    $pageHeroTitle=$title;
    $pageHeroBreadcrumbs=[];
    $safeBack=htmlspecialchars($backHref,ENT_QUOTES|ENT_SUBSTITUTE,'UTF-8');
    $safeMessage=htmlspecialchars($message,ENT_QUOTES|ENT_SUBSTITUTE,'UTF-8');
    ?><!doctype html>
<html lang="ru"><?php require APP_ROOT.'/includes/head.php'; ?><body>
<?php require APP_ROOT.'/includes/header.php'; ?>
<main id="top" class="application-feedback-page">
<?php require APP_ROOT.'/includes/page-hero.php'; ?>
<section class="wrap" style="padding:42px 0 84px">
 <div style="max-width:720px;margin:0 auto;padding:clamp(26px,5vw,48px);background:#fff;border:1px solid #e8e4d8;border-radius:26px;box-shadow:0 16px 42px rgba(39,59,20,.08);text-align:center">
  <div style="width:64px;height:64px;margin:0 auto 18px;display:grid;place-items:center;border-radius:50%;background:#edf4df;color:#46731a">
   <svg viewBox="0 0 48 48" width="34" height="34" fill="none" aria-hidden="true"><path d="M24 7a17 17 0 1 0 0 34 17 17 0 0 0 0-34Z" stroke="currentColor" stroke-width="2.4"/><path d="m15 24 6 6 12-13" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/></svg>
  </div>
  <p style="margin:0 auto 26px;max-width:560px;color:#625b4b;font-size:16px;line-height:1.75"><?= $safeMessage ?></p>
  <a href="<?= $safeBack ?>" style="display:inline-flex;align-items:center;justify-content:center;min-height:50px;padding:13px 24px;border-radius:14px;background:#416f16;color:#fff;text-decoration:none;font-weight:800">Вернуться на сайт</a>
  <p style="margin:18px 0 0;color:#7a7467;font-size:13px;line-height:1.6">Также можно позвонить: <a href="tel:+79152925564" style="color:#416f16;font-weight:800">8 (915) 292-55-64</a></p>
 </div>
</section>
</main>
<?php require APP_ROOT.'/includes/footer.php'; ?>
<?php require APP_ROOT.'/includes/after-footer.php'; ?>
<?php
    exit;
}

function clean_application_value(mixed $value, int $maxLength): string
{
    if (!is_string($value)) return '';
    $value=trim(strip_tags($value));
    $value=preg_replace('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/u','',$value)??'';
    $value=preg_replace('/[ \t]{2,}/u',' ',$value)??$value;
    return function_exists('mb_substr')?mb_substr($value,0,$maxLength,'UTF-8'):substr($value,0,$maxLength);
}

function safe_back_link(): string
{
    $fallback='/';
    $referer=(string)($_SERVER['HTTP_REFERER']??'');
    if($referer==='') return $fallback;
    $parsed=parse_url($referer);
    $host=strtolower((string)($parsed['host']??''));
    if(!in_array($host,['servis-remstroi.ru','www.servis-remstroi.ru'],true)) return $fallback;
    $path=(string)($parsed['path']??'/');
    if($path===''||$path[0]!=='/'||str_starts_with($path,'//')) return $fallback;
    return $path.(isset($parsed['query'])?'?'.$parsed['query']:'').'#contacts';
}

$host=strtolower((string)($_SERVER['HTTP_HOST']??'servis-remstroi.ru'));
$host=preg_replace('/:\d+$/','',$host)??$host;
if(!in_array($host,['servis-remstroi.ru','www.servis-remstroi.ru'],true)){
    render_application_response(400,'Не удалось обработать заявку','Проверьте адрес сайта и повторите попытку.','/');
}
$origin=(string)($_SERVER['HTTP_ORIGIN']??'');
if($origin!==''){
    $originHost=strtolower((string)parse_url($origin,PHP_URL_HOST));
    if($originHost!==''&&!in_array($originHost,['servis-remstroi.ru','www.servis-remstroi.ru'],true)){
        render_application_response(403,'Запрос отклонён','Форма принимает заявки только с сайта Servis-Remstroi.','/');
    }
}
if(($_SERVER['REQUEST_METHOD']??'')!=='POST'){
    header('Allow: POST');
    render_application_response(405,'Нужна отправка формы','Откройте страницу сайта и заполните одну из форм заявки.','/');
}
if((int)($_SERVER['CONTENT_LENGTH']??0)>12000){
    render_application_response(413,'Слишком большой запрос','Сократите текст заявки и отправьте форму повторно.',safe_back_link());
}
$honeypot=clean_application_value($_POST['website']??'',200);
if($honeypot!==''){
    header('Location: /spasibo/',true,303);
    exit;
}
$last=(int)($_SESSION['application_last_submit']??0);
if($last>0&&(time()-$last)<20){
    render_application_response(429,'Подождите немного','Заявка уже недавно отправлялась из этого браузера. Подождите 20 секунд и повторите попытку.',safe_back_link());
}
$formType=clean_application_value($_POST['form_type']??'',24);
if(!in_array($formType,['callback','foundation','service'],true)){
    render_application_response(422,'Не удалось проверить форму','Обновите страницу и заполните форму ещё раз.',safe_back_link());
}
$name=clean_application_value($_POST['name']??'',80);
$phone=clean_application_value($_POST['phone']??'',40);
$digits=preg_replace('/\D+/','',$phone)??'';
$agreement=isset($_POST['agreement'])&&(string)$_POST['agreement']!=='';
$details=clean_application_value($_POST['details']??'',700);
$nameLength=function_exists('mb_strlen')?mb_strlen($name,'UTF-8'):strlen($name);
if($nameLength<2||strlen($digits)<10||strlen($digits)>15||!$agreement){
    render_application_response(422,'Проверьте заполнение формы','Укажите имя, корректный номер телефона и подтвердите согласие на обработку персональных данных.',safe_back_link());
}
$serviceOptions=['Нужна консультация','Фундаментные работы','Кровельные работы','Наружная отделка','Внутренняя отделка','Ремонт и реконструкция','Пристройки и террасы'];
$foundationOptions=['Пока не определился — нужна консультация','Ленточный фундамент','Монолитная плита','Ростверк и опоры','Отдельное бетонное основание','Нужна только заливка бетона'];
if($formType==='callback'){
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
}
$submittedAt=(new DateTimeImmutable('now',new DateTimeZone('Europe/Moscow')))->format('d.m.Y H:i').' (МСК)';
$values=['Имя'=>$name,'Телефон'=>$phone,$typeLabel=>$typeValue,'Регион'=>'Москва и Московская область','Дата и время'=>$submittedAt];
if($details!=='') $values['Комментарий']=$details;
$escape=static fn(string $v):string=>htmlspecialchars($v,ENT_QUOTES|ENT_SUBSTITUTE,'UTF-8');
$rows='';
$plainLines=[];
foreach($values as $label=>$value){
    $rows.='<tr><td style="padding:12px 14px;border-bottom:1px solid #eee9dc;color:#716b5c;font-size:14px;vertical-align:top;width:34%;">'.$escape($label).'</td><td style="padding:12px 14px;border-bottom:1px solid #eee9dc;color:#263b16;font-size:15px;font-weight:700;line-height:1.55;vertical-align:top;">'.nl2br($escape($value)).'</td></tr>';
    $plainLines[]=$label.': '.$value;
}
$plain="Новая заявка с сайта Servis-Remstroi\n\n".implode("\n",$plainLines)."\n\nТелефон компании: 8 (915) 292-55-64\nСайт: https://servis-remstroi.ru/";
$plain=wordwrap($plain,72,"\r\n",true);
$html='<!doctype html><html lang="ru"><body style="margin:0;padding:24px 10px;background:#f6f3e9;font-family:Arial,Helvetica,sans-serif;color:#293d1a;">'
 .'<table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="max-width:680px;margin:0 auto;background:#fff;border:1px solid #e8e2d3;border-radius:18px;overflow:hidden;">'
 .'<tr><td style="padding:28px 30px;background:#294b16;background-image:linear-gradient(120deg,#294b16,#547c25);color:#fff;"><div style="font-size:11px;font-weight:bold;letter-spacing:2px;color:#d9e8bf;">SERVIS-REMSTROI</div><div style="margin-top:12px;font-size:25px;line-height:1.2;font-weight:bold;">Новая заявка</div><div style="margin-top:7px;font-size:14px;line-height:1.5;color:#edf4e3;">'.$escape($requestTitle).'</div></td></tr>'
 .'<tr><td style="padding:24px 30px 12px;"><p style="margin:0 0 16px;color:#635d50;font-size:14px;line-height:1.6;">На сайте оставлена новая заявка. Данные посетителя:</p><table role="presentation" cellpadding="0" cellspacing="0" border="0" width="100%" style="border-collapse:collapse;">'.$rows.'</table></td></tr>'
 .'<tr><td style="padding:22px 30px;background:#fff9e9;"><div style="font-size:13px;line-height:1.7;color:#625b4d;">Servis-Remstroi · Москва и Московская область<br><a href="tel:+79152925564" style="color:#416f16;font-weight:bold;text-decoration:none;">8 (915) 292-55-64</a> · <a href="https://servis-remstroi.ru/" style="color:#416f16;text-decoration:none;">servis-remstroi.ru</a></div></td></tr></table></body></html>';
$boundary='=_ServisRemstroi_'.bin2hex(random_bytes(16));
$mailBody='--'.$boundary."\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: 8bit\r\n\r\n".$plain."\r\n"
 .'--'.$boundary."\r\nContent-Type: text/html; charset=UTF-8\r\nContent-Transfer-Encoding: 8bit\r\n\r\n".$html."\r\n"
 .'--'.$boundary."--\r\n";
$subjectText='Новая заявка с сайта Servis-Remstroi — '.$requestTitle;
$subject='=?UTF-8?B?'.base64_encode($subjectText).'?=';
$headers=[
 'MIME-Version: 1.0',
 'From: Servis-Remstroi <no-reply@servis-remstroi.ru>',
 'Reply-To: alex_stroy2015@mail.ru',
 'Cc: 5954399@mail.ru',
 'Content-Type: multipart/alternative; boundary="'.$boundary.'"',
 'X-Mailer: PHP/'.PHP_VERSION,
];
try{
    $sent=mail('alex_stroy2015@mail.ru',$subject,$mailBody,implode("\r\n",$headers));
}catch(Throwable $e){
    $sent=false;
}
if(!$sent){
    render_application_response(503,'Не удалось отправить заявку','Почтовый сервис временно не принял сообщение. Заявка не отправлена — попробуйте ещё раз или позвоните нам по телефону 8 (915) 292-55-64.',safe_back_link());
}
$_SESSION['application_last_submit']=time();
session_write_close();
header('Location: /spasibo/',true,303);
exit;
