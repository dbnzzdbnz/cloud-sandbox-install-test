from pathlib import Path
import os, subprocess, sys
root = Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve().parent
cmd = [sys.executable, "-u", str(root / "sandbox" / "queue_client.py"),
       "--workers", "16", "--timeout-seconds", "180", "--max-wait-seconds", "300"]
p = subprocess.run(cmd, cwd=root, text=True, capture_output=True, timeout=360)
print(p.stdout[-12000:])
if p.stderr:
    print("STDERR_TAIL:", p.stderr[-4000:])
if p.returncode:
    raise SystemExit(p.returncode)
print("QUEUE_16_WORKER_TEST=SUCCESS")