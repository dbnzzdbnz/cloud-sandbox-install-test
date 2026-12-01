import json, os, sys
from pathlib import Path

sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient, SiteFileNotFoundError

client = SiteFilesApiClient.from_environment()
root = client.list_dir("", limit=200)
try:
    folder = client.list_dir("001", limit=500)
    inventory = client.walk_all("001", limit=500, max_depth=4, max_entries=5000)
except SiteFileNotFoundError:
    folder = {"error": "001 folder not found"}
    inventory = []

try:
    site_tree = client.walk_all("", limit=500, max_depth=4, max_entries=15000)
except Exception as exc:
    site_tree = []
    tree_error = type(exc).__name__ + ": " + str(exc)
else:
    tree_error = None

videos = [
    {"path": item.get("path"), "size": item.get("size"), "modified": item.get("modified")}
    for item in inventory
    if str(item.get("path", "")).lower().endswith((".mp4", ".mov", ".webm", ".m4v"))
]
php_files = sorted(
    item.get("path", "")
    for item in site_tree
    if str(item.get("path", "")).lower().endswith(".php")
)
relevant = [
    p for p in php_files
    if any(token in p.lower() for token in ("index.php", "home", "header", "footer", "review", "otzy", "page-hero"))
]
print(json.dumps({
    "status": "ok",
    "root_entries": [{"name": x.get("name"), "type": x.get("type"), "size": x.get("size")} for x in root.get("items", [])],
    "source_001_entries": [{"name": x.get("name"), "type": x.get("type"), "size": x.get("size")} for x in folder.get("items", [])],
    "source_video_count": len(videos),
    "source_videos": videos,
    "php_file_count_depth4": len(php_files),
    "relevant_php_paths": relevant[:200],
    "tree_error": tree_error
}, ensure_ascii=False, indent=2))
