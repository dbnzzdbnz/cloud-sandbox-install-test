import os,sys,json,hashlib
from pathlib import Path
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

api=SiteFilesApiClient.from_environment()
path="submit-application.php"
before=api.read_bytes(path)
text=before.decode("utf-8-sig")
old="""$headers=[
 'MIME-Version: 1.0',
 'From: Servis-Remstroi <no-reply@servis-remstroi.ru>',
 'Reply-To: alex_stroy2015@mail.ru',
 'Cc: 5954399@mail.ru',
 'Content-Type: multipart/alternative; boundary="'.$boundary.'"',
 'X-Mailer: PHP/'.PHP_VERSION,
];
try{
    $sent=mail('alex_stroy2015@mail.ru',$subject,$mailBody,implode("\\r\\n",$headers));
}catch(Throwable $e){
    $sent=false;
}
"""
new="""$senderAddress='admin@servis-remstroi.ru';
$recipientList='alex_stroy2015@mail.ru, 5954399@mail.ru';
$headers=[
 'MIME-Version: 1.0',
 'From: Servis-Remstroi <admin@servis-remstroi.ru>',
 'Reply-To: admin@servis-remstroi.ru',
 'Content-Type: multipart/alternative; boundary="'.$boundary.'"',
 'X-Mailer: PHP/'.PHP_VERSION,
];
try{
    // Timeweb requires the fifth mail() argument so the envelope sender
    // matches the visible From domain; otherwise it substitutes login@server.timeweb.ru.
    $sent=mail($recipientList,$subject,$mailBody,implode("\\r\\n",$headers),'-fadmin@servis-remstroi.ru');
}catch(Throwable $e){
    error_log('Servis-Remstroi application mail exception: '.get_class($e));
    $sent=false;
}
"""
if text.count(old)!=1:
    raise RuntimeError(f"Expected exactly one original mail block, found {text.count(old)}.")
after=text.replace(old,new,1)
if after.count("mail(")!=1:
    raise RuntimeError("Unexpected number of mail() calls in the application handler.")
if "no-reply@servis-remstroi.ru" in after or "Cc: 5954399@mail.ru" in after:
    raise RuntimeError("Old sender or duplicate Cc remains after replacement.")
try:
    api.write_bytes(path,after.encode("utf-8"),create_parents=False)
    readback=api.read_bytes(path)
    verified=readback.decode("utf-8-sig")
    checks={
      "single_mail_call":verified.count("mail(")==1,
      "visible_from_admin":verified.count("From: Servis-Remstroi <admin@servis-remstroi.ru>")==1,
      "envelope_from_admin":verified.count("'-fadmin@servis-remstroi.ru'")==1,
      "both_recipients":verified.count("alex_stroy2015@mail.ru, 5954399@mail.ru")==1,
      "reply_to_admin":verified.count("Reply-To: admin@servis-remstroi.ru")==1,
      "no_legacy_sender":"no-reply@servis-remstroi.ru" not in verified
    }
    if not all(checks.values()):
        api.write_bytes(path,before,create_parents=False)
        raise RuntimeError("Read-back verification failed; original handler restored: "+repr(checks))
except Exception:
    # Preserve the original file if the new version could not be verified.
    try:
        if api.read_bytes(path)!=before:
            api.write_bytes(path,before,create_parents=False)
    except Exception:
        pass
    raise

# DNS information is public; record it as a delivery-readiness diagnostic.
php=r'''
$names = ['servis-remstroi.ru','_dmarc.servis-remstroi.ru','dkim._domainkey.servis-remstroi.ru','mail._domainkey.servis-remstroi.ru'];
$out=[];
foreach($names as $name){
  $rows=@dns_get_record($name,DNS_TXT);
  $out[$name]=[];
  if(is_array($rows)) foreach($rows as $row) $out[$name][]=(string)($row['txt']??'');
}
$spf=[];
foreach(($out['servis-remstroi.ru']??[]) as $txt) if(stripos($txt,'v=spf1')===0) $spf[]=$txt;
echo json_encode([
 'spf_records'=>$spf,
 'dmarc_records'=>$out['_dmarc.servis-remstroi.ru']??[],
 'dkim_records'=>[
   'dkim'=>$out['dkim._domainkey.servis-remstroi.ru']??[],
   'mail'=>$out['mail._domainkey.servis-remstroi.ru']??[]
 ]
],JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES);
'''
dns=api.execute_php(php,request_timeout_seconds=60)
report={
 "status":"patched",
 "file":path,
 "sha256_before":hashlib.sha256(before).hexdigest(),
 "sha256_after":hashlib.sha256(readback).hexdigest(),
 "bytes_before":len(before),
 "bytes_after":len(readback),
 "readback_checks":checks,
 "dns_diagnostic":dns,
 "mail_transport":"PHP mail() via the configured Timeweb Exim/sendmail path",
 "smtp_credentials_present":False,
 "database_accessed":False,
 "database_modified":False
}
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
(out/"mail_handler_fix_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
