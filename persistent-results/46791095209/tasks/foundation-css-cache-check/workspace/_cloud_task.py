from pathlib import Path
import os,sys,json
sys.path.insert(0,os.environ['CLOUD_SANDBOX_HELPERS'])
from site_handler import SiteFilesApiClient
from playwright.sync_api import sync_playwright
api=SiteFilesApiClient.from_environment()
head=api.read_bytes('includes/head.php').decode('utf-8-sig',errors='replace')
Path(os.environ['CLOUD_TASK_ARTIFACTS']).mkdir(parents=True,exist_ok=True)
(Path(os.environ['CLOUD_TASK_ARTIFACTS'])/'head.php.txt').write_text(head,encoding='utf-8')
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',headless=True)
 page=b.new_page(viewport={'width':1440,'height':1000})
 page.goto('https://servis-remstroi.ru/uslugi/fundamentnye-raboty/lentochnye-fundamenty/',wait_until='domcontentloaded',timeout=60000)
 href=page.locator('link[rel=stylesheet][href*="service-zalivka-fundamentov.css"]').get_attribute('href')
 b.close()
print(json.dumps({'stylesheet_href':href,'head_has_filemtime':'filemtime' in head,'head_refs_pageStylesheet':'pageStylesheet' in head,'head_excerpt':'\n'.join(line for line in head.splitlines() if 'pageStylesheet' in line or 'stylesheet' in line.lower() or 'filemtime' in line)},ensure_ascii=False,indent=2))