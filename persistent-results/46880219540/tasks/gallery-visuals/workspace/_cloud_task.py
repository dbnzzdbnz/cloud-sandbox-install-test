from __future__ import annotations
import json, os, sys, hashlib, io
from pathlib import Path
sys.path.insert(0, os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
from PIL import Image, ImageOps, ImageDraw, ImageFont
api=SiteFilesApiClient.from_environment()
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']); out.mkdir(parents=True,exist_ok=True)
thumbs=api.walk_all('assets/images/portfolio/our-works/thumbs',limit=500,max_depth=2,max_entries=10000,include_hidden=False)
images=[x for x in thumbs if x.get('type')=='file' and str(x.get('path','')).lower().endswith(('.jpg','.jpeg','.png','.webp','.avif'))]
images.sort(key=lambda x:x.get('path',''))
per_sheet=36; cols=6; cell_w=200; cell_h=170; font=ImageFont.load_default(); rows_data=[]; errors=[]
for sheet_index,start in enumerate(range(0,len(images),per_sheet),start=1):
  chosen=images[start:start+per_sheet]
  sheet=Image.new('RGB',(cols*cell_w,6*cell_h),(248,248,242))
  draw=ImageDraw.Draw(sheet)
  for j,item in enumerate(chosen):
    pth=item['path']
    try:
      raw=api.read_bytes(pth)
      im=Image.open(io.BytesIO(raw)).convert('RGB')
      iw,ih=im.size
      im.thumbnail((cell_w-12,cell_h-33))
      x=(j%cols)*cell_w+(cell_w-im.width)//2; y=(j//cols)*cell_h+4
      sheet.paste(im,(x,y))
      draw.text(((j%cols)*cell_w+6,(j//cols)*cell_h+cell_h-24),Path(pth).name,fill=(25,35,20),font=font)
      rows_data.append({'path':pth,'size':len(raw),'width':iw,'height':ih})
    except Exception as e:
      draw.text(((j%cols)*cell_w+6,(j//cols)*cell_h+12),'READ ERROR',fill=(180,0,0),font=font)
      errors.append({'path':pth,'error':str(e)[:250]})
  name=f'gallery-contact-sheet-{sheet_index:02d}.jpg'
  sheet.save(out/name,'JPEG',quality=78,optimize=True)
inventory={'thumbnail_count':len(images),'read_count':len(rows_data),'errors':errors,'images':rows_data,'contact_sheets':[p.name for p in sorted(out.glob('gallery-contact-sheet-*.jpg'))],'credentials_emitted':False,'site_files_modified':False,'database_modified':False}
(out/'gallery-visual-inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'thumbnail_count':len(images),'read_count':len(rows_data),'errors':len(errors),'contact_sheets':inventory['contact_sheets'],'sample':rows_data[:20],'site_files_modified':False,'database_modified':False},ensure_ascii=False))