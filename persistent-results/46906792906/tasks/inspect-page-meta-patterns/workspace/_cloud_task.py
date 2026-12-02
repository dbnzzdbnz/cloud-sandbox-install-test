from __future__ import annotations
import os,sys,re,json
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
targets=["includes/head.php","pages/services-index-rich.php","pages/service-obshivka-saydingom.php","pages/video-testimonials.php","includes/reviews-content.php","assets/css/reviews.css","includes/bootstrap.php"]
out={}
for path in targets:
    try:
        text=api.read_bytes(path).decode("utf-8-sig",errors="replace")
        lines=text.splitlines()
        patterns=["canonical","pageCanonical","pageStylesheet","pageCss","stylesheet","reviews.css","video-testimonials.css","</head>","<head"]
        matches=[]
        for i,line in enumerate(lines):
            if any(p.lower() in line.lower() for p in patterns):
                a=max(0,i-2); b=min(len(lines),i+4)
                matches.append({"line":i+1,"text":"\n".join(f"{j+1}: {lines[j]}" for j in range(a,b))})
        out[path]={"bytes":len(text.encode("utf-8")),"line_count":len(lines),"matches":matches[:80],"start":"\n".join(lines[:45]) if path in ["pages/services-index-rich.php","pages/service-obshivka-saydingom.php","pages/video-testimonials.php","includes/bootstrap.php"] else None}
    except Exception as e:
        out[path]={"error":type(e).__name__+": "+str(e)}
(art:=__import__("pathlib").Path(os.environ["CLOUD_TASK_ARTIFACTS"])).mkdir(parents=True,exist_ok=True)
(art/"contact-review-template-inspection.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(out,ensure_ascii=False,indent=2))
