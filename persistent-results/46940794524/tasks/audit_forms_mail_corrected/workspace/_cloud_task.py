import os, sys, json, re, hashlib
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

api = SiteFilesApiClient.from_environment()
root = api.list_dir("", limit=500)
items = api.walk_all("", limit=500, max_depth=10, max_entries=30000, include_hidden=False)

def item_path(item):
    if not isinstance(item, dict):
        return ""
    for key in ("path", "relative_path", "name"):
        value = item.get(key)
        if isinstance(value, str):
            return value
    return ""

paths = sorted({item_path(item) for item in items if item_path(item)})
php_paths = [path for path in paths if path.lower().endswith((".php", ".phtml", ".inc"))]
asset_paths = [path for path in paths if path.lower().endswith((".js", ".html"))]

terms = re.compile(r"mail\s*\(|smtp|phpmailer|swiftmailer|sendmail|wp_mail|recipient|e-?mail|почт|отправ|feedback|callback|request|contact|form|ajax|fetch\s*\(", re.I)
sensitive = re.compile(r"password|passwd|secret|token|api[_-]?key|credential|private[_-]?key", re.I)
source_hits = {}
source_meta = {}
email_addresses = set()

for path in php_paths + asset_paths:
    basename = path.rsplit("/", 1)[-1].lower()
    likely = bool(re.search(r"(form|mail|send|callback|request|contact|feedback|order|lead|submit|handler|ajax)", basename))
    likely = likely or path in (
        "includes/after-footer.php", "includes/footer.php",
        "includes/header.php", "includes/head.php", "index.php"
    )
    if not likely:
        continue
    try:
        raw = api.read_bytes(path)
        if len(raw) > 1024 * 1024:
            source_meta[path] = {"bytes": len(raw), "skipped": "over 1 MiB"}
            continue
        text = raw.decode("utf-8-sig", "replace")
        matches = []
        for line_no, line in enumerate(text.splitlines(), 1):
            if terms.search(line):
                safe_line = line.strip()
                if sensitive.search(safe_line):
                    safe_line = "[REDACTED LINE CONTAINING A CREDENTIAL FIELD]"
                matches.append({"line": line_no, "text": safe_line[:500]})
            for email in re.findall(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", line, re.I):
                email_addresses.add(email.lower())
        if matches:
            source_hits[path] = matches[:300]
        source_meta[path] = {
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "mail_keyword_hits": len(matches)
        }
    except Exception as exc:
        source_meta[path] = {"read_error": type(exc).__name__ + ": " + str(exc)}

report = {
    "root_listing": root,
    "path_count": len(paths),
    "php_path_count": len(php_paths),
    "php_paths": php_paths,
    "candidate_assets": asset_paths,
    "source_meta": source_meta,
    "source_hits": source_hits,
    "email_addresses_found": sorted(email_addresses)
}
out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)
(out / "forms_mail_audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print("ROOT LISTING")
print(json.dumps(root, ensure_ascii=False, indent=2)[:12000])
print("PHP PATHS")
print("\n".join(php_paths))
print("SOURCE HITS")
print(json.dumps(source_hits, ensure_ascii=False, indent=2)[:50000])
print("EMAILS")
print("\n".join(sorted(email_addresses)))
