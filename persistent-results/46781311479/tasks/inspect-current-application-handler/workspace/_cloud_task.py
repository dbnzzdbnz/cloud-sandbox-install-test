import os,sys,json
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
c=SiteFilesApiClient.from_environment()
raw=c.read_bytes("submit-application.php")
s=raw.decode("utf-8-sig")
lines=s.splitlines()
matches=[]
for i,l in enumerate(lines):
    if any(t in l for t in ["formType","form_type","foundationOptions","requestTitle","typeLabel"]):
        matches.append({"line":i+1,"text":l,"context":"\n".join(f"{j+1}: {lines[j]}" for j in range(max(0,i-3),min(len(lines),i+6)))})
print(json.dumps({"bytes":len(raw),"sha256":__import__("hashlib").sha256(raw).hexdigest(),"line_count":len(lines),"matches":matches},ensure_ascii=False,indent=2))
