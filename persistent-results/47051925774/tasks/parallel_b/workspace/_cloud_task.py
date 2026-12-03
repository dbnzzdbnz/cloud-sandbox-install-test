import json, os, time
from pathlib import Path
start = time.time()
time.sleep(3)
end = time.time()
Path(os.environ["CLOUD_TASK_ARTIFACTS"], "parallel-proof.json").write_text(
    json.dumps({"task":"B","started":start,"finished":end}), encoding="utf-8")
print("PARALLEL_TASK=B")
print("ELAPSED_SECONDS=%.3f" % (end-start))