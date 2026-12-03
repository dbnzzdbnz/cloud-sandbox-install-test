from pathlib import Path
import json, os, shutil, subprocess, sys, tempfile
helpers=Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve()
sys.path.insert(0,str(helpers))
import worker
bad_values=[0,-1,4,1801,999999,True,1.5,None]
accepted=[]
for index,value in enumerate(bad_values):
    manifest={"tasks":[{"id":"bad-timeout-"+str(index),"code":"pass","timeout_seconds":value}]}
    try:
        worker.validate_manifest(manifest)
    except (ValueError,TypeError):
        continue
    accepted.append({"value":repr(value),"type":type(value).__name__})
# Demonstrate real behavior: a zero-second task override is accepted and immediately times out.
with tempfile.TemporaryDirectory(prefix="cloud-sandbox-task-timeout-") as temp:
    root=Path(temp)
    (root/"sandbox").mkdir()
    shutil.copy2(helpers/"worker.py",root/"sandbox"/"worker.py")
    m={"tasks":[{"id":"zero-timeout","name":"zero override probe",
                 "code":"import time; print('CHILD_STARTED',flush=True); time.sleep(2)",
                 "timeout_seconds":0}]}
    (root/"sandbox"/"manifest.json").write_text(json.dumps(m),encoding="utf-8")
    p=subprocess.run([sys.executable,str(root/"sandbox"/"worker.py"),
                      "--manifest","sandbox/manifest.json","--workers","1","--timeout-seconds","30"],
                     cwd=root,text=True,capture_output=True,timeout=45)
    summary=json.loads((root/"cloud-sandbox-output"/"summary.json").read_text(encoding="utf-8"))
    task=summary["tasks"][0]
    zero_behavior={"worker_return_code":p.returncode,"task_status":task["status"],
                   "timed_out":task["timed_out"],"effective_timeout_seconds":task["timeout_seconds"]}
report={"invalid_task_timeout_values_accepted":accepted,
        "accepted_count":len(accepted),"zero_timeout_behavior":zero_behavior,
        "finding":"Per-task timeout_seconds is not range/type-validated by validate_manifest; a zero value is accepted and immediately times out." if accepted else None}
Path(os.environ["CLOUD_TASK_ARTIFACTS"],"task-timeout-validation-audit.json").write_text(
    json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print("TASK_TIMEOUT_VALIDATION_REPORT="+json.dumps(report,ensure_ascii=False))
if accepted and not (zero_behavior["task_status"]=="timeout" and zero_behavior["effective_timeout_seconds"]==0):
    raise AssertionError("The invalid timeout did not produce the predicted behavior.")
