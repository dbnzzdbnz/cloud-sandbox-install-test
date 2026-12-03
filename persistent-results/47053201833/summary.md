# Cloud Sandbox Functional Worker

- Started: 2026-12-03T06:51:29.138433+00:00
- Finished: 2026-12-03T06:51:29.234878+00:00
- Total duration: 0.096 seconds
- Tasks: 2
- Parallel workers requested: 1
- Maximum simultaneous task processes: 1
- Successful: 2
- Failed: 0
- Timed out: 0

| Task | Status | Attempts | Duration | Exit | Artifacts |
|---|---:|---:|---:|---:|---:|
| probe_a | success | 1 | 0.042 s | 0 | 1 |
| probe_b | success | 1 | 0.04 s | 0 | 1 |

## Details

### Create a synthetic sibling artifact marker (probe_a)
- Attempts used: 1
- Logs: tasks/probe_a/stdout.log and tasks/probe_a/stderr.log
- Artifacts: tasks/probe_a/artifacts/sibling-marker.txt

### Check sibling artifact visibility and sensitive environment names (probe_b)
- Attempts used: 1
- Logs: tasks/probe_b/stdout.log and tasks/probe_b/stderr.log
- Artifacts: tasks/probe_b/artifacts/cross-task-visibility-audit.json
