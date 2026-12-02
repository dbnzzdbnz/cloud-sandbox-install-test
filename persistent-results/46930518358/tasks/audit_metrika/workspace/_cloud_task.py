import os, sys, json
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

api = SiteFilesApiClient.from_environment()
ping = api.ping()
items = api.walk_all("", limit=500, max_depth=12, max_entries=30000, include_hidden=False)
def getpath(item):
    for key in ("path", "relative_path", "name"):
        value = item.get(key) if isinstance(item, dict) else None
        if isinstance(value, str):
            return value
    return ""
paths = sorted({getpath(item) for item in items if getpath(item)})
interesting = [p for p in paths if any(token in p.lower() for token in ("head", "footer", "header", "template", "include", "metrika", "counter"))]
php_paths = [p for p in paths if p.lower().endswith((".php", ".phtml", ".inc"))]
report = {
    "ping": ping,
    "inventory_count": len(items),
    "interesting_paths": interesting[:500],
    "php_paths": php_paths[:1000],
    "all_paths": paths[:3000],
}
out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)
(out / "site_inventory.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"inventory_count": len(items), "interesting_paths": interesting[:200], "php_paths": php_paths[:200]}, ensure_ascii=False, indent=2))
