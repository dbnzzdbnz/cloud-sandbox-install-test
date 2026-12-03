# Cloud Sandbox Functional Worker

- Started: 2026-12-03T06:41:32.523402+00:00
- Finished: 2026-12-03T06:41:48.626886+00:00
- Total duration: 16.104 seconds
- Tasks: 20
- Parallel workers requested: 4
- Maximum simultaneous task processes: 4
- Successful: 17
- Failed: 3
- Timed out: 0

| Task | Status | Attempts | Duration | Exit | Artifacts |
|---|---:|---:|---:|---:|---:|
| sandbox_preflight | success | 1 | 0.142 s | 0 | 1 |
| profile_store | success | 1 | 0.18 s | 0 | 1 |
| profile_repository | success | 1 | 1.298 s | 0 | 1 |
| profile_dispatch | success | 1 | 1.275 s | 0 | 1 |
| browser_sessions | failed | 1 | 13.194 s | 1 | 0 |
| site_handler_mock | success | 1 | 1.202 s | 0 | 2 |
| database_mock | success | 1 | 0.907 s | 0 | 1 |
| package_mock | success | 1 | 0.877 s | 0 | 1 |
| large_input | success | 1 | 1.787 s | 0 | 2 |
| queue_persistence | success | 1 | 5.381 s | 0 | 0 |
| queue_16workers | failed | 1 | 0.556 s | 1 | 0 |
| chrome_smoke | failed | 1 | 8.476 s | 1 | 0 |
| worker_validation | success | 1 | 0.336 s | 0 | 0 |
| worker_retry | success | 2 | 0.027 s | 0 | 1 |
| parallel_a | success | 1 | 3.03 s | 0 | 1 |
| parallel_b | success | 1 | 3.033 s | 0 | 1 |
| parallel_c | success | 1 | 3.061 s | 0 | 1 |
| worker_timeout | success | 1 | 5.498 s | 0 | 0 |
| credential_boundary | success | 1 | 0.047 s | 0 | 1 |
| runner_smoke | success | 1 | 0.397 s | 0 | 1 |

## Details

### Repository and PHP package integrity preflight (sandbox_preflight)
- Attempts used: 1
- Logs: tasks/sandbox_preflight/stdout.log and tasks/sandbox_preflight/stderr.log
- Artifacts: tasks/sandbox_preflight/artifacts/setup-preflight.json

### Browser profile store regression (profile_store)
- Attempts used: 1
- Logs: tasks/profile_store/stdout.log and tasks/profile_store/stderr.log
- Artifacts: tasks/profile_store/artifacts/browser-profile-encryption-test.json

### Browser profile repository regression (profile_repository)
- Attempts used: 1
- Logs: tasks/profile_repository/stdout.log and tasks/profile_repository/stderr.log
- Artifacts: tasks/profile_repository/artifacts/browser-profile-repository-test.json

### Browser profile dispatcher regression (profile_dispatch)
- Attempts used: 1
- Logs: tasks/profile_dispatch/stdout.log and tasks/profile_dispatch/stderr.log
- Artifacts: tasks/profile_dispatch/artifacts/browser-profile-dispatch-test.json

### Browser session and cookie isolation regression (browser_sessions)
- Error: Task process exited with code 1.
- Attempts used: 1
- Logs: tasks/browser_sessions/stdout.log and tasks/browser_sessions/stderr.log

### Site Handler API and file operations local mock regression (site_handler_mock)
- Attempts used: 1
- Logs: tasks/site_handler_mock/stdout.log and tasks/site_handler_mock/stderr.log
- Artifacts: tasks/site_handler_mock/artifacts/site-files-api-v2-test.json, tasks/site_handler_mock/artifacts/site-files-upload-source.bin

### MySQL capability, transaction and idempotency local mock regression (database_mock)
- Attempts used: 1
- Logs: tasks/database_mock/stdout.log and tasks/database_mock/stderr.log
- Artifacts: tasks/database_mock/artifacts/site-files-db-api-test.json

### PHP updater package and rollback local mock regression (package_mock)
- Attempts used: 1
- Logs: tasks/package_mock/stdout.log and tasks/package_mock/stderr.log
- Artifacts: tasks/package_mock/artifacts/site-handler-package-test.json

### Large input streaming and size-limit regression (large_input)
- Attempts used: 1
- Logs: tasks/large_input/stdout.log and tasks/large_input/stderr.log
- Artifacts: tasks/large_input/artifacts/large-input-transfer-test.json, tasks/large_input/artifacts/workspace-check/input/large.bin

### Queue persistence and restart regression (queue_persistence)
- Attempts used: 1
- Logs: tasks/queue_persistence/stdout.log and tasks/queue_persistence/stderr.log

### Local HTTP queue with 16 workers (queue_16workers)
- Error: Task process exited with code 1.
- Attempts used: 1
- Logs: tasks/queue_16workers/stdout.log and tasks/queue_16workers/stderr.log

### Chrome and Playwright DOM and screenshot test (chrome_smoke)
- Error: Task process exited with code 1.
- Attempts used: 1
- Logs: tasks/chrome_smoke/stdout.log and tasks/chrome_smoke/stderr.log

### Manifest, path traversal and reserved-secret validation (worker_validation)
- Attempts used: 1
- Logs: tasks/worker_validation/stdout.log and tasks/worker_validation/stderr.log

### Worker automatic retry semantics (worker_retry)
- Attempts used: 2
- Attempt 1: failed (exit 37, 0.028 s)
- Attempt 2: success (exit 0, 0.027 s)
- Logs: tasks/worker_retry/attempts/2/stdout.log and tasks/worker_retry/attempts/2/stderr.log
- Artifacts: tasks/worker_retry/attempts/2/artifacts/retry-proof.json

### Parallel worker timing probe A (parallel_a)
- Attempts used: 1
- Logs: tasks/parallel_a/stdout.log and tasks/parallel_a/stderr.log
- Artifacts: tasks/parallel_a/artifacts/parallel-proof.json

### Parallel worker timing probe B (parallel_b)
- Attempts used: 1
- Logs: tasks/parallel_b/stdout.log and tasks/parallel_b/stderr.log
- Artifacts: tasks/parallel_b/artifacts/parallel-proof.json

### Parallel worker timing probe C (parallel_c)
- Attempts used: 1
- Logs: tasks/parallel_c/stdout.log and tasks/parallel_c/stderr.log
- Artifacts: tasks/parallel_c/artifacts/parallel-proof.json

### Nested worker timeout and child termination probe (worker_timeout)
- Attempts used: 1
- Logs: tasks/worker_timeout/stdout.log and tasks/worker_timeout/stderr.log

### Host-only credential boundary regression (credential_boundary)
- Attempts used: 1
- Logs: tasks/credential_boundary/stdout.log and tasks/credential_boundary/stderr.log
- Artifacts: tasks/credential_boundary/artifacts/credential-boundary.json

### Windows runner, PowerShell, Chrome and Python runtime smoke test (runner_smoke)
- Attempts used: 1
- Logs: tasks/runner_smoke/stdout.log and tasks/runner_smoke/stderr.log
- Artifacts: tasks/runner_smoke/artifacts/runner-smoke.json
