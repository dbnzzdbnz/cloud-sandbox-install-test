import os, json
from pathlib import Path
blocked = ["GITHUB_TOKEN","GH_TOKEN","BROWSER_PROFILE_ENCRYPTION_KEY"]
present = [name for name in blocked if os.environ.get(name)]
if present:
    raise SystemExit("Host-only credentials leaked into task environment: " + ", ".join(present))
report = {"github_token_absent":True,"gh_token_absent":True,"browser_profile_key_absent":True}
Path(os.environ["CLOUD_TASK_ARTIFACTS"], "credential-boundary.json").write_text(json.dumps(report), encoding="utf-8")
print("HOST_GITHUB_AND_PROFILE_SECRETS=NOT_EXPOSED")
print("CREDENTIAL_BOUNDARY_TEST=SUCCESS")