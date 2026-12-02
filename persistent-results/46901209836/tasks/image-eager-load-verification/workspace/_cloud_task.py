import os,sys,re,json,urllib.parse,collections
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
 if m: current={'slug':m.group(1),'services':[]};cats.append(current);continue
 m=re.match(r"^\s{12}\['slug'\s*=>\s*'([^']+)'",line)
 if m and current is not None:current['services'].append(m.group(1))
routes=[f"https://servis-remstroi.ru/uslugi/{c['slug']}/{s}/" for c in cats for s in c['services'] if s!='zalivka-fundamentov']
result={'status':'running','routes_tested':len(routes),'pages':[],'unique_image_sources':[]}
image_sources={}
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome',headless=True)
 page=browser.new_page(viewport={'width':1365,'height':900})
 for url in routes:
  item={'url':url}
  try:
   res=page.goto(url,wait_until='domcontentloaded',timeout=25000);item['http']=res.status if res else None
   imgs=page.locator('main img').evaluate_all("xs=>xs.map((x,i)=>({i,src:x.currentSrc||x.src,loading:x.loading,alt:x.alt,initialComplete:x.complete,initialWidth:x.naturalWidth}))")
   page.locator('main img').evaluate_all("xs=>xs.forEach(x=>{x.loading='eager';x.fetchPriority='high'})")
   page.wait_for_function("()=>Array.from(document.querySelectorAll('main img')).every(x=>x.complete)",timeout=12000)
   states=page.locator('main img').evaluate_all("xs=>xs.map((x,i)=>({i,src:x.currentSrc||x.src,loading:x.loading,alt:x.alt,complete:x.complete,naturalWidth:x.naturalWidth,naturalHeight:x.naturalHeight}))")
   item['images']=states
   item['broken_images']=[x for x in states if not x['complete'] or x['naturalWidth']<=0]
   item['valid']=item['http']==200 and not item['broken_images']
   for im in states:
    if im['src']:image_sources[im['src']]=image_sources.get(im['src'],0)+1
  except Exception as e:item['valid']=False;item['error']=str(e)[:600]
  result['pages'].append(item)
 browser.close()
api_results=[]
for src,count in image_sources.items():
 parsed=urllib.parse.urlparse(src)
 path=urllib.parse.unquote(parsed.path).lstrip('/')
 if parsed.netloc and parsed.netloc not in ['servis-remstroi.ru','www.servis-remstroi.ru']: api_results.append({'src':src,'count':count,'local_file':False,'reason':'external host'});continue
 if not path:api_results.append({'src':src,'count':count,'local_file':False,'reason':'empty path or site root'});continue
 exists=api.exists(path)
 stat=api.stat(path) if exists else {}
 api_results.append({'src':src,'count':count,'path':path,'local_file':exists,'size':stat.get('size') if exists else None})
result['unique_image_sources']=api_results
result['pages_failed']=[{'url':x['url'],'http':x.get('http'),'broken_images':x.get('broken_images'),'error':x.get('error')} for x in result['pages'] if not x['valid']]
result['missing_files']=[x for x in api_results if not x['local_file']]
result['status']='success' if not result['pages_failed'] and not result['missing_files'] else 'failed'
(out/'image-eager-load-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'status':result['status'],'routes_tested':result['routes_tested'],'pages_failed_count':len(result['pages_failed']),'pages_failed':result['pages_failed'][:20],'unique_image_sources':len(api_results),'missing_files':result['missing_files'][:30]},ensure_ascii=False,indent=2))
if result['status']!='success':raise RuntimeError('Image eager-load verification found actual missing or failed images.')