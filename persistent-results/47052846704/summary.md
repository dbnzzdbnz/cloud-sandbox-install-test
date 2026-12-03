# Cloud Sandbox Functional Worker

- Started: 2026-12-03T06:48:46.501074+00:00
- Finished: 2026-12-03T06:48:47.767116+00:00
- Total duration: 1.266 seconds
- Tasks: 4
- Parallel workers requested: 1
- Maximum simultaneous task processes: 1
- Successful: 3
- Failed: 1
- Timed out: 0

| Task | Status | Attempts | Duration | Exit | Artifacts |
|---|---:|---:|---:|---:|---:|
| appcontainer_fs_protected | failed | 1 | 0.215 s | 1 | 0 |
| appcontainer_acl_inherited | success | 1 | 0.346 s | 0 | 0 |
| appcontainer_acl_directory | success | 1 | 0.335 s | 0 | 0 |
| appcontainer_acl_file | success | 1 | 0.35 s | 0 | 0 |

## Details

### AppContainer denied host-only file and directory traversal regression (appcontainer_fs_protected)
- Error: Task process exited with code 1.
- Attempts used: 1
- Logs: tasks/appcontainer_fs_protected/stdout.log and tasks/appcontainer_fs_protected/stderr.log

### AppContainer filesystem inherited profile ACL variant (appcontainer_acl_inherited)
- Attempts used: 1
- Logs: tasks/appcontainer_acl_inherited/stdout.log and tasks/appcontainer_acl_inherited/stderr.log

### AppContainer filesystem explicit directory ACL variant (appcontainer_acl_directory)
- Attempts used: 1
- Logs: tasks/appcontainer_acl_directory/stdout.log and tasks/appcontainer_acl_directory/stderr.log

### AppContainer filesystem explicit per-file ACL variant (appcontainer_acl_file)
- Attempts used: 1
- Logs: tasks/appcontainer_acl_file/stdout.log and tasks/appcontainer_acl_file/stderr.log
