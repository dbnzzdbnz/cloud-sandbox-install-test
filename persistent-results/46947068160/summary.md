# Cloud Sandbox Functional Worker

- Started: 2026-12-02T19:05:17.494281+00:00
- Finished: 2026-12-02T19:05:43.331667+00:00
- Total duration: 25.837 seconds
- Tasks: 2
- Parallel workers requested: 1
- Maximum simultaneous task processes: 1
- Successful: 0
- Failed: 2
- Timed out: 0

| Task | Status | Attempts | Duration | Exit | Artifacts |
|---|---:|---:|---:|---:|---:|
| repair_mail_sender | failed | 1 | 1.193 s | 1 | 0 |
| test_all_forms | failed | 1 | 24.632 s | 1 | 1 |

## Details

### Set From and envelope sender to admin@servis-remstroi.ru and send to both mailboxes (repair_mail_sender)
- Error: Task process exited with code 1.
- Attempts used: 1
- Logs: tasks/repair_mail_sender/stdout.log and tasks/repair_mail_sender/stderr.log

### Validate every sitemap form and send marked tests for each handler variant (test_all_forms)
- Error: Task process exited with code 1.
- Attempts used: 1
- Logs: tasks/test_all_forms/stdout.log and tasks/test_all_forms/stderr.log
- Artifacts: tasks/test_all_forms/artifacts/all_forms_email_test_report.json
