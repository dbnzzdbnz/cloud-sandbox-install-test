# Cloud Sandbox Functional Worker

- Started: 2026-12-03T06:46:11.591230+00:00
- Finished: 2026-12-03T06:46:38.734532+00:00
- Total duration: 27.143 seconds
- Tasks: 2
- Parallel workers requested: 1
- Maximum simultaneous task processes: 1
- Successful: 1
- Failed: 1
- Timed out: 0

| Task | Status | Attempts | Duration | Exit | Artifacts |
|---|---:|---:|---:|---:|---:|
| dynamic_32_suite | success | 1 | 27.005 s | 0 | 1 |
| control_worker_unit | failed | 1 | 0.126 s | 1 | 0 |

## Details

### Execute complete 32-task dynamic manifest in isolated project with 8 workers (dynamic_32_suite)
- Attempts used: 1
- Logs: tasks/dynamic_32_suite/stdout.log and tasks/dynamic_32_suite/stderr.log
- Artifacts: tasks/dynamic_32_suite/artifacts/dynamic-32-task-suite.json

### Control worker allowlist, path safety and cancellation protocol mock tests (control_worker_unit)
- Error: Task process exited with code 1.
- Attempts used: 1
- Logs: tasks/control_worker_unit/stdout.log and tasks/control_worker_unit/stderr.log
