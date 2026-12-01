import os,sys,json
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
c=SiteFilesApiClient.from_environment()
out={}
ranges={"includes/after-footer.php":[(1,150)],"includes/head.php":[(510,790),(1160,1360),(3500,3860)],"pages/home.php":[(387,661)]}
for p,rr in ranges.items():
 l=c.read_bytes(p).decode("utf-8-sig",errors="replace").splitlines()
 out[p]=[]
 for a,b in rr:
  out[p].append({"range":[a,min(b,len(l))],"text":"\n".join(f"{i}: {l[i-1]}" for i in range(a,min(b,len(l))+1))})
print(json.dumps(out,ensure_ascii=False,indent=2))
