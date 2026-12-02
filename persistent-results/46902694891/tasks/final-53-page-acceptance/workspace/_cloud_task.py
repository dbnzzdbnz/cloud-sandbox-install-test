import os,sys,re,json,collections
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
if len(cats)!=6 or sum(len(c['services']) for c in cats)!=47:raise RuntimeError('Unexpected catalogue service totals')
base='https://servis-remstroi.ru'
routes=[{'kind':'service','category':c['slug'],'slug':s,'url':base+'/uslugi/'+c['slug']+'/'+s+'/'} for c in cats for s in c['services'] if s!='zalivka-fundamentov']
routes += [{'kind':'category','category':c['slug'],'url':base+'/uslugi/'+c['slug']+'/'} for c in cats]
routes += [{'kind':'index','url':base+'/uslugi/'}]
if len(routes)!=53:raise RuntimeError('Expected 53 target pages, got '+str(len(routes)))
qa={'status':'running','target_pages':len(routes),'service_pages':46,'category_pages':6,'catalogue_pages':1,'pages':[],'viewport_widths':[1440,1024,768,390,360],'browser_errors':[],'same_site_request_failures':[]}
errors=[];request_failures=[];canonical_map={};title_map={}
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome',headless=True)
 page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
 page.set_default_timeout(10000)
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('console',lambda m:errors.append('console.error: '+m.text) if m.type=='error' else None)
 page.on('requestfailed',lambda req:request_failures.append({'url':req.url,'failure':req.failure}) if 'servis-remstroi.ru' in req.url else None)
 for r in routes:
  item=dict(r)
  try:
   response=page.goto(r['url'],wait_until='domcontentloaded',timeout=25000);item['http']=response.status if response else None
   page.locator('h1').first.wait_for(state='visible',timeout=8000)
   item['title']=page.title().strip()
   item['description']=page.locator('meta[name=description]').get_attribute('content') or ''
   item['canonical']=page.locator('link[rel=canonical]').get_attribute('href')
   item['h1_count']=page.locator('h1').count()
   item['h1']=page.locator('h1').first.inner_text().strip() if item['h1_count'] else ''
   item['lang']=page.locator('html').get_attribute('lang')
   item['body_chars']=len(page.locator('body').inner_text())
   body=page.locator('body').inner_text().lower()
   markers=['описание услуги будет добавлено','будет добавлено на следующем этапе','страница готовится к наполнению','подробные описания добавим следующим этапом','будет наполнена материалами на следующем этапе']
   item['placeholders']=[m for m in markers if m in body]
   # Empty src inside a closed dialog is a deferred lightbox placeholder, not a broken image.
   imgs=page.locator('main img').evaluate_all("xs=>xs.map((x,i)=>({i,src:x.getAttribute('src')||'',complete:x.complete,naturalWidth:x.naturalWidth,inDialog:!!x.closest('dialog'),dialogOpen:!!x.closest('dialog[open]')}))")
   item['deferred_dialog_images']=[x for x in imgs if x['inDialog'] and not x['dialogOpen'] and not x['src']]
   item['bad_empty_images']=[x for x in imgs if not x['src'] and not (x['inDialog'] and not x['dialogOpen'])]
   page.locator('main img').evaluate_all("xs=>xs.forEach(x=>{if(!(x.closest('dialog')&&!x.closest('dialog[open]')&&!x.getAttribute('src'))){x.loading='eager';x.fetchPriority='high'}})")
   page.wait_for_function("()=>Array.from(document.querySelectorAll('main img')).every(x=>(x.closest('dialog')&&!x.closest('dialog[open]')&&!x.getAttribute('src'))||x.complete)",timeout=10000)
   imgstates=page.locator('main img').evaluate_all("xs=>xs.map((x,i)=>({i,src:x.currentSrc||x.getAttribute('src')||'',complete:x.complete,naturalWidth:x.naturalWidth,inDialog:!!x.closest('dialog'),dialogOpen:!!x.closest('dialog[open]')}))")
   item['broken_images']=[x for x in imgstates if not (x['inDialog'] and not x['dialogOpen'] and not x['src']) and (not x['complete'] or x['naturalWidth']<=0)]
   item['faq_count']=page.locator('main details').count()
   item['forms']=[]
   for f in page.locator('form').all():
    fd={'action':f.get_attribute('action'),'method':(f.get_attribute('method') or '').lower(),'category':None,'slug':None,'type':None,'consent':False,'privacy':False,'honeypot':False}
    for field,key in [('service_category','category'),('service_slug','slug'),('form_type','type')]:
     loc=f.locator('[name="'+field+'"]')
     if loc.count():
      try:fd[key]=loc.first.input_value()
      except Exception:fd[key]=loc.first.get_attribute('value')
    fd['consent']=f.locator('input[type=checkbox][required]').count()>0
    fd['privacy']=f.locator('a[href="/privacy/"]').count()>0
    fd['honeypot']=f.locator('input[name*=website],input[name*=company],input[tabindex="-1"]').count()>0
    item['forms'].append(fd)
   item['viewports']=[]
   for width in qa['viewport_widths']:
    page.set_viewport_size({'width':width,'height':900})
    dims=page.evaluate('() => ({viewport:document.documentElement.clientWidth,document:document.documentElement.scrollWidth,body:document.body.scrollWidth})')
    item['viewports'].append({'width':width,**dims})
   page.set_viewport_size({'width':1440,'height':1000})
   item['overflow_widths']=[v['width'] for v in item['viewports'] if v['document']>v['viewport'] or v['body']>v['viewport']]
   base_ok=item['http']==200 and bool(item['title']) and bool(item['description']) and item['canonical']==r['url'] and item['h1_count']==1 and item['lang']=='ru' and item['body_chars']>800 and not item['placeholders'] and not item['bad_empty_images'] and not item['broken_images'] and not item['overflow_widths']
   if item['canonical']:canonical_map.setdefault(item['canonical'],[]).append(r['url'])
   title_map.setdefault(item['title'],[]).append(r['url'])
   if r['kind']=='service':
    matching=[f for f in item['forms'] if f['category']==r['category'] and f['slug']==r['slug']]
    item['form_ok']=len(matching)==1 and matching[0]['action']=='/submit-application.php' and matching[0]['method']=='post' and matching[0]['type']=='service' and matching[0]['consent'] and matching[0]['privacy'] and matching[0]['honeypot']
    item['faq_ok']=6<=item['faq_count']<=10
    item['valid']=base_ok and item['form_ok'] and item['faq_ok']
   elif r['kind']=='category':
    expected_cards=next(len(c['services']) for c in cats if c['slug']==r['category'])
    item['service_card_count']=page.locator('main .sdr-service-card').count()
    item['faq_ok']=item['faq_count']==5
    item['service_cards_ok']=item['service_card_count']==expected_cards
    item['valid']=base_ok and item['faq_ok'] and item['service_cards_ok']
   else:
    item['category_card_count']=page.locator('main .sdi-card').count()
    item['service_total']=page.locator('main .sdi-count strong').inner_text().strip()
    item['catalogue_ok']=item['category_card_count']==6 and item['service_total']=='47'
    item['valid']=base_ok and item['catalogue_ok']
  except Exception as e:item['valid']=False;item['error']=str(e)[:800]
  qa['pages'].append(item)
 browser.close()
qa['duplicate_canonicals']={k:v for k,v in canonical_map.items() if len(v)>1}
qa['duplicate_titles']={k:v for k,v in title_map.items() if k and len(v)>1}
qa['browser_errors']=errors
qa['same_site_request_failures']=request_failures
qa['invalid_pages']=[{'url':x['url'],'kind':x['kind'],'http':x.get('http'),'error':x.get('error'),'canonical':x.get('canonical'),'h1_count':x.get('h1_count'),'form_ok':x.get('form_ok'),'faq_count':x.get('faq_count'),'overflow':x.get('overflow_widths'),'broken_images':x.get('broken_images'),'placeholders':x.get('placeholders')} for x in qa['pages'] if not x['valid']]
qa['status']='success' if all(x['valid'] for x in qa['pages']) and not qa['duplicate_canonicals'] and not qa['duplicate_titles'] and not errors and not request_failures else 'failed'
(out/'final-53-page-acceptance.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'status':qa['status'],'target_pages':len(qa['pages']),'service_pages':sum(x['kind']=='service' for x in qa['pages']),'category_pages':sum(x['kind']=='category' for x in qa['pages']),'catalogue_pages':sum(x['kind']=='index' for x in qa['pages']),'invalid_count':len(qa['invalid_pages']),'invalid_pages':qa['invalid_pages'][:30],'duplicate_canonicals':qa['duplicate_canonicals'],'duplicate_titles':qa['duplicate_titles'],'browser_errors':errors,'same_site_request_failures':request_failures},ensure_ascii=False,indent=2))
if qa['status']!='success':raise RuntimeError('Final 53-page acceptance failed; see final-53-page-acceptance.json')