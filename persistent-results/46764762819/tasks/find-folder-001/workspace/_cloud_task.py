from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient

api = SiteFilesApiClient.from_environment()
result = {
    "status": "failed",
    "requested_path": "/001",
    "root_path": "",
    "root_match": None,
    "other_matches": [],
    "search_scope": "root and recursive visible directory entries",
    "credentials_emitted": False,
    "site_files_modified": False,
    "database_modified": False,
}

try:
    # First check the exact requested path relative to the configured site root.
    if api.exists("001"):
        info = api.stat("001")
        result["root_match"] = {
            "path": "/001",
            "type": info.get("type"),
            "size_bytes": info.get("size"),
        }
        result["status"] = "found_at_root"
    else:
        # If not at the root, locate a directory named exactly "001" anywhere
        # under the configured document root. The handler exposes only visible
        # ordinary files/directories; this remains a read-only inventory.
        items = api.walk_all(
            "",
            limit=500,
            max_depth=64,
            max_entries=100000,
            include_hidden=True,
        )
        matches = []
        for item in items:
            if item.get("type") == "directory" and item.get("name") == "001":
                path = item.get("path")
                if isinstance(path, str):
                    matches.append({"path": "/" + path.lstrip("/"), "type": "directory"})
        matches.sort(key=lambda x: x["path"])
        result["other_matches"] = matches
        if matches:
            result["status"] = "found_in_subdirectory"
        else:
            result["status"] = "not_found"

    out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
    out.mkdir(parents=True, exist_ok=True)
    (out / "folder-001-search.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("SITE_FOLDER_001_SEARCH=" + result["status"].upper())
    print(json.dumps(result, ensure_ascii=False, indent=2))
except Exception:
    result["status"] = "search_failed"
    result["error"] = "Read-only folder lookup failed; raw exception details suppressed."
    out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
    out.mkdir(parents=True, exist_ok=True)
    (out / "folder-001-search.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("SITE_FOLDER_001_SEARCH=FAILED")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(1)
