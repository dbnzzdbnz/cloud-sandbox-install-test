from __future__ import annotations
import json, os, sys, hashlib, re, io
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']); out.mkdir(parents=True,exist_ok=True)
catalog_raw=api.read_bytes('includes/service-catalog.php')
(out/'service-catalog.php.txt').write_bytes(catalog_raw)
catalog_text=catalog_raw.decode('utf-8-sig')
php_code="<?php\n$root = rtrim((string)($_SERVER['DOCUMENT_ROOT'] ?? ''), '/\\\\');\n$path = $root . '/includes/service-catalog.php';\n$catalog = require $path;\necho json_encode(['root'=>$root,'catalog'=>$catalog], JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES);\n"
php_result=api.execute_php(php_code,request_timeout_seconds=45)
if not php_result.get('success') and not php_result.get('ok'): raise RuntimeError('Could not evaluate live service catalog via PHP: '+json.dumps(php_result,ensure_ascii=False)[:1000])
payload=php_result.get('stdout') or php_result.get('output') or php_result.get('result')
if isinstance(payload,dict) and 'stdout' in payload: payload=payload['stdout']
if not isinstance(payload,str): payload=json.dumps(payload,ensure_ascii=False)
match=re.search(r'\{.*\}',payload,re.S)
if not match: raise RuntimeError('PHP catalog JSON output missing; keys='+str(list(php_result.keys())))
catalog=json.loads(match.group(0))
(out/'service-catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2),encoding='utf-8')
thumbs=api.walk_all('assets/images/portfolio/our-works/thumbs',limit=500,max_depth=2,max_entries=2000,include_hidden=False)
images=[x for x in thumbs if x.get('type')=='file' and str(x.get('path','')).lower().endswith(('.jpg','.jpeg','.png','.webp','.avif'))]
images.sort(key=lambda x:x.get('path',''))
image_rows=[]
try:
 from PIL import Image,ImageOps,ImageDraw,ImageFont
 pil_ok=True
except Exception:
 pil_ok=False
if pil_ok:
  font=ImageFont.load_default()
  per_sheet=60
  for page_start in range(0,len(images),per_sheet):
    chosen=images[page_start:page_start+per_sheet]
    cols=6; cell_w=190; cell_h=158; rows=(len(chosen)+cols-1)//cols
    sheet=Image.new('RGB',(cols*cell_w,rows*cell_h),(248,248,242))
    draw=ImageDraw.Draw(sheet)
    for j,item in enumerate(chosen):
      pth=item['path']; raw=api.read_bytes(pth)
      try:
        im=Image.open(io.BytesIO(raw)).convert('RGB')
        im.thumbnail((cell_w-12,cell_h-35))
        x=(j%cols)*cell_w+(cell_w-im.width)//2; y=(j//cols)*cell_h+4
        sheet.paste(im,(x,y))
        label=Path(pth).name
        draw.text(((j%cols)*cell_w+6,(j//cols)*cell_h+cell_h-25),label,fill=(30,40,25),font=font)
        image_rows.append({'path':pth,'size':len(raw),'width':Image.open(io.BytesIO(raw)).width,'height':Image.open(io.BytesIO(raw)).height})
      except Exception as e:
        draw.text(((j%cols)*cell_w+6,(j//cols)*cell_h+10),'READ ERROR',fill=(180,0,0),font=font)
        image_rows.append({'path':pth,'size':len(raw),'error':str(e)[:200]})
    name=f'gallery-contact-sheet-{page_start//per_sheet+1:02d}.jpg'
    sheet.save(out/name,'JPEG',quality=82,optimize=True)
else:
  for item in images: image_rows.append({'path':item.get('path'),'size':item.get('size')})
inventory={'catalog':catalog,'image_count':len(images),'image_samples':image_rows,'image_contact_sheets':len(list(out.glob('gallery-contact-sheet-*.jpg'))),'pillow_available':pil_ok,'credentials_emitted':False,'site_files_modified':False,'database_modified':False}
(out/'gallery-catalog-inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'catalog_categories':len(catalog.get('catalog',[])) if isinstance(catalog,dict) and isinstance(catalog.get('catalog'),list) else None,'catalog_keys':list(catalog.keys()),'root':catalog.get('root'),'category_titles':[x.get('title') for x in catalog.get('catalog',[])],'image_count':len(images),'image_samples':image_rows[:15],'contact_sheets':inventory['image_contact_sheets'],'pillow_available':pil_ok,'modified':False},ensure_ascii=False))