from pathlib import Path
import io, json, os, sys, tempfile, urllib.error
helpers=Path(os.environ["CLOUD_SANDBOX_HELPERS"]).resolve()
sys.path.insert(0,str(helpers))
import control_worker as cw
real_github_request=cw.github_request
with tempfile.TemporaryDirectory(prefix="cloud-sandbox-control-unit-") as temp:
    root=Path(temp).resolve()
    controls=root/"controls"; controls.mkdir()
    cw.PROJECT_ROOT=root; cw.CONTROLS_ROOT=controls.resolve()
    def make_file(name,payload):
        p=controls/name; p.write_text(json.dumps(payload),encoding="utf-8")
        return cw.checked_path("controls/"+name)
    checks={}; calls=[]
    def patch(responses):
        calls.clear(); seq=list(responses)
        def fake(method,url,token):
            calls.append((method,url,token))
            value=seq.pop(0)
            if isinstance(value,Exception): raise value
            return value
        cw.github_request=fake
    path=make_file("self.json",{"version":1,"action":"cancel","run_id":222})
    patch([])
    try: cw.process_control(path,"fake-token","owner/repo","222")
    except ValueError as e: checks["self_cancel_rejected"]="cannot cancel itself" in str(e)
    else: raise AssertionError("Self-cancel was not rejected.")
    assert not calls
    path=make_file("foreign.json",{"version":1,"action":"cancel","run_id":123})
    patch([(200,{"path":".github/workflows/other.yml","status":"in_progress"})])
    try: cw.process_control(path,"fake-token","owner/repo","999")
    except ValueError as e: checks["foreign_workflow_rejected"]="not the sandbox dispatch workflow" in str(e)
    else: raise AssertionError("Foreign workflow was not rejected.")
    assert len(calls)==1 and calls[0][0]=="GET"
    path=make_file("completed.json",{"version":1,"action":"cancel","run_id":124,"reason":"done"})
    patch([(200,{"path":cw.EXPECTED_WORKFLOW,"status":"completed","conclusion":"success"})])
    result=cw.process_control(path,"fake-token","owner/repo","999")
    checks["completed_run_no_cancel"]=result["result"]=="already_completed" and len(calls)==1
    path=make_file("queued.json",{"version":1,"action":"cancel","run_id":125,"reason":"R"*700})
    patch([(200,{"path":cw.EXPECTED_WORKFLOW,"status":"queued"}),(202,{"message":"Accepted"})])
    result=cw.process_control(path,"fake-token","owner/repo","999")
    checks["queued_cancel_accepted"]=result["result"]=="cancel_requested" and result["http_status"]==202
    checks["reason_limited_to_500"]=len(result["reason"])==500
    checks["api_call_sequence"]=len(calls)==2 and calls[0][0]=="GET" and calls[1][0]=="POST" and calls[1][1].endswith("/actions/runs/125/cancel")
    for index,payload in enumerate([
        {"version":2,"action":"cancel","run_id":1},
        {"version":1,"action":"delete","run_id":1},
        {"version":1,"action":"cancel","run_id":True},
        {"version":1,"action":"cancel","run_id":"-5"},
        {"version":1,"action":"cancel","run_id":"1;2"}
    ]):
        path=make_file("invalid-"+str(index)+".json",payload); patch([])
        try: cw.process_control(path,"fake-token","owner/repo","999")
        except ValueError: pass
        else: raise AssertionError("Invalid control payload accepted: "+repr(payload))
        assert not calls
    checks["invalid_payload_cases_rejected"]=5
    path_errors=0
    for value in ("../outside.json","controls/../outside.json","controls/not-json.txt","/controls/x.json"):
        try: cw.checked_path(value)
        except (ValueError,FileNotFoundError): path_errors+=1
        else: raise AssertionError("Unsafe path accepted: "+value)
    huge=controls/"huge.json"; huge.write_bytes(b" "* (64*1024+1))
    try: cw.checked_path("controls/huge.json")
    except ValueError: path_errors+=1
    else: raise AssertionError("Oversized control file accepted.")
    checks["unsafe_and_oversized_paths_rejected"]=path_errors==5
    cw.github_request=real_github_request
    class FakeResponse:
        status=202
        def __enter__(self): return self
        def __exit__(self,*args): return False
        def read(self): return b'{"ok":true}'
    original_urlopen=cw.urllib.request.urlopen; seen={}
    def success_urlopen(request,timeout=0):
        seen["authorization"]=request.get_header("Authorization")
        seen["api_version"]=request.get_header("X-github-api-version")
        seen["timeout"]=timeout
        return FakeResponse()
    cw.urllib.request.urlopen=success_urlopen
    try:
        status,body=cw.github_request("POST","https://api.github.com/test","never-log-token")
        checks["http_client_headers_and_json"]=status==202 and body.get("ok") is True and seen.get("authorization")=="Bearer never-log-token" and seen.get("api_version")==cw.API_VERSION
    finally:
        cw.urllib.request.urlopen=original_urlopen
    def forbidden_urlopen(request,timeout=0):
        raise urllib.error.HTTPError(request.full_url,403,"Forbidden",{},io.BytesIO(b'{"message":"Forbidden"}'))
    cw.urllib.request.urlopen=forbidden_urlopen
    try:
        try: cw.github_request("POST","https://api.github.com/test","never-log-token")
        except RuntimeError as e: checks["http_error_converted_without_token"]="HTTP 403" in str(e) and "never-log-token" not in str(e)
        else: raise AssertionError("GitHub 403 was not raised.")
    finally: cw.urllib.request.urlopen=original_urlopen
    report={"status":"success" if all(v is True or (isinstance(v,int) and not isinstance(v,bool)) for v in checks.values()) else "failed",
            "checks":checks,"actual_github_api_called":False,"actual_workflow_cancelled":False}
    Path(os.environ["CLOUD_TASK_ARTIFACTS"],"control-worker-unit-tests.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print("CONTROL_WORKER_UNIT_REPORT="+json.dumps(report,ensure_ascii=False))
    if report["status"]!="success": raise SystemExit(1)
    print("CONTROL_WORKER_UNIT_TESTS=SUCCESS")
