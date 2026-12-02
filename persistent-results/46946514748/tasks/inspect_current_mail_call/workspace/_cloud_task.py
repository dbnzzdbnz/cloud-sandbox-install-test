import os,sys,json,re,hashlib
from pathlib import Path
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
api=SiteFilesApiClient.from_environment()
p="submit-application.php"
raw=api.read_bytes(p)
s=raw.decode("utf-8-sig","replace")
lines=s.splitlines()
matches=[]
for i,line in enumerate(lines):
 if re.search(r"mail\\s*\\(",line,re.I):
  matches.append({"line":i+1,"context":"\\n".join(f"{n+1}: {lines[n]}" for n in range(max(0,i-5),min(len(lines),i+7)))})
report={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"mail_call_occurrences":len(re.findall(r"\\b@mail\\s*\\(|\\bmail\\s*\\(",s,re.I)),"mail_line_contexts":matches,"line_count":len(lines)}
out=Path(os.environ["CLOUD_TASK_ARTIFACTS"]); out.mkdir(parents=True,exist_ok=True)
(out/"submit_application_mail_context.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
