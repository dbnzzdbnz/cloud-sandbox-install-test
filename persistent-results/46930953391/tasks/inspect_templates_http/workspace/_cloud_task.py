import os, sys, json, re, urllib.request, urllib.error
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api = SiteFilesApiClient.from_environment()
selected = [
 "includes/head.php","includes/after-footer.php","includes/footer.php",
 "includes/bootstrap.php","includes/header.php","index.php",
 "pages/home.php","pages/contacts.php","pages/reviews.php"
]
files = {}
for path in selected:
    try:
        files[path] = api.read_bytes(path).decode("utf-8-sig")
    except Exception as exc:
        files[path] = "READ_ERROR: " + type(exc).__name__ + ": " + str(exc)
search_terms = ["mc.yandex.ru","metrika","ym(114836291","googletagmanager","google-analytics"]
matches = {term: [p for p,t in files.items() if isinstance(t,str) and term.lower() in t.lower()] for term in search_terms}
pages = [
 "https://servis-remstroi.ru/",
 "https://servis-remstroi.ru/kontakty/",
 "https://servis-remstroi.ru/otzyvy/",
 "https://servis-remstroi.ru/uslugi/",
 "https://servis-remstroi.ru/privacy/",
]
browser_results = []
for url in pages:
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 (compatible; CloudSandboxAudit/1.0)"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read(5*1024*1024).decode("utf-8","replace")
            src = re.findall(r'<script[^>]+src=["\']([^"\']*mc\.yandex\.ru[^"\']*)',body,re.I)
            watch = re.findall(r'https?://mc\.yandex\.ru/watch/\d+',body,re.I)
            browser_results.append({"url":url,"status":resp.status,"title":(re.search(r'<title[^>]*>(.*?)</title>',body,re.I|re.S).group(1).strip() if re.search(r'<title[^>]*>(.*?)</title>',body,re.I|re.S) else None),"yandex_script_src":src,"watch_images":watch,"counter_id_present":"114836291" in body})
    except Exception as exc:
        browser_results.append({"url":url,"error":type(exc).__name__+": "+str(exc)})
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
report={"selected_files":files,"matches":matches,"url_checks":browser_results}
(out/"preinstall_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
for path,text in files.items():
    print("\n===== "+path+" =====")
    print(text[:22000])
print("\n===== MATCHES =====\n"+json.dumps(matches,ensure_ascii=False,indent=2))
print("\n===== URL CHECKS =====\n"+json.dumps(browser_results,ensure_ascii=False,indent=2))
