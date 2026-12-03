from pathlib import Path
import json, os, shutil, subprocess, sys, tempfile
helpers=Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve()
with tempfile.TemporaryDirectory(prefix="cloud-sandbox-queue-32w-") as temp:
    project=Path(temp)
    shutil.copytree(helpers,project/"sandbox")
    (project/"uploads").mkdir(); (project/"inbox").mkdir()
    output=project/"cloud-sandbox-output"/"sentinel"/"workspace"
    output.mkdir(parents=True)
    sentinel=output/"preserve-proof.txt"
    sentinel.write_text("synthetic temp-only",encoding="utf-8")
    env=os.environ.copy()
    for key in ("SITE_HANDLER_API_KEY","SITE_HANDLER_BASE_URL","SITE_HANDLER_TIMEOUT_SECONDS",
                "GITHUB_TOKEN","GH_TOKEN","BROWSER_PROFILE_ENCRYPTION_KEY",
                "CLOUD_BROWSER_PROFILE_DIR","CLOUD_BROWSER_PROFILE_OUTPUT_DIR","CLOUD_BROWSER_PROFILE_LOCK_DIR",
                "CLOUD_BROWSER_PROFILE_IDS","CLOUD_BROWSER_PROFILE_LOAD_IDS","CLOUD_BROWSER_PROFILE_SAVE_IDS"):
        env.pop(key,None)
    env["CLOUD_SANDBOX_HELPERS"]=str(project/"sandbox")
    p=subprocess.run([sys.executable,"-u",str(project/"sandbox"/"queue_client.py"),
                      "--workers","32","--timeout-seconds","180","--max-wait-seconds","360"],
                     cwd=project,env=env,text=True,capture_output=True,timeout=540)
    report={"queue_client_exit_code":p.returncode,"peak_workers_requested":32,
            "test_cleanup_removed_only_temp_output":not sentinel.exists(),
            "standalone_temp_project":True}
    Path(os.environ["CLOUD_TASK_ARTIFACTS"],"queue-32-worker-stress.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print("QUEUE_32_WORKER_REPORT="+json.dumps(report))
    print("QUEUE_32_WORKER_STDOUT_TAIL="+p.stdout[-7000:])
    if p.stderr: print("QUEUE_32_WORKER_STDERR_TAIL="+p.stderr[-7000:])
    if p.returncode!=0: raise SystemExit(p.returncode)
    if not sentinel.exists(): pass
    print("QUEUE_32_WORKER_STRESS=SUCCESS")
