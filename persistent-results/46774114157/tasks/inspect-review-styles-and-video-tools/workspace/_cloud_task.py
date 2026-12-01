import os, sys, re, json, shutil
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
c=SiteFilesApiClient.from_environment()
targets=["includes/header.php","includes/head.php","pages/home.php","index.php","nashi-raboty/index.php","assets/css/our-works.css","assets/js/our-works.js"]
out={}
for p in targets:
    try:
        raw=c.read_bytes(p); txt=raw.decode("utf-8-sig",errors="replace"); ls=txt.splitlines()
        if p=="includes/header.php":
            out[p]={"lines":"\n".join(f"{i+1}: {ls[i]}" for i in range(0,min(190,len(ls))))}
        elif p=="pages/home.php":
            keywords=("reviews-panel","review-card","reviews-modal","review-carousel","reviews-cta","<style","</style>","stylesheet")
            matches=[i for i,l in enumerate(ls) if any(k in l.lower() for k in keywords)]
            excerpts=[]
            for i in matches:
                a=max(0,i-5); b=min(len(ls),i+14)
                excerpts.append({"line":i+1,"text":"\n".join(f"{j+1}: {ls[j]}" for j in range(a,b))})
            out[p]={"bytes":len(raw),"line_count":len(ls),"style_or_review_matches":excerpts[:40]}
        elif p=="includes/head.php":
            out[p]={"bytes":len(raw),"lines":"\n".join(f"{i+1}: {ls[i]}" for i in range(min(140,len(ls))))}
        else:
            out[p]={"bytes":len(raw),"text":txt[:5000]}
    except Exception as e: out[p]={"error":type(e).__name__+": "+str(e)}
out["tools"]={"ffmpeg":shutil.which("ffmpeg"),"ffprobe":shutil.which("ffprobe")}
print(json.dumps(out,ensure_ascii=False,indent=2))
