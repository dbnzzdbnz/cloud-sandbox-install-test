# Cloud Sandbox Functional Worker

- Started: 2026-12-02T19:00:45.475240+00:00
- Finished: 2026-12-02T19:00:48.326007+00:00
- Total duration: 2.85 seconds
- Tasks: 2
- Parallel workers requested: 1
- Maximum simultaneous task processes: 1
- Successful: 0
- Failed: 2
- Timed out: 0

| Task | Status | Attempts | Duration | Exit | Artifacts |
|---|---:|---:|---:|---:|---:|
| fix_mail_sender_and_recipients | failed | 1 | 1.421 s | 1 | 0 |
| verify_all_forms_and_mail | failed | 1 | 1.417 s | 1 | 0 |

## Details

### Set visible and envelope From to admin@servis-remstroi.ru and deliver to both requested mailboxes — guarded existing patch (fix_mail_sender_and_recipients)
- Error: Task process exited with code 1.
- Attempts used: 1
- Logs: tasks/fix_mail_sender_and_recipients/stdout.log and tasks/fix_mail_sender_and_recipients/stderr.log

### Audit all sitemap forms and submit marked end-to-end tests for each handler variant (verify_all_forms_and_mail)
- Error: Task process exited with code 1.
- Attempts used: 1
- Logs: tasks/verify_all_forms_and_mail/stdout.log and tasks/verify_all_forms_and_mail/stderr.log
