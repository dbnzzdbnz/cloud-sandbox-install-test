from pathlib import Path
import json, os
import sys
sys.path.insert(0, os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
api = SiteFilesApiClient.from_environment()
out = Path(os.environ['CLOUD_TASK_ARTIFACTS']); out.mkdir(parents=True, exist_ok=True)
caps = api.capabilities(refresh=True)
root = api.list_dir('', limit=500)
items = api.walk_all('', limit=500, max_depth=5, max_entries=30000, include_hidden=False)
paths = sorted([x.get('path','') for x in items if isinstance(x,dict)])
selected = [p for p in paths if any(k in p.lower() for k in ['service-catalog.php','zalivka-fundamentov','remont-protechek','fundamentnye-raboty','page-hero.php','service-page','service-form','application']) and not any(k in p.lower() for k in ['config','secret','session','cookie','db.php'])]
contents = {}
for p in selected:
  try:
    st = api.stat(p)
    if st.get('type') == 'file' and st.get('size',0) <= 180000:
      contents[p] = api.read_bytes(p).decode('utf-8-sig',errors='replace')
  except Exception as e: contents[p] = 'READ_ERROR: '+type(e).__name__
(out/'site-inventory.json').write_text(json.dumps({'features':caps.get('features',{}),'root':root,'paths':paths,'selected_paths':selected,'selected_contents':contents},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'root_count':len(root.get('items',[])),'walk_entries':len(items),'selected_paths':selected,'features':caps.get('features',{})},ensure_ascii=False,indent=2))