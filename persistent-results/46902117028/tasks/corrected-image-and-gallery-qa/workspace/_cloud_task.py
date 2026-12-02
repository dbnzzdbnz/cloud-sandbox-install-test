import os,sys,re,json,urllib.parse
from pathlib import Path
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
from playwright.sync_api import sync_playwright
api=SiteFilesApiClient.from_environment()
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']);out.mkdir(parents=True,exist_ok=True)
catalog=api.read_bytes('includes/service-catalog.php').decode('utf-8-sig')
cats=[];current=None
for line in catalog.splitlines():
 m=re.match(r"^\s{8}'slug'\s*=>\s*'([^']+)'",line)
 if m:current={'slug':m.group(1),'services':[]};cats.append(current);continue
 m=re.match(r"^\s{12}\['slug'\s*=>\s*'([^']+)'",line)
 if m and current is not None:current['services'].append(m.group(1))
base='https://servis-remstroi.ru'
routes=[{'category':c['slug'],'slug':s,'url':base+'/uslugi/'+c['slug']+'/'+s+'/'} for c in cats for s in c['services'] if s!='zalivka-fundamentov']
qa={'status':'running','routes_tested':len(routes),'pages':[],'gallery_interaction':None,'browser_errors':[],'missing_files':[]}
errors=[];file_sources={}
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome',headless=True)
 page=browser.new_page(viewport={'width':1365,'height':1000})
 page.on('pageerror',lambda e: errors.append(str(e)))
 page.on('console',lambda m: errors.append('console.error: '+m.text) if m.type=='error' else None)
 for r in routes:
  item={'url':r['url']}
  try:
   res=page.goto(r['url'],wait_until='domcontentloaded',timeout=25000);item['http']=res.status if res else None
   images=page.locator('main img').evaluate_all("xs=>xs.map((x,i)=>({i,src:x.getAttribute('src')||'',loading:x.loading,alt:x.alt,inDialog:!!x.closest('dialog'),dialogOpen:!!x.closest('dialog[open]')}))")
   item['intentional_lightbox_placeholders']=[x for x in images if x['inDialog'] and not x['src'] and not x['dialogOpen']]
   item['invalid_empty_sources']=[x for x in images if not x['src'] and not (x['inDialog'] and not x['dialogOpen'])]
   page.locator('main img').evaluate_all("xs=>xs.forEach(x=>{if(!(x.closest('dialog')&&!x.closest('dialog[open]')&&!x.getAttribute('src'))){x.loading='eager';x.fetchPriority='high'}})")
   page.wait_for_function("()=>Array.from(document.querySelectorAll('main img')).every(x=>(x.closest('dialog')&&!x.closest('dialog[open]')&&!x.getAttribute('src'))||x.complete)",timeout=12000)
   states=page.locator('main img').evaluate_all("xs=>xs.map((x,i)=>({i,src:x.currentSrc||x.getAttribute('src')||'',complete:x.complete,naturalWidth:x.naturalWidth,inDialog:!!x.closest('dialog'),dialogOpen:!!x.closest('dialog[open]')}))")
   item['broken_visible_images']=[x for x in states if not (x['inDialog'] and not x['dialogOpen'] and not x['src']) and (not x['complete'] or x['naturalWidth']<=0)]
   item['valid']=item['http']==200 and not item['invalid_empty_sources'] and not item['broken_visible_images']
   for im in states:
    if im['src']:file_sources[im['src']]=file_sources.get(im['src'],0)+1
  except Exception as e:item['valid']=False;item['error']=str(e)[:800]
  qa['pages'].append(item)
 # Verify the only gallery/lightbox page with a deferred image source actually loads on open.
 url=base+'/uslugi/krovelnye-raboty/remont-protechek/'
 page.goto(url,wait_until='domcontentloaded',timeout=25000)
 first=page.locator('.sr-gallery-open').first
 expected=first.get_attribute('data-full')
 page.locator('.sr-gallery-open').first.click()
 dialog=page.locator('dialog.sr-lightbox')
 dialog.wait_for(state='visible',timeout=5000)
 light=dialog.locator('[data-sr-light-image]')
 page.wait_for_function("()=>{const x=document.querySelector('[data-sr-light-image]');return !!x&&x.complete&&x.naturalWidth>0}",timeout=10000)
 actual=light.get_attribute('src')
 qa['gallery_interaction']={'opened':True,'expected_src':expected,'actual_src':actual,'naturalWidth':light.evaluate('(x)=>x.naturalWidth'),'title':dialog.locator('[data-sr-light-title]').inner_text(),'matches_gallery_item':actual==expected}
 dialog.locator('[data-sr-close]').click()
 qa['gallery_interaction']['closed']=not dialog.evaluate('(x)=>x.open')
 browser.close()
for src,count in file_sources.items():
 parsed=urllib.parse.urlparse(src);path=urllib.parse.unquote(parsed.path).lstrip('/')
 if parsed.netloc and parsed.netloc not in ['servis-remstroi.ru','www.servis-remstroi.ru']:qa['missing_files'].append({'src':src,'reason':'external host'});continue
 if path and not api.exists(path):qa['missing_files'].append({'src':src,'path':path,'reason':'file missing','count':count})
qa['browser_errors']=errors
qa['invalid_pages']=[{'url':x['url'],'http':x.get('http'),'error':x.get('error'),'empty':x.get('invalid_empty_sources'),'broken':x.get('broken_visible_images')} for x in qa['pages'] if not x['valid']]
qa['status']='success' if len(qa['pages'])==46 and all(x['valid'] for x in qa['pages']) and qa['gallery_interaction']['matches_gallery_item'] and qa['gallery_interaction']['closed'] and not qa['missing_files'] and not errors else 'failed'
(out/'corrected-image-and-gallery-qa.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'status':qa['status'],'pages_tested':len(qa['pages']),'failed_pages':qa['invalid_pages'],'gallery_interaction':qa['gallery_interaction'],'unique_local_images':len(file_sources),'missing_files':qa['missing_files'],'browser_errors':errors},ensure_ascii=False,indent=2))
if qa['status']!='success':raise RuntimeError('Corrected eager image and gallery checks failed.')