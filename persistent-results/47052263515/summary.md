# Cloud Sandbox Functional Worker

- Started: 2026-12-03T06:44:19.122360+00:00
- Finished: 2026-12-03T06:44:53.925789+00:00
- Total duration: 34.804 seconds
- Tasks: 6
- Parallel workers requested: 1
- Maximum simultaneous task processes: 1
- Successful: 6
- Failed: 0
- Timed out: 0

| Task | Status | Attempts | Duration | Exit | Artifacts |
|---|---:|---:|---:|---:|---:|
| browser_sessions_retest | success | 1 | 13.507 s | 0 | 1 |
| queue_client_isolated | success | 1 | 17.847 s | 0 | 1 |
| chrome_utf8_retest | success | 1 | 1.73 s | 0 | 1 |
| windows_appcontainer | success | 1 | 0.083 s | 0 | 0 |
| windows_job_object | success | 1 | 0.028 s | 0 | 0 |
| site_root_http_probe | success | 1 | 1.567 s | 0 | 1 |

## Details

### Browser profile and cookie session regression isolated (browser_sessions_retest)
- Attempts used: 1
- Logs: tasks/browser_sessions_retest/stdout.log and tasks/browser_sessions_retest/stderr.log
- Artifacts: tasks/browser_sessions_retest/artifacts/browser-session-manager-test.json

### HTTP queue 16-worker load test in temporary checkout (queue_client_isolated)
- Attempts used: 1
- Logs: tasks/queue_client_isolated/stdout.log and tasks/queue_client_isolated/stderr.log
- Artifacts: tasks/queue_client_isolated/artifacts/queue-isolated-run.json

### Chrome Playwright DOM and UTF-8 smoke test corrected (chrome_utf8_retest)
- Attempts used: 1
- Logs: tasks/chrome_utf8_retest/stdout.log and tasks/chrome_utf8_retest/stderr.log
- Artifacts: tasks/chrome_utf8_retest/artifacts/chrome-smoke-fixed.png

### Native Windows AppContainer process-token check (windows_appcontainer)
- Attempts used: 1
- Logs: tasks/windows_appcontainer/stdout.log and tasks/windows_appcontainer/stderr.log

### Windows Job Object kill-on-close process containment check (windows_job_object)
- Attempts used: 1
- Logs: tasks/windows_job_object/stdout.log and tasks/windows_job_object/stderr.log

### Passive HTTPS and DNS reachability check for requested site (site_root_http_probe)
- Attempts used: 1
- Logs: tasks/site_root_http_probe/stdout.log and tasks/site_root_http_probe/stderr.log
- Artifacts: tasks/site_root_http_probe/artifacts/site-root-http-probe.json
