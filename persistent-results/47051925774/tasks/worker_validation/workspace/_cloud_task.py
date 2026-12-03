import json, os, sys, tempfile, shutil, subprocess
from pathlib import Path
helpers = Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve()
sys.path.insert(0, str(helpers))
import worker
valid = {"tasks":[{"id":"valid-01","code":"print('ok')"}]}
assert len(worker.validate_manifest(valid)) == 1
invalid = [
    {"tasks":[{"id":"../bad","code":"pass"}]},
    {"tasks":[{"id":"dup","code":"pass"},{"id":"dup","code":"pass"}]},
    {"tasks":[{"id":"bad-retry","code":"pass","max_retries":4}]},
    {"tasks":[{"id":"missing-retry-policy","code":"pass","max_retries":1}]},
    {"tasks":[{"id":"bad-status","code":"pass","retry_on_status":["cancelled"]}]},
    {"tasks":[{"id":"bad-code","code":"if :"}]},
]
for item in invalid:
    try:
        worker.validate_manifest(item)
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid manifest was accepted: " + repr(item))
with tempfile.TemporaryDirectory(prefix="cloud-sandbox-path-check-") as temp:
    root = Path(temp)
    for path in ("../escape.txt", "../../outside", str(root / "absolute.txt")):
        try:
            worker.safe_workspace_path(root, path)
        except ValueError:
            pass
        else:
            raise AssertionError("Unsafe workspace path accepted: " + path)
# Verify a task cannot override host-provided Site Handler credentials.
with tempfile.TemporaryDirectory(prefix="cloud-sandbox-env-guard-") as temp:
    project = Path(temp)
    (project / "sandbox").mkdir()
    shutil.copy2(helpers / "worker.py", project / "sandbox" / "worker.py")
    manifest = {"tasks":[{"id":"blocked-env","code":"raise SystemExit('MUST_NOT_RUN')",
                          "env":{"SITE_HANDLER_API_KEY":"fake-value"}}]}
    (project / "sandbox" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    p = subprocess.run([sys.executable, str(project / "sandbox" / "worker.py"),
                        "--manifest","sandbox/manifest.json","--workers","1","--timeout-seconds","30"],
                       cwd=project, text=True, capture_output=True, timeout=40)
    summary = json.loads((project / "cloud-sandbox-output" / "summary.json").read_text(encoding="utf-8"))
    item = summary["tasks"][0]
    assert p.returncode == 1 and item["status"] == "failed"
    assert "cannot override reserved" in item["error"]
print("MANIFEST_VALIDATION_NEGATIVES=6")
print("PATH_TRAVERSAL_REJECTIONS=3")
print("RESERVED_SECRET_OVERRIDE=BLOCKED")
print("WORKER_VALIDATION_SECURITY=SUCCESS")