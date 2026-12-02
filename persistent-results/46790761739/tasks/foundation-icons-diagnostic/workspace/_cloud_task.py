from pathlib import Path
import os, sys, json, hashlib
sys.path.insert(0, os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
from playwright.sync_api import sync_playwright
api = SiteFilesApiClient.from_environment()
out = Path(os.environ['CLOUD_TASK_ARTIFACTS']); out.mkdir(parents=True, exist_ok=True)
slugs = ['lentochnye-fundamenty','monolitnye-osnovaniya','remont-staryh-fundamentov','usilenie-i-ukreplenie','gidroizolyatsiya-fundamenta','uteplenie-tsokolya','otmostka-vokrug-doma']
files = ['assets/css/service-zalivka-fundamentov.css','uslugi/fundamentnye-raboty/foundation-service-template.php','uslugi/fundamentnye-raboty/foundation-services-data.php']
source_report = {}
for path in files:
  data = api.read_bytes(path)
  source_report[path] = {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
  (out / (Path(path).name + '.txt')).write_bytes(data)
css = api.read_bytes(files[0]).decode('utf-8-sig',errors='replace')
(out/'svg-css-rules.txt').write_text('\n'.join(line for line in css.splitlines() if 'svg' in line.lower() or '.sf-icon' in line.lower() or 'icon' in line.lower()),encoding='utf-8')
results = []
with sync_playwright() as p:
  browser = p.chromium.launch(channel='chrome', headless=True)
  try:
    for width,height,label in [(1440,1000,'desktop'),(768,1024,'tablet'),(390,844,'mobile')]:
      context = browser.new_context(viewport={'width':width,'height':height}, device_scale_factor=1)
      for slug in slugs:
        page = context.new_page()
        errs = []
        page.on('pageerror', lambda e, arr=errs: arr.append(str(e)))
        url = 'https://servis-remstroi.ru/uslugi/fundamentnye-raboty/' + slug + '/'
        response = page.goto(url, wait_until='networkidle', timeout=90000)
        page.wait_for_selector('main.sf-page',timeout=20000)
        data = page.evaluate('''() => {
          const sel = ['.sf-intro-card','.sf-intro-card-top','.sf-intro-mark','.sf-icon','.sf-icon svg','.sf-benefit-card','.sf-type-card','.sf-stage-mark','.sf-quality-item>span','.sf-estimate-card-icon','.sf-faq-contact'];
          const inspect = (el) => { const r=el.getBoundingClientRect(), c=getComputedStyle(el); return {tag:el.tagName,cls:typeof el.className==='string'?el.className:'',width:+r.width.toFixed(2),height:+r.height.toFixed(2),cssWidth:c.width,cssHeight:c.height,fontSize:c.fontSize,display:c.display,position:c.position,overflow:c.overflow,svgCount:el.querySelectorAll('svg').length}; };
          const buckets={}; for(const s of sel){buckets[s]=Array.from(document.querySelectorAll(s)).slice(0,12).map(inspect)};
          buckets.allSvg=Array.from(document.querySelectorAll('main.sf-page svg')).slice(0,80).map(el=>{const v=inspect(el), p=el.parentElement; v.parent=inspect(p); v.viewBox=el.getAttribute('viewBox'); v.inlineStyle=el.getAttribute('style'); return v;});
          return {title:document.title,h1:Array.from(document.querySelectorAll('h1')).map(x=>x.innerText.trim()),viewport:innerWidth,scrollWidth:document.documentElement.scrollWidth,buckets, cssSheets:Array.from(document.styleSheets).map(s=>s.href).filter(Boolean)};
        }''')
        if slug == 'lentochnye-fundamenty':
          page.screenshot(path=str(out / ('foundation-icons-' + label + '.png')),full_page=True)
        results.append({'slug':slug,'viewport':label,'http':response.status if response else None,'visual':data,'js_errors':errs})
        page.close()
      context.close()
    browser.close()
  finally:
    pass
(out/'foundation-icon-diagnostics.json').write_text(json.dumps({'files':source_report,'pages':results},ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'files':source_report,'pages':[{ 'slug':x['slug'],'viewport':x['viewport'],'http':x['http'],'scrollWidth':x['visual']['scrollWidth'],'svgCount':len(x['visual']['buckets']['allSvg']),'iconFirst':x['visual']['buckets']['.sf-icon svg'][:2],'jsErrors':x['js_errors']} for x in results]},ensure_ascii=False,indent=2))