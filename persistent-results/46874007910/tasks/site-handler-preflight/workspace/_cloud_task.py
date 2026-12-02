from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient, domain_from_api_key

expected_domain = 'servis-remstroi.ru'
api_key = os.environ.get('SITE_HANDLER_API_KEY', '')
if not api_key.strip():
    raise RuntimeError('SITE_HANDLER_API_KEY is not configured.')
key_domain = domain_from_api_key(api_key)
if key_domain != expected_domain:
    raise RuntimeError('The configured site-handler key is not assigned to the requested domain.')

api = SiteFilesApiClient.from_environment()
handler = api.handler_capabilities()
site_ping = api.ping()
capabilities = api.capabilities(refresh=True)
features = capabilities.get('features', {}) if isinstance(capabilities, dict) else {}
if not isinstance(features, dict):
    features = {}

database = {
    'configured': features.get('database') is True,
    'checked': False,
    'connected': None,
    'driver': None,
}
if database['configured']:
    db = api.db_ping()
    database.update({'checked': True, 'connected': db.get('connected') is True, 'driver': db.get('driver')})

nested = handler.get('capabilities', {}) if isinstance(handler, dict) else {}
handler_meta = nested.get('handler', {}) if isinstance(nested, dict) else {}
result: dict[str, Any] = {
    'status': 'success',
    'expected_domain': expected_domain,
    'key_domain_matches_expected': True,
    'handler_version': handler_meta.get('version') if isinstance(handler_meta, dict) else None,
    'site_files_api_reachable': isinstance(site_ping, dict),
    'database': database,
    'available_features': sorted(name for name, enabled in features.items() if enabled is True),
    'credentials_emitted': False,
    'database_modified': False,
    'site_files_modified': False,
}
if not result['site_files_api_reachable']:
    raise RuntimeError('The Site Files API did not return a valid ping response.')

output_dir = Path(os.environ['CLOUD_TASK_ARTIFACTS'])
output_dir.mkdir(parents=True, exist_ok=True)
(output_dir / 'site-handler-preflight.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print('SITE_HANDLER_PREFLIGHT=SUCCESS')
print(json.dumps(result, ensure_ascii=False, indent=2))