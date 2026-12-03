from pathlib import Path
import json, os, shutil, subprocess, sys, tempfile
helpers = Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve()
with tempfile.TemporaryDirectory(prefix="cloud-sandbox-timeout-") as temp:
    project = Path(temp)
    (project / "sandbox").mkdir()
    shutil.copy2(helpers / "worker.py", project / "sandbox" / "worker.py")
    child_code = "import time; print('TIMEOUT_CHILD_STARTED', flush=True); time.sleep(30)"
    manifest = {"tasks":[{"id":"timeout-child","code":child_code,"timeout_seconds":5}]}
    (project / "sandbox" / "timeout-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    p = subprocess.run([sys.executable, str(project / "sandbox" / "worker.py"),
                        "--manifest","sandbox/timeout-manifest.json","--workers","1","--timeout-seconds","5"],
                       cwd=project, text=True, capture_output=True, timeout=45)
    summary_path = project / "cloud-sandbox-output" / "summary.json"
    assert summary_path.is_file(), "Nested worker did not publish summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    item = summary["tasks"][0]
    assert p.returncode == 1, "Nested timeout worker unexpectedly returned success"
    assert summary["counts"]["timeout"] == 1
    assert item["status"] == "timeout" and item["timed_out"] is True
    assert item["timeout_seconds"] == 5
    print("NESTED_WORKER_RETURN_CODE=%d" % p.returncode)
    print("TASK_TIMEOUT_STATUS=%s" % item["status"])
    print("TIMEOUT_KILL_TEST=SUCCESS")
