# Cloud Sandbox Functional Worker

- Started: 2026-12-02T19:03:50.341330+00:00
- Finished: 2026-12-02T19:04:35.904255+00:00
- Total duration: 45.564 seconds
- Tasks: 2
- Parallel workers requested: 1
- Maximum simultaneous task processes: 1
- Successful: 1
- Failed: 1
- Timed out: 0

| Task | Status | Attempts | Duration | Exit | Artifacts |
|---|---:|---:|---:|---:|---:|
| repair_mail_sender | success | 1 | 3.285 s | 0 | 1 |
| test_all_forms | failed | 1 | 42.268 s | 1 | 1 |

## Details

### Set From and envelope sender to admin@servis-remstroi.ru and send to both mailboxes (repair_mail_sender)
- Attempts used: 1
- Logs: tasks/repair_mail_sender/stdout.log and tasks/repair_mail_sender/stderr.log
- Artifacts: tasks/repair_mail_sender/artifacts/mail_handler_fix_report.json

### Validate every sitemap form and send marked tests for each handler variant (test_all_forms)
- Error: Task process exited with code 1.
- Attempts used: 1
- Logs: tasks/test_all_forms/stdout.log and tasks/test_all_forms/stderr.log
- Artifacts: tasks/test_all_forms/artifacts/all_forms_email_test_report.json
