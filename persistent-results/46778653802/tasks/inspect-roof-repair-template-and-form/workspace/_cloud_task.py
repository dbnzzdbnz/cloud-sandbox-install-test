import os,sys,json
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
c=SiteFilesApiClient.from_environment()
root=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); root.mkdir(parents=True,exist_ok=True)
paths=[
"includes/service-catalog.php",
"includes/bootstrap.php",
"includes/page-hero.php",
"includes/after-footer.php",
"pages/service-placeholder.php",
"pages/service-zalivka-fundamentov.php",
"uslugi/krovelnye-raboty/remont-protechek/index.php",
"uslugi/krovelnye-raboty/index.php",
"submit-application.php",
]
out={}
for path in paths:
    try:
        raw=c.read_bytes(path)
        target=root/(path.replace("/","__")+".txt")
        target.write_bytes(raw)
        txt=raw.decode("utf-8-sig",errors="replace")
        out[path]={"bytes":len(raw),"lines":len(txt.splitlines()),"sha256":__import__("hashlib").sha256(raw).hexdigest(),"excerpt":txt[:18000]}
    except Exception as e: out[path]={"error":type(e).__name__+": "+str(e)}

# Extract CSS files used by the reference page and target page by inspecting rendered links.
chrome_path=__import__("shutil").which("chrome") or __import__("shutil").which("chrome.exe")
if not chrome_path:
    for x in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if Path(x).exists():chrome_path=x;break
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome_path)
    for name,url in [
        ("reference","https://servis-remstroi.ru/uslugi/fundamentnye-raboty/zalivka-fundamentov/"),
        ("target","https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/")
    ]:
        page=browser.new_page(viewport={"width":1440,"height":1200})
        r=page.goto(url,wait_until="networkidle",timeout=60000)
        page.wait_for_timeout(500)
        out[name+"_live"]={
            "http":r.status if r else None,"title":page.title(),
            "meta":page.locator('meta[name="description"]').get_attribute("content"),
            "canonical":page.locator('link[rel="canonical"]').get_attribute("href"),
            "h1":page.locator("h1").all_text_contents(),
            "h2":page.locator("h2").all_text_contents(),
            "text":page.locator("body").inner_text()[:25000],
            "css":page.locator('link[rel="stylesheet"]').evaluate_all("(xs)=>xs.map(x=>x.getAttribute('href'))"),
            "images":page.locator("main img").evaluate_all("(xs)=>xs.map(x=>({src:x.getAttribute('src'),alt:x.alt,width:x.naturalWidth,height:x.naturalHeight}))")
        }
        page.screenshot(path=str(root/(name+"-page.png")),full_page=True)
        page.close()
    browser.close()

(root/"source-inspection.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps({k:({x:y for x,y in v.items() if x!="excerpt" and x!="text"} if isinstance(v,dict) else v) for k,v in out.items()},ensure_ascii=False,indent=2))
