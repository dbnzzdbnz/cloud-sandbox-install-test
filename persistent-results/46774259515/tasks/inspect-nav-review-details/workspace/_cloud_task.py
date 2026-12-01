import os,sys,re,json,shutil
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
c=SiteFilesApiClient.from_environment()
out={}
for p in ["includes/head.php","includes/after-footer.php","includes/header.php","includes/footer.php","pages/home.php"]:
 raw=c.read_bytes(p); lines=raw.decode("utf-8-sig",errors="replace").splitlines()
 terms=("nav-services","mega-menu","mobile-menu-toggle","primary-nav","nav a","review-card","reviews-modal-card","review-service-slide","data-reviews-open")
 found=[i for i,l in enumerate(lines) if any(t in l.lower() for t in terms)]
 ranges=[]
 for i in found:
  a=max(0,i-3); b=min(len(lines),i+9)
  if ranges and a<=ranges[-1][1]+2:ranges[-1]=(ranges[-1][0],max(ranges[-1][1],b))
  else:ranges.append((a,b))
 snippets=[]
 for a,b in ranges[:40]:
  snippets.append({"start":a+1,"end":b,"text":"\n".join(f"{j+1}: {lines[j]}" for j in range(a,b))})
 out[p]={"bytes":len(raw),"line_count":len(lines),"snippets":snippets}
print(json.dumps(out,ensure_ascii=False,indent=2))
