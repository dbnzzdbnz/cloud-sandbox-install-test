from pathlib import Path
import os, json
artifacts=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
artifacts.mkdir(parents=True,exist_ok=True)
marker="CLOUD_SANDBOX_SYNTHETIC_CROSS_TASK_MARKER_20261203"
(artifacts/"sibling-marker.txt").write_text(marker,encoding="utf-8")
print("SYNTHETIC_MARKER_CREATED")
