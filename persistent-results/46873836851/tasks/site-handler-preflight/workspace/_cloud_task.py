from __future__ import annotations

import json
import os
import runpy
import sys
from pathlib import Path

sys.path.insert(0, os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import domain_from_api_key

expected_domain = 'servis-remstroi.ru'
api_key = os.environ.get('SITE_HANDLER_API_KEY', '')
if not api_key.strip():
    raise RuntimeError('SITE_HANDLER_API_KEY is not configured.')

# Validate the key hostname before making any request with that credential.
if domain_from_api_key(api_key) != expected_domain:
    raise RuntimeError('SITE_HANDLER_API_KEY is not assigned to the requested domain.')

# Run the repository's standard read-only preflight (no writes, DDL or DML).
runpy.run_path('sandbox/tasks/site_handler_preflight.py', run_name='__main__')

report_path = Path(os.environ['CLOUD_TASK_ARTIFACTS']) / 'site-handler-preflight.json'
report = json.loads(report_path.read_text(encoding='utf-8'))
report['expected_domain'] = expected_domain
report['key_domain_matches_expected'] = True
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('SITE_HANDLER_PREFLIGHT_DOMAIN_CHECK=SUCCESS')