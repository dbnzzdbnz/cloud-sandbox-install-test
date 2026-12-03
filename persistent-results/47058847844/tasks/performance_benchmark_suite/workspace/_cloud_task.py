from __future__ import annotations
import hashlib, json, os, shutil, statistics, subprocess, sys, tempfile, time, zipfile
from pathlib import Path
from datetime import datetime, timezone

helpers = Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve()
outer_artifacts = Path(os.environ["CLOUD_TASK_ARTIFACTS"]).resolve()
outer_artifacts.mkdir(parents=True, exist_ok=True)

def pct(values, p):
    values = sorted(float(x) for x in values)
    if not values:
        return None
    if len(values) == 1:
        return round(values[0], 6)
    pos = (len(values) - 1) * p
    lo = int(pos)
    hi = min(lo + 1, len(values) - 1)
    frac = pos - lo
    return round(values[lo] * (1 - frac) + values[hi] * frac, 6)

CPU_CODE = r'''
import hashlib, json, os, time
from pathlib import Path
n = 140000
x = b"cloud-sandbox-cpu-v1"
t = time.perf_counter()
for i in range(n):
    x = hashlib.sha256(x + i.to_bytes(4, "little")).digest()
elapsed = time.perf_counter() - t
m = {"kind":"cpu","iterations":n,"cpu_seconds":elapsed,"task_seconds":elapsed,
     "iterations_per_second":n/elapsed if elapsed else None,"digest":x.hex()}
Path(os.environ["CLOUD_TASK_ARTIFACTS"],"metrics.json").write_text(json.dumps(m),encoding="utf-8")
'''

FILE_CODE = r'''
import hashlib, json, os, time
from pathlib import Path
root = Path(os.environ["CLOUD_TASK_WORKSPACE"]) / "file-bench"
root.mkdir(parents=True, exist_ok=True)
count = 50
payload = (b"cloud-sandbox-file-benchmark-" * 512)[:16384]
t0 = time.perf_counter()
for i in range(count):
    (root / f"f{i:04d}.bin").write_bytes(payload)
create_s = time.perf_counter() - t0
items = list(root.iterdir())
t0 = time.perf_counter()
sizes = [p.stat().st_size for p in items]
stat_s = time.perf_counter() - t0
t0 = time.perf_counter()
digests = [hashlib.sha256(p.read_bytes()).hexdigest() for p in items]
read_hash_s = time.perf_counter() - t0
t0 = time.perf_counter()
for p in items:
    p.unlink()
delete_s = time.perf_counter() - t0
m = {"kind":"files","files":count,"bytes":sum(sizes),
     "create_seconds":create_s,"stat_seconds":stat_s,
     "read_hash_seconds":read_hash_s,"delete_seconds":delete_s,
     "hashes_verified":len(digests)==count}
Path(os.environ["CLOUD_TASK_ARTIFACTS"],"metrics.json").write_text(json.dumps(m),encoding="utf-8")
'''

MIXED_CODE = r'''
import hashlib, json, os, time, zipfile
from pathlib import Path
root = Path(os.environ["CLOUD_TASK_WORKSPACE"]) / "mixed-bench"
src = root / "src"
archive = root / "payload.zip"
unpacked = root / "unpacked"
src.mkdir(parents=True, exist_ok=True)
unpacked.mkdir(parents=True, exist_ok=True)
t0 = time.perf_counter()
x = b"cloud-sandbox-mixed"
for i in range(50000):
    x = hashlib.sha256(x + i.to_bytes(4, "little")).digest()
cpu_s = time.perf_counter() - t0
payload = (b"mixed-site-workload-" * 512)[:8192]
t0 = time.perf_counter()
for i in range(24):
    (src / f"asset-{i:03d}.dat").write_bytes(payload)
file_write_s = time.perf_counter() - t0
t0 = time.perf_counter()
with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=3) as z:
    for p in src.iterdir():
        z.write(p, arcname=p.name)
zip_write_s = time.perf_counter() - t0
t0 = time.perf_counter()
with zipfile.ZipFile(archive, "r") as z:
    bad = z.testzip()
    z.extractall(unpacked)
    total_bytes = sum(len(z.read(n)) for n in z.namelist())
zip_read_s = time.perf_counter() - t0
digest = hashlib.sha256(b"".join(p.read_bytes() for p in sorted(unpacked.iterdir()))).hexdigest()
m = {"kind":"mixed","cpu_iterations":50000,"cpu_seconds":cpu_s,
     "files":24,"file_bytes":total_bytes,"file_write_seconds":file_write_s,
     "zip_write_seconds":zip_write_s,"zip_read_seconds":zip_read_s,
     "archive_ok":bad is None,"digest":digest}
Path(os.environ["CLOUD_TASK_ARTIFACTS"],"metrics.json").write_text(json.dumps(m),encoding="utf-8")
'''

def run_sweep(label, kind, workers, task_code):
    with tempfile.TemporaryDirectory(prefix="cloud-sandbox-perf-") as td:
        project = Path(td)
        shutil.copytree(helpers, project / "sandbox")
        (project / "uploads").mkdir()
        tasks = [{"id": f"{kind}_{i:02d}", "name": f"{label} task {i+1}",
                  "timeout_seconds": 180, "code": task_code} for i in range(32)]
        manifest = {"version":1,"name":label,"workers":workers,
                    "timeout_seconds":180,"tasks":tasks}
        manifest_path = project / "sandbox" / "perf-manifest.json"
        manifest_path.write_text(json.dumps(manifest),encoding="utf-8")
        env = os.environ.copy()
        for key in ("SITE_HANDLER_API_KEY","SITE_HANDLER_BASE_URL","SITE_HANDLER_TIMEOUT_SECONDS",
                    "GITHUB_TOKEN","GH_TOKEN","BROWSER_PROFILE_ENCRYPTION_KEY",
                    "CLOUD_BROWSER_PROFILE_DIR","CLOUD_BROWSER_PROFILE_OUTPUT_DIR",
                    "CLOUD_BROWSER_PROFILE_LOCK_DIR","CLOUD_BROWSER_PROFILE_IDS",
                    "CLOUD_BROWSER_PROFILE_LOAD_IDS","CLOUD_BROWSER_PROFILE_SAVE_IDS"):
            env.pop(key,None)
        env["CLOUD_SANDBOX_HELPERS"] = str(project / "sandbox")
        env["PYTHONHASHSEED"] = "0"
        started = time.perf_counter()
        proc = subprocess.run(
            [sys.executable,"-u",str(project/"sandbox"/"worker.py"),
             "--manifest","sandbox/perf-manifest.json","--workers",str(workers),
             "--timeout-seconds","180"],
            cwd=project,env=env,text=True,encoding="utf-8",errors="replace",
            capture_output=True,timeout=900
        )
        wall = time.perf_counter() - started
        summary_path = project / "cloud-sandbox-output" / "summary.json"
        if not summary_path.is_file():
            raise RuntimeError(f"{label} workers={workers}: missing summary.json; rc={proc.returncode}; stdout={proc.stdout[-2500:]}; stderr={proc.stderr[-2500:]}")
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        counts = summary.get("counts",{})
        if proc.returncode != 0 or counts.get("success") != 32 or summary.get("task_count") != 32:
            raise RuntimeError(f"{label} workers={workers}: incomplete run; rc={proc.returncode}; counts={counts}; stdout={proc.stdout[-2500:]}; stderr={proc.stderr[-2500:]}")
        metrics = []
        for i in range(32):
            mp = project / "cloud-sandbox-output" / "tasks" / f"{kind}_{i:02d}" / "artifacts" / "metrics.json"
            if not mp.is_file():
                raise RuntimeError(f"{label}: missing task metrics {mp}")
            metrics.append(json.loads(mp.read_text(encoding="utf-8")))
        task_durations = [x.get("duration_seconds",0) for x in summary.get("tasks",[])]
        row = {
            "label":label,"kind":kind,"workers_requested":workers,
            "workers_observed":summary.get("max_simultaneous_tasks"),
            "tasks":32,"success":counts.get("success"),"wall_seconds":round(wall,6),
            "tasks_per_second":round(32/wall,4) if wall else None,
            "task_latency_seconds":{"p50":pct(task_durations,0.50),"p95":pct(task_durations,0.95),
                                    "max":round(max(task_durations),6) if task_durations else None},
            "task_metrics":metrics
        }
        if kind == "cpu":
            total_iterations = sum(x["iterations"] for x in metrics)
            total_cpu = sum(x["cpu_seconds"] for x in metrics)
            row["operations"] = total_iterations
            row["aggregate_iterations_per_second_wall"] = round(total_iterations/wall,2)
            row["mean_task_hash_iterations_per_second"] = round(total_iterations/total_cpu,2) if total_cpu else None
        elif kind == "files":
            total_files = sum(x["files"] for x in metrics)
            total_bytes = sum(x["bytes"] for x in metrics)
            row["files_processed"] = total_files
            row["data_mib"] = round(total_bytes/(1024*1024),4)
            row["file_ops_per_second_wall"] = round((total_files*4)/wall,2)
            row["file_mib_per_second_wall"] = round(total_bytes/(1024*1024)/wall,4)
            for stage, count_key in (("create","files"),("stat","files"),("read_hash","files"),("delete","files")):
                elapsed = sum(x[f"{stage}_seconds"] for x in metrics)
                n = sum(x[count_key] for x in metrics)
                row[f"{stage}_ops_per_second"] = round(n/elapsed,2) if elapsed else None
                per_file_ms = [1000*x[f"{stage}_seconds"]/x[count_key] for x in metrics if x[count_key]]
                row[f"{stage}_latency_ms_per_file"] = {"p50":pct(per_file_ms,0.50),"p95":pct(per_file_ms,0.95)}
        elif kind == "mixed":
            total_files = sum(x["files"] for x in metrics)
            total_bytes = sum(x["file_bytes"] for x in metrics)
            row["mixed_transactions_per_second"] = round(32/wall,4)
            row["files_processed"] = total_files
            row["file_mib"] = round(total_bytes/(1024*1024),4)
            row["zip_archives_valid"] = all(x["archive_ok"] for x in metrics)
            row["mean_cpu_iterations_per_second"] = round(sum(x["cpu_iterations"] for x in metrics)/sum(x["cpu_seconds"] for x in metrics),2)
        row.pop("task_metrics",None)
        return row

def run_transfers():
    root = Path(tempfile.mkdtemp(prefix="cloud-sandbox-transfer-"))
    try:
        block = bytes(range(256)) * 4096  # exactly 1 MiB
        rows = []
        for mib in (1,10,50,100):
            source = root / f"source-{mib}.bin"
            dest = root / f"dest-{mib}.bin"
            total = mib * 1024 * 1024
            t0 = time.perf_counter()
            with source.open("wb") as f:
                remaining = total
                while remaining:
                    piece = block[:min(len(block),remaining)]
                    f.write(piece)
                    remaining -= len(piece)
            write_s = time.perf_counter() - t0
            src_hash = hashlib.sha256()
            t0 = time.perf_counter()
            with source.open("rb") as src, dest.open("wb") as dst:
                while True:
                    chunk = src.read(1024*1024)
                    if not chunk:
                        break
                    src_hash.update(chunk)
                    dst.write(chunk)
            copy_s = time.perf_counter() - t0
            dst_hash = hashlib.sha256()
            t0 = time.perf_counter()
            with dest.open("rb") as f:
                while True:
                    chunk = f.read(1024*1024)
                    if not chunk:
                        break
                    dst_hash.update(chunk)
            verify_s = time.perf_counter() - t0
            if src_hash.digest() != dst_hash.digest() or dest.stat().st_size != total:
                raise RuntimeError(f"Transfer integrity failed for {mib} MiB.")
            rows.append({
                "size_mib":mib,"bytes":total,
                "write_seconds":round(write_s,6),"write_mib_s":round(mib/write_s,3) if write_s else None,
                "copy_seconds":round(copy_s,6),"copy_mib_s":round(mib/copy_s,3) if copy_s else None,
                "read_verify_seconds":round(verify_s,6),"read_verify_mib_s":round(mib/verify_s,3) if verify_s else None,
                "sha256_match":True
            })
            source.unlink(missing_ok=True)
            dest.unlink(missing_ok=True)
        return rows
    finally:
        shutil.rmtree(root,ignore_errors=True)

results = {
    "generated_at_utc":datetime.now(timezone.utc).isoformat(),
    "host":"GitHub Actions windows-latest runner",
    "method":"Nested Cloud Sandbox Worker processes, separate disposable temp workspaces per sweep",
    "cpu":[],
    "file_operations":[],
    "mixed_workload":[],
    "file_transfer":[],
    "mysql":{
        "status":"NOT_RUN_REAL_MYSQL",
        "reason":"No dedicated disposable MySQL test database is configured for the requested site. The previously checked Site Handler key was bound to a different domain and its database capability was disabled. No mock/SQLite result is labelled as MySQL."
    },
    "full_site_workload":{
        "status":"PARTIAL_SYNTHETIC_ONLY",
        "scope":"CPU hashing + file create/read/hash + ZIP compression/extraction under Cloud Sandbox workers; excludes live Site Handler and MySQL."
    }
}

for w in (1,4,8,16,32):
    results["cpu"].append(run_sweep(f"CPU-{w} workers","cpu",w,CPU_CODE))
for w in (1,4,8,16,32):
    results["file_operations"].append(run_sweep(f"FileOps-{w} workers","files",w,FILE_CODE))
results["file_transfer"] = run_transfers()
for w in (8,16,32):
    results["mixed_workload"].append(run_sweep(f"Mixed-{w} workers","mixed",w,MIXED_CODE))

out_json = outer_artifacts / "cloud-sandbox-performance.json"
out_json.write_text(json.dumps(results,indent=2),encoding="utf-8")
lines = [
    "# Cloud Sandbox performance benchmark",
    "",
    f"Generated: {results['generated_at_utc']}",
    "",
    "## CPU",
    "| Workers | Observed peak | Wall s | Tasks/s | Hash iterations/s | Task p50 s | Task p95 s |",
    "|---:|---:|---:|---:|---:|---:|---:|"
]
for r in results["cpu"]:
    lines.append(f"| {r['workers_requested']} | {r['workers_observed']} | {r['wall_seconds']} | {r['tasks_per_second']} | {r['aggregate_iterations_per_second_wall']} | {r['task_latency_seconds']['p50']} | {r['task_latency_seconds']['p95']} |")
lines += ["","## File operations","| Workers | Peak | Wall s | Files | File ops/s | MiB/s | Create ops/s | Read+hash ops/s |","|---:|---:|---:|---:|---:|---:|---:|---:|"]
for r in results["file_operations"]:
    lines.append(f"| {r['workers_requested']} | {r['workers_observed']} | {r['wall_seconds']} | {r['files_processed']} | {r['file_ops_per_second_wall']} | {r['file_mib_per_second_wall']} | {r['create_ops_per_second']} | {r['read_hash_ops_per_second']} |")
lines += ["","## File transfer (local runner disk, not remote website)","| Size MiB | Write MiB/s | Copy MiB/s | Read+verify MiB/s | SHA256 |","|---:|---:|---:|---:|:---:|"]
for r in results["file_transfer"]:
    lines.append(f"| {r['size_mib']} | {r['write_mib_s']} | {r['copy_mib_s']} | {r['read_verify_mib_s']} | {'OK' if r['sha256_match'] else 'FAIL'} |")
lines += ["","## Mixed synthetic workload","| Workers | Peak | Wall s | Transactions/s | Task p50 s | Task p95 s | ZIP valid |","|---:|---:|---:|---:|---:|---:|:---:|"]
for r in results["mixed_workload"]:
    lines.append(f"| {r['workers_requested']} | {r['workers_observed']} | {r['wall_seconds']} | {r['mixed_transactions_per_second']} | {r['task_latency_seconds']['p50']} | {r['task_latency_seconds']['p95']} | {'yes' if r['zip_archives_valid'] else 'no'} |")
lines += ["","## MySQL","NOT RUN against a real MySQL server: separate disposable database and matching Site Handler DB capability are not available in this environment.","","## Full site workload","Partial synthetic workload only. Live PHP Site Handler + MySQL was not exercised."]
(outer_artifacts / "cloud-sandbox-performance.md").write_text("\\n".join(lines)+"\\n",encoding="utf-8")
print("PERFORMANCE_REPORT=" + json.dumps({
    "cpu":[{k:v for k,v in x.items() if k not in ("task_latency_seconds",)} for x in results["cpu"]],
    "file_operations":[{k:v for k,v in x.items() if k not in ("task_latency_seconds",)} for x in results["file_operations"]],
    "file_transfer":results["file_transfer"],
    "mixed_workload":[{k:v for k,v in x.items() if k not in ("task_latency_seconds",)} for x in results["mixed_workload"]],
    "mysql":results["mysql"],"full_site_workload":results["full_site_workload"]
},separators=(",",":")))
print("CLOUD_SANDBOX_PERFORMANCE=SUCCESS")
