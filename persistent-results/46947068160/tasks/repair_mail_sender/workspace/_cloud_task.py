import os,sys,json,hashlib
from pathlib import Path
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

api=SiteFilesApiClient.from_environment()
path="submit-application.php"
before=api.read_bytes(path)
source=before.decode("utf-8-sig")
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
new="""$recipientList='alex_stroy2015@mail.ru, 5954399@mail.ru';
$headers=[
 'MIME-Version: 1.0',
 'From: Servis-Remstroi <admin@servis-remstroi.ru>',
 'Reply-To: admin@servis-remstroi.ru',
 'Content-Type: multipart/alternative; boundary="'.$boundary.'"',
 'X-Mailer: PHP/'.PHP_VERSION,
];
try{
    // Timeweb requires an explicit envelope sender via mail() fifth argument.
    $sent=mail($recipientList,$subject,$mailBody,implode("\\r\\n",$headers),'-fadmin@servis-remstroi.ru');
}catch(Throwable $e){
    error_log('Servis-Remstroi mail exception: '.get_class($e));
    $sent=false;
}
"""
if source.count(old)!=1:
    raise RuntimeError("The exact original mail block was not found exactly once; no site file was changed.")
if "admin@servis-remstroi.ru" in source:
    raise RuntimeError("The expected old sender is no longer present; refusing a second patch.")
updated=source.replace(old,new,1)
if updated.count("From: Servis-Remstroi <admin@servis-remstroi.ru>")!=1:
    raise RuntimeError("New From header uniqueness check failed.")
if updated.count("'-fadmin@servis-remstroi.ru'")!=1:
    raise RuntimeError("New envelope sender uniqueness check failed.")
if updated.count("'alex_stroy2015@mail.ru, 5954399@mail.ru'")!=1:
    raise RuntimeError("Both recipient addresses are not set in the To field.")
if "no-reply@servis-remstroi.ru" in updated or "Cc: 5954399@mail.ru" in updated:
    raise RuntimeError("Legacy sender or Cc header still exists.")
changed=False
try:
    api.write_bytes(path,updated.encode("utf-8"),create_parents=False)
    changed=True
    readback=api.read_bytes(path)
    actual=readback.decode("utf-8-sig")
    checks={
      "visible_from_admin":actual.count("From: Servis-Remstroi <admin@servis-remstroi.ru>")==1,
      "envelope_from_admin":actual.count("'-fadmin@servis-remstroi.ru'")==1,
      "both_recipients_in_to":actual.count("'alex_stroy2015@mail.ru, 5954399@mail.ru'")==1,
      "reply_to_admin":actual.count("Reply-To: admin@servis-remstroi.ru")==1,
      "old_no_reply_removed":"no-reply@servis-remstroi.ru" not in actual,
      "old_cc_removed":"Cc: 5954399@mail.ru" not in actual
    }
    if not all(checks.values()):
        raise RuntimeError("Read-back verification failed: "+repr(checks))
except Exception:
    if changed:
        try:
            api.write_bytes(path,before,create_parents=False)
        except Exception as rollback_exc:
            raise RuntimeError("Patch and rollback failed: "+type(rollback_exc).__name__)
    raise

report={
 "status":"patched",
 "file":path,
 "sha256_before":hashlib.sha256(before).hexdigest(),
 "sha256_after":hashlib.sha256(readback).hexdigest(),
 "bytes_before":len(before),
 "bytes_after":len(readback),
 "readback_checks":checks,
 "from":"admin@servis-remstroi.ru",
 "envelope_from":"admin@servis-remstroi.ru",
 "to":["alex_stroy2015@mail.ru","5954399@mail.ru"],
 "transport":"PHP mail() with explicit Timeweb envelope sender (-f)",
 "database_accessed":False,
 "database_modified":False
}
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
(out/"mail_handler_fix_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
