from __future__ import annotations
import json, os, sys, base64, mimetypes, html
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']); out.mkdir(parents=True,exist_ok=True)
thumbs=api.walk_all('assets/images/portfolio/our-works/thumbs',limit=500,max_depth=2,max_entries=10000,include_hidden=False)
images=[x for x in thumbs if x.get('type')=='file' and str(x.get('path','')).lower().endswith(('.jpg','.jpeg','.png','.webp','.avif'))]
images.sort(key=lambda x:x.get('path',''))
print('GALLERY_THUMBNAILS='+str(len(images)))
cards=[]; read_errors=[]
for item in images:
  pth=item['path']
  try:
    raw=api.read_bytes(pth)
    ext=Path(pth).suffix.lower()
    mime={'.jpg':'image/jpeg','.jpeg':'image/jpeg','.png':'image/png','.webp':'image/webp','.avif':'image/avif'}.get(ext,'application/octet-stream')
    cards.append({'path':pth,'size':len(raw),'src':'data:'+mime+';base64,'+base64.b64encode(raw).decode('ascii')})
  except Exception as e: read_errors.append({'path':pth,'error':str(e)[:200]})
per_sheet=36; contact=[]
with sync_playwright() as p:
  browser=p.chromium.launch(headless=True,executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe')
  page=browser.new_page(viewport={'width':1200,'height':1000},device_scale_factor=1)
  for start in range(0,len(cards),per_sheet):
    chunk=cards[start:start+per_sheet]
    cells=''.join('<div class="cell"><img src="'+x['src']+'"><div>'+html.escape(Path(x['path']).name)+'</div><small>'+html.escape(x['path'])+'</small></div>' for x in chunk)
    markup='<!doctype html><html><head><meta charset="utf-8"><style>body{margin:0;padding:16px;background:#f7f7f0;font:12px Arial,sans-serif}.grid{display:grid;grid-template-columns:repeat(6,1fr);gap:10px}.cell{height:150px;overflow:hidden;background:white;border:1px solid #d5dacd;border-radius:8px;padding:5px;display:flex;flex-direction:column;align-items:center;justify-content:center}.cell img{width:100%;height:112px;object-fit:contain}.cell div{font-weight:bold;font-size:12px;margin-top:3px}.cell small{font-size:8px;color:#52624a;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;width:100%;text-align:center}</style></head><body><h3>Галерея Servis-Remstroi — миниатюры '+str(start+1)+'–'+str(start+len(chunk))+'</h3><div class="grid">'+cells+'</div></body></html>'
    page.set_content(markup,wait_until='load',timeout=60000)
    page.wait_for_timeout(150)
    name=f'gallery-contact-sheet-{start//per_sheet+1:02d}.png'
    page.screenshot(path=str(out/name),full_page=True)
    contact.append(name)
  browser.close()
inventory={'thumbnail_count':len(images),'read_count':len(cards),'errors':read_errors,'contact_sheets':contact,'image_paths':[{'path':x['path'],'size':x['size']} for x in cards],'credentials_emitted':False,'site_files_modified':False,'database_modified':False}
(out/'gallery-visual-inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'thumbnail_count':len(images),'read_count':len(cards),'errors':len(read_errors),'contact_sheets':contact,'first_images':inventory['image_paths'][:10],'site_files_modified':False,'database_modified':False},ensure_ascii=False))