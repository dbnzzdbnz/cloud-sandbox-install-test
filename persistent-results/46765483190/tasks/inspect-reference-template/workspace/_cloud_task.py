from __future__ import annotations

import json, os, sys
from pathlib import Path
from typing import Any

sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

api = SiteFilesApiClient.from_environment()
result: dict[str, Any] = {
    "status": "failed",
    "files": {},
    "directories": {},
    "credentials_emitted": False,
    "site_files_modified": False,
    "database_modified": False,
}

def list_dir(path: str) -> list[dict[str, Any]]:
    page = api.list_dir(path, limit=500, cursor=0)
    return [{
        "name": item.get("name"),
        "path": item.get("path"),
        "type": item.get("type"),
        "size_bytes": item.get("size") if item.get("type") == "file" else None,
    } for item in page.get("items", []) if isinstance(item, dict)]

def read_text(path: str, cap: int = 45000) -> dict[str, Any]:
    raw = api.read_bytes(path)
    text = raw.decode("utf-8", errors="replace")
    return {
        "size_bytes": len(raw),
        "content_excerpt": text[:cap],
        "truncated": len(text) > cap,
    }

try:
    dirs = ["pages", "includes", "assets", "assets/css", "assets/js", "uslugi"]
    for path in dirs:
        try:
            result["directories"][path] = list_dir(path)
        except Exception:
            result["directories"][path] = []

    for path in [
        "pages/service-zalivka-fundamentov.php",
        "includes/bootstrap.php",
        "pages/header.php",
        "pages/footer.php",
        "includes/header.php",
        "includes/footer.php",
    ]:
        try:
            result["files"][path] = read_text(path)
        except Exception:
            result["files"][path] = {"available": False}

    result["status"] = "success"
except Exception:
    result["error"] = "Could not read one or more page-template files; raw details suppressed."

out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)
(out / "reference-template-details.json").write_text(
    json.dumps(result, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print("REFERENCE_TEMPLATE_INSPECTION=" + result["status"].upper())
print(json.dumps({
    "status": result["status"],
    "directories": result.get("directories"),
    "files": {
        path: ({k:v for k,v in info.items() if k != "content_excerpt"} | {
            "content_excerpt": info.get("content_excerpt", "")[:4000]
        }) for path, info in result.get("files", {}).items()
    },
    "credentials_emitted": False,
    "site_files_modified": False,
    "database_modified": False,
}, ensure_ascii=False, indent=2))
if result["status"] != "success":
    raise SystemExit(1)
