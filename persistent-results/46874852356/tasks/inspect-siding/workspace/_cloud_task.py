from __future__ import annotations
import json, os, sys, re, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
api = SiteFilesApiClient.from_environment()
out = Path(os.environ['CLOUD_TASK_ARTIFACTS']); out.mkdir(parents=True, exist_ok=True)
target_paths = [
 'uslugi/naruzhnaya-otdelka/obshivka-saydingom/index.php',
 'pages/service-placeholder.php',
 'pages/service-remont-protechek.php',
 'assets/css/service-remont-protechek.css',
 'assets/js/service-remont-protechek.js',
 'includes/head.php',
 'includes/page-hero.php',
 'includes/service-catalog.php',
 'submit-application.php',
 'includes/our-works-gallery.php',
 'includes/after-footer.php',
]
files = {}
for path in target_paths:
    if api.exists(path):
        raw = api.read_bytes(path)
        try: text = raw.decode('utf-8-sig')
        except UnicodeDecodeError: text = '[non-UTF8 file omitted]'
        files[path] = {'size': len(raw), 'sha256': api.hash(path).get('sha256'), 'text': text}
    else: files[path] = {'exists': False}

chrome = shutil.which('chrome') or shutil.which('chrome.exe')
if not chrome:
    for c in [r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe']:
        if Path(c).exists(): chrome = c; break
if not chrome: raise RuntimeError('Chrome not found')
routes = [
 'https://servis-remstroi.ru/uslugi/naruzhnaya-otdelka/obshivka-saydingom/',
 'https://servis-remstroi.ru/uslugi/naruzhnaya-otdelka/',
 'https://servis-remstroi.ru/uslugi/naruzhnaya-otdelka/uteplenie-fasada/',
 'https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/',
 'https://servis-remstroi.ru/nashi-raboty/',
]
browser_report = {}
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, executable_path=chrome)
    for url in routes:
        page = browser.new_page(viewport={'width': 1365, 'height': 1000})
        errors=[]; failed=[]
        page.on('pageerror', lambda e: errors.append(str(e)[:500]))
        page.on('requestfailed', lambda q: failed.append({'url':q.url, 'failure':q.failure}))
        response = page.goto(url, wait_until='domcontentloaded', timeout=60000)
        page.wait_for_timeout(800)
        data = page.evaluate('''() => ({
          title: document.title,
          description: document.querySelector('meta[name=description]')?.content || null,
          canonical: document.querySelector('link[rel=canonical]')?.href || null,
          h1: [...document.querySelectorAll('h1')].map(x=>x.innerText.trim()),
          h2: [...document.querySelectorAll('h2')].map(x=>x.innerText.trim()).slice(0,30),
          body: document.body.innerText.slice(0,16000),
          images: [...document.images].map(x=>({src:x.currentSrc||x.src,alt:x.alt,naturalWidth:x.naturalWidth,naturalHeight:x.naturalHeight,loading:x.loading})).slice(0,100),
          links: [...document.querySelectorAll('a[href]')].map(x=>({text:(x.innerText||x.getAttribute('aria-label')||'').trim(),href:x.href})).filter(x=>x.text||x.href).slice(0,150),
          forms: [...document.forms].map(f=>({action:f.getAttribute('action'),method:f.method, fields:[...f.elements].map(x=>({name:x.name,type:x.type,required:x.required,value:x.type==='hidden'?x.value:undefined}))})),
          widths:{viewport:innerWidth,document:document.documentElement.scrollWidth,body:document.body.scrollWidth}
        })''')
        browser_report[url] = {'http': response.status if response else None, 'data':data, 'page_errors':errors, 'failed_requests':failed}
        if 'obshivka-saydingom' in url: page.screenshot(path=str(out/'siding-before-desktop.png'), full_page=True)
        page.close()
    browser.close()

tree=api.walk_all('assets/images/portfolio/our-works/full',limit=1000,max_depth=2,max_entries=2000,include_hidden=False)
images=[{'path':x.get('path'),'size':x.get('size')} for x in tree if x.get('type')=='file']
report={'status':'success','target':'obshivka-saydingom','files':files,'browser':browser_report,'portfolio_images':images,'credentials_emitted':False,'site_files_modified':False,'database_modified':False}
(out/'siding-inspection.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print('SIdING_INSPECTION=SUCCESS' if report['status']=='success' else 'FAILED')
print(json.dumps({'target_http':browser_report[routes[0]]['http'],'target_h1':browser_report[routes[0]]['data']['h1'],'target_title':browser_report[routes[0]]['data']['title'],'target_body_chars':len(browser_report[routes[0]]['data']['body']),'target_file_size':files[routes[0].split('://')[-1]] if False else files['uslugi/naruzhnaya-otdelka/obshivka-saydingom/index.php'].get('size'),'files_read':len(files),'portfolio_image_count':len(images),'site_files_modified':False,'database_modified':False},ensure_ascii=True))