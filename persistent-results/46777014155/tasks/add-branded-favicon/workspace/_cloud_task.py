import os,sys,json
from pathlib import Path
from io import BytesIO
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
client=SiteFilesApiClient.from_environment()
import subprocess
subprocess.run([sys.executable,'-m','pip','install','--disable-pip-version-check','pillow'],check=True,capture_output=True,text=True)
from PIL import Image,ImageDraw

artifacts=Path(os.environ["CLOUD_TASK_ARTIFACTS"])
backup=artifacts/"pre-change-backup"/"includes-head.php"
backup.parent.mkdir(parents=True,exist_ok=True)
head_raw=client.read_bytes("includes/head.php")
backup.write_bytes(head_raw)
head=head_raw.decode("utf-8-sig")

# A compact, original favicon in the site's established green, cream and yellow palette.
size=128
im=Image.new("RGBA",(size,size),(0,0,0,0))
d=ImageDraw.Draw(im)
d.rounded_rectangle((4,4,124,124),radius=29,fill=(36,92,18,255))
# Main house silhouette.
d.polygon([(23,60),(64,25),(105,60),(99,67),(99,103),(29,103),(29,67)],fill=(255,249,232,255))
# Yellow roof accents.
d.polygon([(15,61),(64,18),(113,61),(103,70),(64,35),(25,70)],fill=(255,212,0,255))
# Door and windows.
d.rounded_rectangle((53,73,75,103),radius=4,fill=(36,92,18,255))
d.rounded_rectangle((34,69,47,83),radius=3,fill=(120,185,0,255))
d.rounded_rectangle((81,69,94,83),radius=3,fill=(120,185,0,255))
ico=BytesIO()
im.save(ico,format="ICO",sizes=[(16,16),(32,32),(48,48),(64,64)])
icon_bytes=ico.getvalue()
client.write_bytes("favicon.ico",icon_bytes,create_parents=False)

link='<link rel="icon" href="/favicon.ico" sizes="any">'
if link not in head:
    pos=head.lower().rfind("</head>")
    if pos<0: raise RuntimeError("Missing </head> in includes/head.php")
    head=head[:pos]+"\n"+link+"\n"+head[pos:]
    client.write_bytes("includes/head.php",head.encode("utf-8"),create_parents=False)

# Verify the icon has been committed and the shared head links it.
root_names={item.get("name") for item in client.list_dir("",limit=500).get("items",[])}
if "favicon.ico" not in root_names:
    raise RuntimeError("favicon.ico not visible in the site root after write")
if link not in client.read_bytes("includes/head.php").decode("utf-8-sig"):
    raise RuntimeError("The favicon link is missing from includes/head.php")

report={
 "status":"success",
 "favicon_path":"/favicon.ico",
 "favicon_bytes":len(icon_bytes),
 "favicon_format":"ICO (16, 32, 48, 64 pixel variants)",
 "head_linked":True,
 "backup":"pre-change-backup/includes-head.php"
}
(artifacts/"favicon-deployment-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
