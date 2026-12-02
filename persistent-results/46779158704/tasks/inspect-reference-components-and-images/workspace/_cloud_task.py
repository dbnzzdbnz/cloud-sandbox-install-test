import os,sys,json,shutil,re,hashlib
from pathlib import Path
from io import BytesIO
subprocess_module=__import__('subprocess')
subprocess_module.run([sys.executable,'-m','pip','install','--disable-pip-version-check','pillow'],check=True,capture_output=True,text=True)
from PIL import Image,ImageDraw,ImageFont
from playwright.sync_api import sync_playwright
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
c=SiteFilesApiClient.from_environment()
root=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); root.mkdir(parents=True,exist_ok=True)
report={}
# Read page source and extract form markup/CSS/component selectors.
src=c.read_bytes("pages/service-zalivka-fundamentov.php").decode("utf-8-sig",errors="replace")
lines=src.splitlines()
matches=[i for i,l in enumerate(lines) if any(s in l for s in ["sf-order-form-v2","<form","data-sf-open","sf-section","id=\"sf-","pageStylesheet"])]
ranges=[]
for i in matches:
    a=max(0,i-10); b=min(len(lines),i+32)
    if ranges and a<=ranges[-1][1]+3:ranges[-1]=(ranges[-1][0],max(ranges[-1][1],b))
    else:ranges.append((a,b))
form_extract="\n\n".join("\n".join(f"{j+1}: {lines[j]}" for j in range(a,b)) for a,b in ranges[:12])
(root/"reference-form-and-sections.txt").write_text(form_extract,encoding="utf-8")
css=c.read_bytes("assets/css/service-zalivka-fundamentov.css")
(root/"reference-page.css").write_bytes(css)
report["reference"]={"page_bytes":len(src.encode()),"line_count":len(lines),"css_bytes":len(css),"matches":[lines[i][:220] for i in matches[:60]],"form_excerpt_bytes":len(form_extract)}

# Head metadata/canonical conventions.
head=c.read_bytes("includes/head.php").decode("utf-8-sig",errors="replace")
(root/"head-start.txt").write_text("\n".join(head.splitlines()[:80]),encoding="utf-8")
report["head_meta_excerpt"]="\n".join(head.splitlines()[:25])

# Create a labeled contact sheet from the already deployed 285 portfolio images.
thumb_dir=root/"portfolio-contact-sheet"
thumb_dir.mkdir(exist_ok=True)
images=[]
missing=[]
for n in range(1,286):
    rel=f"assets/images/portfolio/our-works/thumbs/photo-{n:03d}.webp"
    try:
        raw=c.read_bytes(rel)
        im=Image.open(BytesIO(raw)).convert("RGB")
        im.thumbnail((74,86))
        images.append((n,im))
    except Exception as e:
        missing.append({"n":n,"error":type(e).__name__})
cols=15; cell_w=86; cell_h=112
rows=(len(images)+cols-1)//cols
sheet=Image.new("RGB",(cols*cell_w,rows*cell_h),(248,247,239))
draw=ImageDraw.Draw(sheet)
for i,(n,im) in enumerate(images):
    x=(i%cols)*cell_w+(cell_w-im.width)//2
    y=(i//cols)*cell_h+4
    sheet.paste(im,(x,y))
    draw.text(((i%cols)*cell_w+32,(i//cols)*cell_h+91),f"{n:03d}",fill=(38,70,25))
sheet.save(root/"portfolio-contact-sheet.jpg",quality=88)
report["portfolio_contact_sheet"]={"loaded":len(images),"missing":missing,"path":"portfolio-contact-sheet.jpg"}

# Additional existing image files.
additional=["assets/images/services/service-roof.png","assets/images/services/service-foundation.png",
"assets/images/services/servis-roof.png","assets/images/works/works-01.webp","assets/images/works/works-02.jpg",
"assets/images/works/works-03.jpg","assets/images/works/works-04.jpg","assets/images/works/works-05.jpg",
"assets/images/works/works-06.jpg","assets/images/works/works-07.jpg","assets/images/works/works-08.jpg",
"assets/images/works/works-09.jpg","assets/images/works/works-10.png","assets/images/works/works-11.jpg",
"assets/images/works/works-12.jpg","assets/images/works/works-13.jpg","assets/images/works/works-14.jpg",
"assets/images/works/works-15.jpg","assets/images/works/works-16.jpg","assets/images/works/works-17.jpg",
"assets/images/works/works-18.png","assets/images/works/works-19.jpg","assets/images/works/works-20.jpg"]
contact=Image.new("RGB",(4*260,6*220),(248,247,239)); d=ImageDraw.Draw(contact)
loaded=[]
for rel in additional:
    try:
        raw=c.read_bytes(rel); im=Image.open(BytesIO(raw)).convert("RGB")
        im.thumbnail((246,182))
        i=len(loaded); loaded.append(rel)
        x=(i%4)*260+(260-im.width)//2; y=(i//4)*220+4
        contact.paste(im,(x,y)); d.text(((i%4)*260+5,(i//4)*220+190),Path(rel).name[:38],fill=(30,55,18))
    except Exception as e:
        loaded.append(rel+" [MISSING]")
contact.save(root/"existing-roof-and-works-contact-sheet.jpg",quality=88)
report["additional_image_paths"]=loaded

# Current placeholder route via browser.
chrome=shutil.which("chrome") or shutil.which("chrome.exe")
if not chrome:
    for x in [r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]:
        if Path(x).exists():chrome=x;break
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path=chrome)
    page=browser.new_page(viewport={"width":1440,"height":1200})
    resp=page.goto("https://servis-remstroi.ru/uslugi/krovelnye-raboty/remont-protechek/",wait_until="networkidle",timeout=60000)
    report["current_target"]={"http":resp.status if resp else None,"title":page.title(),"h1":page.locator("h1").all_text_contents(),"text":page.locator("body").inner_text()[:10000],"stylesheets":page.locator('link[rel="stylesheet"]').evaluate_all("(xs)=>xs.map(x=>x.href)")}
    page.screenshot(path=str(root/"current-target-placeholder.png"),full_page=True)
    browser.close()
(root/"design-source-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps({"reference":report["reference"],"portfolio":report["portfolio_contact_sheet"],"additional_images":report["additional_image_paths"],"target":report["current_target"]},ensure_ascii=False,indent=2))
