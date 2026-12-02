import os,sys,json,re,hashlib
from pathlib import Path
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
selected=[
 "submit-application.php","includes/after-footer.php","includes/footer.php","includes/head.php",
 "pages/service-category-rich.php","pages/service-placeholder.php","pages/service-zalivka-fundamentov.php",
 "pages/service-remont-protechek.php","pages/service-obshivka-saydingom.php","pages/services-index-rich.php",
 "pages/contacts.php","index.php","index.html",".htaccess"
]
files={}
for p in selected:
 try:
  raw=api.read_bytes(p)
  txt=raw.decode("utf-8-sig","replace")
  files[p]=txt
 except Exception as e:
  files[p]="READ_ERROR: "+type(e).__name__+": "+str(e)
config_listing=api.list_dir("config",limit=500)
includes_listing=api.list_dir("includes",limit=500)
def extract_forms(text):
 out=[]
 for m in re.finditer(r"<form\\b[^>]*>.*?</form>",text,re.I|re.S):
  s=m.group(0)
  # retain relevant attributes and input/select names; no user data is present in PHP source.
  out.append(s[:12000])
 return out
forms={}
for p,txt in files.items():
 if isinstance(txt,str) and not txt.startswith("READ_ERROR"):
  found=extract_forms(txt)
  if found: forms[p]=found
# PHP runtime diagnostics: expose capabilities and boolean configuration only, never secrets.
php_code = r'''
$sendmailPath = (string) ini_get('sendmail_path');
$smtp = (string) ini_get('SMTP');
$smtpPort = (string) ini_get('smtp_port');
$from = (string) ini_get('sendmail_from');
$envNames = ['SMTP_HOST','SMTP_PORT','SMTP_USER','SMTP_USERNAME','SMTP_PASS','SMTP_PASSWORD','MAIL_HOST','MAIL_PORT','MAIL_USERNAME','MAIL_PASSWORD','MAIL_FROM','MAIL_FROM_ADDRESS'];
$envPresence = [];
foreach ($envNames as $name) {
    $value = getenv($name);
    $envPresence[$name] = ($value !== false && $value !== '');
}
$result = [
 'php_version' => PHP_VERSION,
 'mail_function_exists' => function_exists('mail'),
 'sendmail_path_configured' => trim($sendmailPath) !== '',
 'sendmail_path_executable_name' => $sendmailPath !== '' ? basename(strtok($sendmailPath, ' ')) : '',
 'smtp_ini_host_configured' => $smtp !== '',
 'smtp_ini_port' => $smtpPort,
 'sendmail_from_configured' => $from !== '',
 'sendmail_from' => $from,
 'openssl_loaded' => extension_loaded('openssl'),
 'dns_get_record_available' => function_exists('dns_get_record'),
 'environment_variable_presence' => $envPresence
];
if (function_exists('dns_get_record')) {
  $mx = @dns_get_record('servis-remstroi.ru', DNS_MX);
  $result['domain_mx_records'] = [];
  if (is_array($mx)) foreach ($mx as $row) $result['domain_mx_records'][] = ['host'=>$row['target']??'', 'priority'=>$row['pri']??null];
}
echo json_encode($result, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
'''
try:
 runtime=api.execute_php(php_code,request_timeout_seconds=60)
except Exception as e:
 runtime={"error":type(e).__name__+": "+str(e)}
report={"selected_files":files,"form_markup":forms,"config_listing":config_listing,"includes_listing":includes_listing,"php_runtime":runtime}
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
(out/"form_pipeline_sources.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
for p,txt in files.items():
 print("\n========== "+p+" ==========")
 if p=="includes/after-footer.php" and len(txt)>0:
  lines=txt.splitlines()
  for a,b in [(740,1040),(2360,2440)]:
   print("\n--- lines",a,"-",b,"---")
   print("\n".join(f"{i+1}: {line}" for i,line in enumerate(lines[a-1:b],start=a-1)))
 else:
  print(txt[:32000])
print("\n========== CONFIG LISTING ==========")
print(json.dumps(config_listing,ensure_ascii=False,indent=2))
print("\n========== FORM MARKUP ==========")
print(json.dumps(forms,ensure_ascii=False,indent=2)[:30000])
print("\n========== PHP RUNTIME ==========")
print(json.dumps(runtime,ensure_ascii=False,indent=2))
