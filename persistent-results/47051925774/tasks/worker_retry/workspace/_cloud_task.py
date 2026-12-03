from pathlib import Path
import os, json
attempt = int(os.environ["CLOUD_TASK_ATTEMPT"])
out = Path(os.environ["CLOUD_TASK_ARTIFACTS"])
out.mkdir(parents=True, exist_ok=True)
if attempt == 1:
    print("EXPECTED_TRANSIENT_FAILURE_ON_ATTEMPT_1")
    raise SystemExit(37)
if attempt != 2:
    raise SystemExit("Unexpected retry attempt: " + str(attempt))
(out / "retry-proof.json").write_text(json.dumps({"attempt":attempt,"status":"success"}), encoding="utf-8")
print("RETRY_PROBE_SUCCESS_ON_ATTEMPT_2")