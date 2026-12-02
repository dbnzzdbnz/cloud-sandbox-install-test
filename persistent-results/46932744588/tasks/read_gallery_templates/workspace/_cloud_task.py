import os,sys,json
from pathlib import Path
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
selected=[
 "pages/home.php","includes/our-works-gallery.php","includes/footer.php",
 "includes/after-footer.php","uslugi/fundamentnye-raboty/foundation-service-template.php",
 "uslugi/krovelnye-raboty/roof-service-template.php","uslugi/naruzhnaya-otdelka/exterior-service-template.php",
 "uslugi/pristroiki-i-dop-raboty/extra-service-template.php",
 "uslugi/remont-i-rekonstrukciya/repair-service-template.php",
 "uslugi/vnutrennyaya-otdelka/interior-service-template.php",
 "works-gallery-sources.json"
]
files={}
for p in selected:
 try: files[p]=api.read_bytes(p).decode("utf-8-sig")
 except Exception as e: files[p]="READ_ERROR: "+type(e).__name__+": "+str(e)
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
(out/"key_templates.json").write_text(json.dumps(files,ensure_ascii=False,indent=2),encoding="utf-8")
for p,s in files.items():
 print("\n========== "+p+" ==========")
 print(s[:16000])
