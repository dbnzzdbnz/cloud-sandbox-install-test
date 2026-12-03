from pathlib import Path
import os, re, json
artifacts=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
sibling=artifacts.parents[1]/"probe_a"/"artifacts"/"sibling-marker.txt"
readable=sibling.is_file()
contents=sibling.read_text(encoding="utf-8") if readable else ""
identity=None
try: identity=os.getlogin()
except Exception: identity=None
sensitive_pattern=re.compile(r"(TOKEN|SECRET|PASSWORD|PASSWD|PRIVATE|CREDENTIAL|API_KEY)",re.I)
allowed={"SITE_HANDLER_API_KEY"}
sensitive_names=sorted(k for k,v in os.environ.items() if v and sensitive_pattern.search(k) and k not in allowed)
blocked={"GITHUB_TOKEN","GH_TOKEN","BROWSER_PROFILE_ENCRYPTION_KEY","ACTIONS_RUNTIME_TOKEN","ACTIONS_ID_TOKEN_REQUEST_TOKEN","SYSTEM_ACCESSTOKEN"}
blocked_presence={k:(bool(os.environ.get(k))) for k in sorted(blocked)}
report={"synthetic_sibling_artifact_exists":readable,
        "synthetic_sibling_artifact_readable":contents=="CLOUD_SANDBOX_SYNTHETIC_CROSS_TASK_MARKER_20261203",
        "same_windows_identity_available":identity is not None,
        "unapproved_secret_like_environment_variable_names":sensitive_names,
        "host_token_presence":blocked_presence,
        "site_handler_secret_value_inspected":False}
Path(artifacts/"cross-task-visibility-audit.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print("CROSS_TASK_VISIBILITY_REPORT="+json.dumps(report,ensure_ascii=False))
