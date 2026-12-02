import os,sys,json
from pathlib import Path
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
php = r'''
$names = [
 "servis-remstroi.ru",
 "_dmarc.servis-remstroi.ru",
 "mail._domainkey.servis-remstroi.ru",
 "default._domainkey.servis-remstroi.ru",
 "selector1._domainkey.servis-remstroi.ru",
 "s1._domainkey.servis-remstroi.ru"
];
$out = [];
foreach ($names as $name) {
  $rows = @dns_get_record($name, DNS_TXT);
  $out[$name] = [];
  if (is_array($rows)) {
    foreach ($rows as $row) {
      $txt = (string)($row['txt'] ?? '');
      // TXT records contain public DNS values only; private key records are never queried here.
      $out[$name][] = $txt;
    }
  }
}
$spf = [];
foreach (($out['servis-remstroi.ru'] ?? []) as $txt) {
  if (stripos($txt, 'v=spf1') === 0) $spf[] = $txt;
}
$dmarc = $out['_dmarc.servis-remstroi.ru'] ?? [];
echo json_encode([
 'spf_records' => $spf,
 'dmarc_records' => $dmarc,
 'dkim_txt_records' => [
   'mail' => $out['mail._domainkey.servis-remstroi.ru'] ?? [],
   'default' => $out['default._domainkey.servis-remstroi.ru'] ?? [],
   'selector1' => $out['selector1._domainkey.servis-remstroi.ru'] ?? [],
   's1' => $out['s1._domainkey.servis-remstroi.ru'] ?? []
 ]
], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
'''
runtime=api.execute_php(php,request_timeout_seconds=60)
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
report={"php_dns_diagnostic":runtime}
(out/"domain_mail_dns.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
if runtime.get("ok") is not True:
    raise RuntimeError("Could not run DNS diagnostic on the hosting PHP runtime.")
