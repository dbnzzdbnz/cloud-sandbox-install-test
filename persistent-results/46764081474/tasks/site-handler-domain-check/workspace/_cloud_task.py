from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient, domain_from_api_key

expected_domain = "servis-remstroi.ru"
api_key = os.environ.get("SITE_HANDLER_API_KEY", "")
result = {
    "status": "failed",
    "expected_domain": expected_domain,
    "site_handler_secret_configured": bool(api_key.strip()),
    "key_domain_matches_expected": False,
    "handler_version": None,
    "site_files_api_reachable": False,
    "database_feature_enabled": False,
    "credentials_emitted": False,
    "site_files_modified": False,
    "database_modified": False,
}

out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)

try:
    if not api_key.strip():
        result["status"] = "missing_secret"
        raise RuntimeError("The required repository secret is not configured.")

    # Decode only the hostname segment; never print or persist the API key.
    embedded_domain = domain_from_api_key(api_key)
    result["key_domain_matches_expected"] = embedded_domain == expected_domain
    if not result["key_domain_matches_expected"]:
        result["status"] = "domain_mismatch"
        raise RuntimeError("The configured site-handler key is not assigned to the requested domain.")

    api = SiteFilesApiClient.from_environment()
    handler = api.handler_capabilities()
    site_ping = api.ping()
    capabilities = api.capabilities(refresh=True)
    nested = handler.get("capabilities", {}) if isinstance(handler, dict) else {}
    meta = nested.get("handler", {}) if isinstance(nested, dict) else {}
    features = capabilities.get("features", {}) if isinstance(capabilities, dict) else {}
    if not isinstance(features, dict):
        features = {}

    result["handler_version"] = meta.get("version") if isinstance(meta, dict) else None
    result["site_files_api_reachable"] = isinstance(site_ping, dict)
    result["database_feature_enabled"] = features.get("database") is True
    result["available_features"] = sorted(
        name for name, enabled in features.items()
        if isinstance(name, str) and enabled is True
    )

    if not result["site_files_api_reachable"]:
        result["status"] = "api_unreachable"
        raise RuntimeError("The Site Files API did not return a valid ping response.")

    result["status"] = "success"
    print("SITE_HANDLER_DOMAIN_CHECK=SUCCESS")
except Exception as exc:
    # Deliberately suppress exception details to avoid accidental disclosure.
    print("SITE_HANDLER_DOMAIN_CHECK=FAILED")
finally:
    result["credentials_emitted"] = False
    result["site_files_modified"] = False
    result["database_modified"] = False
    (out / "site-handler-domain-check.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))

if result["status"] != "success":
    raise SystemExit(1)
