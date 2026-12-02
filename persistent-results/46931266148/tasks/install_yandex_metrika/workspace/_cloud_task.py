import os, sys, json, hashlib, urllib.request, re
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

api = SiteFilesApiClient.from_environment()
head_path = "includes/head.php"
header_path = "includes/header.php"
head_before = api.read_bytes(head_path)
header_before = api.read_bytes(header_path)
head_text = head_before.decode("utf-8-sig")
header_text = header_before.decode("utf-8-sig")

counter_id = "114836291"
if counter_id in head_text or counter_id in header_text or "mc.yandex.ru" in head_text or "mc.yandex.ru" in header_text:
    raise RuntimeError("A Yandex.Metrika snippet already exists in one of the shared includes; refusing to create a duplicate.")
if head_text.lower().count("</head>") != 1:
    raise RuntimeError("Expected exactly one closing </head> in includes/head.php.")
if header_text.find("?>") < 0:
    raise RuntimeError("Could not locate the end of the PHP preamble in includes/header.php.")

script = """<!-- Yandex.Metrika counter -->
<script type="text/javascript">
    (function(m,e,t,r,i,k,a){
        m[i]=m[i]||function(){(m[i].a=m[i].a||[]).push(arguments)};
        m[i].l=1*new Date();
        for (var j = 0; j < document.scripts.length; j++) {if (document.scripts[j].src === r) { return; }}
        k=e.createElement(t),a=e.getElementsByTagName(t)[0],k.async=1,k.src=r,a.parentNode.insertBefore(k,a)
    })(window, document,'script','https://mc.yandex.ru/metrika/tag.js?id=114836291', 'ym');

    ym(114836291, 'init', {ssr:true, webvisor:true, clickmap:true, ecommerce:"dataLayer", referrer: document.referrer, url: location.href, accurateTrackBounce:true, trackLinks:true});
</script>
<!-- /Yandex.Metrika counter -->
"""
noscript = """<!-- Yandex.Metrika counter: noscript fallback -->
<noscript><div><img src="https://mc.yandex.ru/watch/114836291" style="position:absolute; left:-9999px;" alt="" /></div></noscript>
<!-- /Yandex.Metrika counter: noscript fallback -->
"""
head_new = head_text.replace("</head>", script + "\n</head>", 1)
php_end = header_text.find("?>") + 2
header_new = header_text[:php_end] + "\n\n" + noscript + header_text[php_end:]

changed = []
try:
    api.write_bytes(head_path, head_new.encode("utf-8"), create_parents=False)
    changed.append(head_path)
    api.write_bytes(header_path, header_new.encode("utf-8"), create_parents=False)
    changed.append(header_path)

    head_after = api.read_bytes(head_path).decode("utf-8-sig")
    header_after = api.read_bytes(header_path).decode("utf-8-sig")
    if head_after.count("ym(114836291, 'init'") != 1:
        raise RuntimeError("Read-back verification failed: init call count is not exactly one in the shared head.")
    if head_after.index("<!-- Yandex.Metrika counter -->") > head_after.index("</head>"):
        raise RuntimeError("Read-back verification failed: counter script is outside the head.")
    if header_after.count("https://mc.yandex.ru/watch/114836291") != 1:
        raise RuntimeError("Read-back verification failed: noscript pixel count is not exactly one in the shared header.")
except Exception:
    # Roll back any shared file successfully written before the failure.
    rollback_errors = []
    if header_path in changed:
        try: api.write_bytes(header_path, header_before, create_parents=False)
        except Exception as exc: rollback_errors.append("header: " + type(exc).__name__)
    if head_path in changed:
        try: api.write_bytes(head_path, head_before, create_parents=False)
        except Exception as exc: rollback_errors.append("head: " + type(exc).__name__)
    raise RuntimeError("Counter installation failed; rollback errors: " + repr(rollback_errors))

# Confirm the exact code is delivered on every public URL listed in the sitemap.
urls = []
sitemap_url = "https://servis-remstroi.ru/sitemap.xml"
try:
    with urllib.request.urlopen(urllib.request.Request(sitemap_url, headers={"User-Agent":"Mozilla/5.0"}), timeout=30) as resp:
        sitemap = resp.read(4 * 1024 * 1024).decode("utf-8", "replace")
    urls = re.findall(r"<loc>\s*(https?://[^<]+)\s*</loc>", sitemap, re.I)
except Exception as exc:
    sitemap_error = type(exc).__name__ + ": " + str(exc)
    sitemap_error = sitemap_error[:300]
else:
    sitemap_error = None

if not urls:
    urls = [
      "https://servis-remstroi.ru/",
      "https://servis-remstroi.ru/kontakty/",
      "https://servis-remstroi.ru/otzyvy/",
      "https://servis-remstroi.ru/uslugi/",
      "https://servis-remstroi.ru/privacy/",
      "https://servis-remstroi.ru/spasibo/"
    ]

checks = []
for url in urls:
    entry = {"url": url}
    try:
        req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 (compatible; CloudSandboxCounterCheck/1.0)"})
        with urllib.request.urlopen(req, timeout=25) as resp:
            html = resp.read(5 * 1024 * 1024).decode("utf-8", "replace")
            head_pos = html.lower().find("<head")
            head_end = html.lower().find("</head>")
            body_pos = html.lower().find("<body")
            script_pos = html.find("ym(114836291, 'init'")
            noscript_pos = html.find("https://mc.yandex.ru/watch/114836291")
            script_count = html.count("ym(114836291, 'init'")
            pixel_count = html.count("https://mc.yandex.ru/watch/114836291")
            script_in_head = head_pos >= 0 and script_pos > head_pos and script_pos < head_end
            noscript_in_body = body_pos >= 0 and noscript_pos > body_pos
            entry.update({
                "http_status": resp.status,
                "init_count": script_count,
                "noscript_pixel_count": pixel_count,
                "script_in_head": script_in_head,
                "noscript_in_body": noscript_in_body,
                "ok": resp.status == 200 and script_count == 1 and pixel_count == 1 and script_in_head and noscript_in_body
            })
    except Exception as exc:
        entry.update({"error": type(exc).__name__ + ": " + str(exc), "ok": False})
    checks.append(entry)

report = {
    "status": "success" if all(item.get("ok") for item in checks) else "verification_incomplete",
    "counter_id": counter_id,
    "files_changed": changed,
    "head_before_sha256": hashlib.sha256(head_before).hexdigest(),
    "head_after_sha256": hashlib.sha256(api.read_bytes(head_path)).hexdigest(),
    "header_before_sha256": hashlib.sha256(header_before).hexdigest(),
    "header_after_sha256": hashlib.sha256(api.read_bytes(header_path)).hexdigest(),
    "head_bytes_before": len(head_before),
    "head_bytes_after": len(api.read_bytes(head_path)),
    "header_bytes_before": len(header_before),
    "header_bytes_after": len(api.read_bytes(header_path)),
    "sitemap_urls": len(urls),
    "sitemap_error": sitemap_error,
    "checks_passed": sum(1 for item in checks if item.get("ok")),
    "checks_failed": [item for item in checks if not item.get("ok")],
    "database_accessed": False,
    "database_modified": False
}
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
(out/"yandex_metrika_install_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
if report["status"] != "success":
    raise RuntimeError("Counter was installed in shared includes but some route verification checks did not pass; inspect yandex_metrika_install_report.json.")
