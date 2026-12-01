from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient, SiteHandlerError

artifacts = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
artifacts.mkdir(parents=True, exist_ok=True)

report: dict[str, Any] = {
    "status": "failed",
    "operation": "read-only Site Handler preflight and document-root listing",
    "credentials_emitted": False,
    "site_files_modified": False,
    "database_modified": False,
}

def write_report() -> None:
    (artifacts / "site-root-inventory.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

try:
    api = SiteFilesApiClient.from_environment()

    # Match the repository's documented read-only Site Handler preflight.
    handler = api.handler_capabilities()
    site_ping = api.ping()
    capabilities = api.capabilities(refresh=True)
    features = capabilities.get("features", {})
    if not isinstance(features, dict):
        features = {}

    database: dict[str, Any] = {
        "configured": features.get("database") is True,
        "checked": False,
        "connected": None,
        "driver": None,
    }
    if database["configured"]:
        db_ping = api.db_ping()
        database.update({
            "checked": True,
            "connected": db_ping.get("connected") is True,
            "driver": db_ping.get("driver"),
        })

    nested = handler.get("capabilities", {}) if isinstance(handler, dict) else {}
    handler_meta = nested.get("handler", {}) if isinstance(nested, dict) else {}
    report["preflight"] = {
        "status": "success",
        "handler_version": handler_meta.get("version") if isinstance(handler_meta, dict) else None,
        "site_files_api_reachable": isinstance(site_ping, dict),
        "database": database,
        "available_features": sorted(
            name for name, enabled in features.items()
            if isinstance(name, str) and enabled is True
        ),
    }

    # Empty relative path means the document root configured by the PHP handler.
    # This operation reads only the immediate children of that directory.
    page_size = 1000
    cursor = 0
    expected_total: int | None = None
    all_items: list[dict[str, Any]] = []
    seen_paths: set[str] = set()
    pages = 0

    while True:
        page = api.list_dir("", limit=page_size, cursor=cursor)
        pages += 1

        page_path = page.get("path")
        page_cursor = page.get("cursor")
        total = page.get("total")
        items = page.get("items")
        count = page.get("count")
        has_more = page.get("has_more")
        next_cursor = page.get("next_cursor")

        if page_path != "":
            raise RuntimeError("The handler returned an unexpected listing path.")
        if page_cursor != cursor:
            raise RuntimeError("The handler returned an unexpected pagination cursor.")
        if isinstance(total, bool) or not isinstance(total, int) or total < 0:
            raise RuntimeError("The handler returned an invalid total count.")
        if not isinstance(items, list):
            raise RuntimeError("The handler returned an invalid items page.")
        if isinstance(count, bool) or count != len(items):
            raise RuntimeError("The handler page count does not match its item count.")
        if not isinstance(has_more, bool):
            raise RuntimeError("The handler returned an invalid has_more flag.")

        if expected_total is None:
            expected_total = total
        elif total != expected_total:
            raise RuntimeError("The root listing changed during pagination; completeness cannot be confirmed.")

        for item in items:
            if not isinstance(item, dict):
                raise RuntimeError("The handler returned a malformed directory entry.")
            name = item.get("name")
            path = item.get("path")
            kind = item.get("type")
            size = item.get("size")
            if not isinstance(name, str) or not isinstance(path, str):
                raise RuntimeError("The handler returned an entry without a valid name or path.")
            if kind not in {"file", "directory"}:
                raise RuntimeError("The handler returned an unsupported entry type.")
            if path in seen_paths:
                raise RuntimeError("The handler returned a duplicate path during pagination.")
            seen_paths.add(path)
            clean_item: dict[str, Any] = {
                "name": name,
                "path": path,
                "type": kind,
            }
            if kind == "file":
                if isinstance(size, bool) or not isinstance(size, int) or size < 0:
                    clean_item["size_bytes"] = None
                else:
                    clean_item["size_bytes"] = size
            else:
                clean_item["size_bytes"] = None
            all_items.append(clean_item)

        if has_more:
            if not items:
                raise RuntimeError("The handler indicated another page but returned no entries.")
            if isinstance(next_cursor, bool) or not isinstance(next_cursor, int):
                raise RuntimeError("The handler returned an invalid next_cursor.")
            if next_cursor <= cursor or next_cursor != cursor + len(items):
                raise RuntimeError("The handler pagination cursor did not advance as expected.")
            if pages > 10000:
                raise RuntimeError("The listing exceeded the safety limit of 10,000 pages.")
            cursor = next_cursor
            continue

        if next_cursor is not None:
            raise RuntimeError("The handler returned a next_cursor although has_more is false.")
        break

    if expected_total is None or len(all_items) != expected_total:
        raise RuntimeError("The collected entry count does not match the handler's total count.")

    all_items.sort(key=lambda item: item["path"])
    report["status"] = "success"
    report["document_root"] = {
        "relative_path": "",
        "description": "Site Handler configured site/document root (absolute server path is not exposed by this API)",
        "listing_scope": "immediate files and directories only; not recursive",
        "pagination": {
            "page_size": page_size,
            "pages_fetched": pages,
            "total_reported_by_handler": expected_total,
            "items_collected": len(all_items),
            "complete": True,
        },
        "api_visibility_note": (
            "The Site Handler list API omits protected paths, symbolic links, "
            "and filesystem objects that are neither ordinary files nor directories."
        ),
        "items": all_items,
    }
    report["credentials_emitted"] = False
    report["site_files_modified"] = False
    report["database_modified"] = False

    write_report()
    print("SITE_HANDLER_PREFLIGHT=SUCCESS")
    print("SITE_ROOT_LISTING=COMPLETE")
    print(json.dumps({
        "preflight": report["preflight"],
        "document_root_relative_path": "",
        "pages_fetched": pages,
        "items_collected": len(all_items),
        "listing_complete": True,
        "credentials_emitted": False,
        "site_files_modified": False,
        "database_modified": False,
        "result_file": "site-root-inventory.json",
    }, ensure_ascii=False, indent=2))

except Exception as exc:
    report["error"] = {
        "type": type(exc).__name__,
        "message": str(exc) if isinstance(exc, SiteHandlerError) else "Read-only Site Handler operation failed; raw exception details suppressed.",
        "http_status": exc.http_status if isinstance(exc, SiteHandlerError) else None,
        "error_code": exc.error_code if isinstance(exc, SiteHandlerError) else None,
    }
    write_report()
    print("SITE_HANDLER_READ_ONLY_TASK=FAILED")
    print(json.dumps(report["error"], ensure_ascii=False, indent=2))
    raise RuntimeError("Read-only Site Handler task failed; see sanitized task report.") from None
