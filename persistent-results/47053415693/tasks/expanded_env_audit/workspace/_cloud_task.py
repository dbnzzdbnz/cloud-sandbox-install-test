import json, os, re
from pathlib import Path
patterns=re.compile(r"(TOKEN|SECRET|PASSWORD|PASSWD|PASS|CREDENTIAL|API.?KEY|ACCESS.?KEY|PRIVATE.?KEY|AUTH|ID.?TOKEN)",re.I)
intentionally_available={"SITE_HANDLER_API_KEY"}
names=sorted(name for name,value in os.environ.items()
             if value and patterns.search(name) and name not in intentionally_available)
report={"nonempty_sensitive_variable_names_excluding_intentional_site_key":names,
        "site_handler_key_value_inspected":False,
        "all_values_redacted":True,
        "count":len(names)}
Path(os.environ["CLOUD_TASK_ARTIFACTS"],"expanded-environment-name-audit.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print("EXPANDED_ENVIRONMENT_NAME_AUDIT="+json.dumps(report,ensure_ascii=False))
