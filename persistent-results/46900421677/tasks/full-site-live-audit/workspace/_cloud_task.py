import os,sys,re,json,hashlib,collections
from pathlib import Path
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
from playwright.sync_api import sync_playwright
api=SiteFilesApiClient.from_environment()
out=Path(os.environ['CLOUD_TASK_ARTIFACTS']); out.mkdir(parents=True,exist_ok=True)
catalog_raw=api.read_bytes('includes/service-catalog.php')
catalog=catalog_raw.decode('utf-8-sig')
categories=[]; current=None
for line in catalog.splitlines():
 m=re.match(r"^\s{8}'slug'\s*=>\s*'([^']+)'",line)
 if m:
  current={'slug':m.group(1),'services':[]}; categories.append(current); continue
 m=re.match(r"^\s{12}\['slug'\s*=>\s*'([^']+)'",line)
 if m and current is not None: current['services'].append(m.group(1))
if len(categories)!=6 or sum(len(c['services']) for c in categories)!=47: raise RuntimeError('Unexpected current catalogue shape: '+str([(c['slug'],len(c['services'])) for c in categories]))
base='https://servis-remstroi.ru'
routes=[{'kind':'service','category':c['slug'],'slug':s,'url':base+'/uslugi/'+c['slug']+'/'+s+'/'} for c in categories for s in c['services']]
routes += [{'kind':'category','category':c['slug'],'url':base+'/uslugi/'+c['slug']+'/'} for c in categories]
routes += [{'kind':'index','url':base+'/uslugi/'}]
qa={'status':'running','total_routes':len(routes),'catalogue_service_routes':len([r for r in routes if r['kind']=='service']),'categories':[],'pages':[],'viewport_widths':[1440,1024,768,390,360],'browser_errors':[],'request_failures':[]}
errors=[]; failed=[]; canonical_seen={}; title_seen={}
with sync_playwright() as p:
 browser=p.chromium.launch(channel='chrome',headless=True)
 page=browser.new_page(viewport={'width':1440,'height':1000},device_scale_factor=1)
 page.set_default_timeout(12000)
 page.on('pageerror',lambda e: errors.append(str(e)))
 page.on('console',lambda m: errors.append('console.error: '+m.text) if m.type=='error' else None)
 page.on('requestfailed',lambda req: qa['request_failures'].append({'url':req.url,'failure':req.failure}) if 'servis-remstroi.ru' in req.url else None)
 for ix,r in enumerate(routes):
  item=dict(r)
  try:
   response=page.goto(r['url'],wait_until='domcontentloaded',timeout=25000)
   item['http']=response.status if response else None
   page.wait_for_load_state('networkidle',timeout=3000)
   item['title']=page.title().strip()
   item['description']=page.locator('meta[name=description]').get_attribute('content') or ''
   item['canonical']=page.locator('link[rel=canonical]').get_attribute('href')
   item['h1_count']=page.locator('h1').count()
   item['h1']=page.locator('h1').first.inner_text().strip() if item['h1_count'] else ''
   item['lang']=page.locator('html').get_attribute('lang')
   item['body_chars']=len(page.locator('body').inner_text())
   body=page.locator('body').inner_text().lower()
   markers=['описание услуги будет добавлено','будет добавлено на следующем этапе','страница готовится к наполнению','подробные описания добавим следующим этапом','будет наполнена материалами на следующем этапе']
   item['placeholder_markers']=[m for m in markers if m in body]
   item['images']=page.locator('main img').evaluate_all('(xs)=>xs.map(x=>({src:x.currentSrc||x.src,complete:x.complete,naturalWidth:x.naturalWidth}))')
   item['broken_images']=[im for im in item['images'] if not im['complete'] or im['naturalWidth']<=0]
   item['internal_links']=page.locator('main a[href^="/"]').count()
   item['viewports']=[]
   for width in qa['viewport_widths']:
    page.set_viewport_size({'width':width,'height':900})
    dims=page.evaluate('() => ({viewport:document.documentElement.clientWidth,document:document.documentElement.scrollWidth,body:document.body.scrollWidth})')
    item['viewports'].append({'width':width,**dims})
   page.set_viewport_size({'width':1440,'height':1000})
   item['overflow_widths']=[v['width'] for v in item['viewports'] if v['document']>v['viewport'] or v['body']>v['viewport']]
   item['faq_count']=page.locator('main details').count()
   item['forms']=[]
   for f in page.locator('form').all():
    fdata={'action':f.get_attribute('action'),'method':f.get_attribute('method'),'category':None,'slug':None,'type':None,'consent':False,'privacy':False,'honeypot':False}
    for field in ['service_category','service_slug','form_type']:
     loc=f.locator('[name="'+field+'"]')
     if loc.count():
      try: fdata[{'service_category':'category','service_slug':'slug','form_type':'type'}[field]]=loc.first.input_value()
      except Exception: fdata[{'service_category':'category','service_slug':'slug','form_type':'type'}[field]]=loc.first.get_attribute('value')
    fdata['consent']=f.locator('input[type=checkbox][required]').count()>0
    fdata['privacy']=f.locator('a[href="/privacy/"]').count()>0
    fdata['honeypot']=f.locator('input[name*=website],input[name*=company],input[tabindex="-1"]').count()>0
    item['forms'].append(fdata)
   if item['canonical']:
    canonical_seen.setdefault(item['canonical'],[]).append(r['url'])
   title_seen.setdefault(item['title'],[]).append(r['url'])
   expected_ok=(item['http']==200 and item['h1_count']==1 and item['title'] and item['description'] and item['canonical']==r['url'] and item['lang']=='ru' and item['body_chars']>800 and not item['placeholder_markers'] and not item['broken_images'] and not item['overflow_widths'])
   if r['kind']=='service':
    matched=[f for f in item['forms'] if f['slug']==r['slug'] and f['category']==r['category']]
    item['form_ok']=len(matched)==1 and matched[0]['action']=='/submit-application.php' and matched[0]['method'].lower()=='post' and matched[0]['type']=='service' and matched[0]['consent'] and matched[0]['privacy'] and matched[0]['honeypot']
    expected_ok=expected_ok and item['form_ok']
   elif r['kind']=='category':
    item['service_card_count']=page.locator('main .sdr-service-card').count()
    expected_cards=next(len(c['services']) for c in categories if c['slug']==r['category'])
    item['category_card_count_ok']=item['service_card_count']==expected_cards
    item['faq_count_ok']=item['faq_count']==5
    expected_ok=expected_ok and item['category_card_count_ok'] and item['faq_count_ok']
   else:
    item['category_card_count']=page.locator('main .sdi-card').count()
    item['catalogue_count_ok']=item['category_card_count']==6 and page.locator('main .sdi-count strong').inner_text().strip()=='47'
    expected_ok=expected_ok and item['catalogue_count_ok']
   item['valid']=bool(expected_ok)
  except Exception as e:
   item['valid']=False; item['error']=str(e)[:800]
  qa['pages'].append(item)
  if not item['valid']: failed.append({'url':r['url'],'kind':r['kind'],'status':item.get('http'),'error':item.get('error'),'overflow':item.get('overflow_widths'),'placeholder':item.get('placeholder_markers'),'form_ok':item.get('form_ok'),'h1_count':item.get('h1_count'),'canonical':item.get('canonical')})
 browser.close()
qa['duplicate_canonicals']={k:v for k,v in canonical_seen.items() if len(v)>1}
qa['duplicate_titles']={k:v for k,v in title_seen.items() if k and len(v)>1}
qa['browser_errors']=errors
qa['same_site_request_failures']=qa['request_failures'][:100]
qa['invalid_pages']=failed
qa['status']='success' if len(qa['pages'])==len(routes) and all(x['valid'] for x in qa['pages']) and not qa['duplicate_canonicals'] and not qa['duplicate_titles'] and not errors else 'failed'
(out/'full-site-audit.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'status':qa['status'],'total_routes':len(routes),'services':qa['catalogue_service_routes'],'categories':6,'index':1,'invalid_count':len(failed),'invalid_pages':failed[:40],'duplicate_canonicals':qa['duplicate_canonicals'],'duplicate_titles':qa['duplicate_titles'],'browser_errors':errors,'same_site_request_failures':qa['request_failures'][:20]},ensure_ascii=False,indent=2))
if qa['status']!='success': raise RuntimeError('Full-site acceptance audit found one or more issues; see full-site-audit.json')