import os,sys,json
from pathlib import Path
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']); out.mkdir(parents=True,exist_ok=True)
full=api.walk_all('assets/images/portfolio/our-works/full',limit=500,max_depth=2,max_entries=10000,include_hidden=False)
thumb=api.walk_all('assets/images/portfolio/our-works/thumbs',limit=500,max_depth=2,max_entries=10000,include_hidden=False)
files=lambda xs: sorted(x['path'] for x in xs if x.get('type')=='file' and str(x.get('path','')).lower().endswith(('.jpg','.jpeg','.png','.webp','.avif')))
f,t=files(full),files(thumb)
missing=[p for p in t if p.replace('/thumbs/','/full/') not in f]
payload={'full_count':len(f),'thumb_count':len(t),'full_files':f,'thumbnail_without_matching_full':[p.rsplit('/',1)[-1] for p in missing],'credentials_emitted':False,'site_files_modified':False,'database_modified':False}
(out/'portfolio-full-inventory.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'full_count':len(f),'thumbnail_count':len(t),'matching_thumb_full_count':len(t)-len(missing),'sample_full':f[:20],'thumbs_missing_full':[p.rsplit('/',1)[-1] for p in missing[:60]],'no_changes':True},ensure_ascii=False,indent=2))