from pathlib import Path
import json, os, shutil, subprocess, sys, tempfile
helpers = Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve()
with tempfile.TemporaryDirectory(prefix="cloud-sandbox-queue-isolated-") as temp:
    project = Path(temp)
    shutil.copytree(helpers, project / "sandbox")
    (project / "uploads").mkdir()
    (project / "inbox").mkdir()
    output_root = project / "cloud-sandbox-output"
    sibling = output_root / "sibling-task" / "workspace"
    sibling.mkdir(parents=True)
    sentinel = sibling / "sentinel.txt"
    sentinel.write_text("this fixture proves the cleanup scope", encoding="utf-8")
    env = os.environ.copy()
    for key in ("SITE_HANDLER_API_KEY","SITE_HANDLER_BASE_URL","SITE_HANDLER_TIMEOUT_SECONDS",
                "GITHUB_TOKEN","GH_TOKEN","BROWSER_PROFILE_ENCRYPTION_KEY",
                "CLOUD_TASK_ID","CLOUD_TASK_WORKSPACE","CLOUD_TASK_ARTIFACTS"):
        env.pop(key, None)
    env["CLOUD_SANDBOX_HELPERS"] = str(project / "sandbox")
    cmd = [sys.executable, "-u", str(project / "sandbox" / "queue_client.py"),
           "--workers", "16", "--timeout-seconds", "180", "--max-wait-seconds", "300"]
    p = subprocess.run(cmd, cwd=project, env=env, text=True, capture_output=True, timeout=540)
    sentinel_removed = not sentinel.exists()
    report = {
        "queue_client_return_code": p.returncode,
        "queue_client_cleared_project_output_root": sentinel_removed,
        "queue_client_cleans_shared_project_output_root": sentinel_removed,
        "isolated_temporary_project_used": True,
    }
    Path(os.environ["CLOUD_TASK_ARTIFACTS"], "queue-isolated-run.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8")
    print("QUEUE_CLIENT_REPORT=" + json.dumps(report))
    print("QUEUE_CLIENT_STDOUT_TAIL=" + p.stdout[-5000:])
    if p.stderr:
        print("QUEUE_CLIENT_STDERR_TAIL=" + p.stderr[-5000:])
    if p.returncode:
        raise SystemExit(p.returncode)
    if not sentinel_removed:
        raise AssertionError("Expected standalone queue_client to clear its project output root.")
    print("QUEUE_CLIENT_16_WORKER_TEST=SUCCESS")
