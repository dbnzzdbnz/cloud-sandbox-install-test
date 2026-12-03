from pathlib import Path
import json, os, shutil, subprocess, sys, tempfile
helpers = Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve()
with tempfile.TemporaryDirectory(prefix="cloud-sandbox-dynamic-suite-") as temp:
    project = Path(temp)
    shutil.copytree(helpers, project / "sandbox")
    (project / "uploads").mkdir()
    (project / "inbox").mkdir()
    child_env = os.environ.copy()
    for key in ("SITE_HANDLER_API_KEY","SITE_HANDLER_BASE_URL","SITE_HANDLER_TIMEOUT_SECONDS",
                "GITHUB_TOKEN","GH_TOKEN","BROWSER_PROFILE_ENCRYPTION_KEY",
                "CLOUD_BROWSER_PROFILE_DIR","CLOUD_BROWSER_PROFILE_OUTPUT_DIR",
                "CLOUD_BROWSER_PROFILE_LOCK_DIR","CLOUD_BROWSER_PROFILE_IDS",
                "CLOUD_BROWSER_PROFILE_LOAD_IDS","CLOUD_BROWSER_PROFILE_SAVE_IDS"):
        child_env.pop(key, None)
    child_env["CLOUD_SANDBOX_HELPERS"] = str(project / "sandbox")
    p = subprocess.run(
        [sys.executable, "-u", str(project / "sandbox" / "worker.py"),
         "--manifest","sandbox/dynamic-tasks.json","--workers","8","--timeout-seconds","240"],
        cwd=project, env=child_env, text=True, capture_output=True, timeout=600)
    summary_path = project / "cloud-sandbox-output" / "summary.json"
    if not summary_path.is_file():
        raise RuntimeError("Dynamic worker did not publish summary.json. STDOUT: " + p.stdout[-4000:] + " STDERR: " + p.stderr[-4000:])
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    counts = summary.get("counts", {})
    task_summaries = [{"id":x.get("id"),"status":x.get("status"),"duration_seconds":x.get("duration_seconds"),
                       "error":x.get("error")} for x in summary.get("tasks",[])]
    task_types = {}
    manifest = json.loads((project / "sandbox" / "dynamic-tasks.json").read_text(encoding="utf-8"))
    for t in manifest["tasks"]:
        k=t.get("env",{}).get("JOB_KIND","transform")
        task_types[k]=task_types.get(k,0)+1
    artifacts = sum(len(x.get("artifacts",[])) for x in summary.get("tasks",[]))
    report = {"worker_exit_code":p.returncode,"tasks_expected":32,"tasks_reported":summary.get("task_count"),
              "counts":counts,"max_simultaneous_tasks":summary.get("max_simultaneous_tasks"),
              "workers_requested":summary.get("workers_requested"),"task_types":task_types,
              "artifacts_reported":artifacts,"tasks":task_summaries}
    Path(os.environ["CLOUD_TASK_ARTIFACTS"],"dynamic-32-task-suite.json").write_text(
        json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("DYNAMIC_SUITE_REPORT=" + json.dumps({k:v for k,v in report.items() if k!="tasks"},ensure_ascii=False))
    print("DYNAMIC_SUITE_STDOUT_TAIL=" + p.stdout[-5000:])
    if p.stderr:
        print("DYNAMIC_SUITE_STDERR_TAIL=" + p.stderr[-5000:])
    if p.returncode != 0 or summary.get("task_count") != 32 or counts.get("success") != 32:
        raise SystemExit(1)
    print("DYNAMIC_32_TASK_SUITE=SUCCESS")
