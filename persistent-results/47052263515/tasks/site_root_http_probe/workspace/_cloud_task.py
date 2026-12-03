import json, os, socket, urllib.request, urllib.error
from pathlib import Path
host = "3.mebelshop-24.ru"
report = {"host":host,"dns_resolved":False,"http_status":None,"final_host":None,
          "server_header_present":False,"site_handler_called":False}
try:
    addresses = sorted({entry[4][0] for entry in socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)})
    report["dns_resolved"] = bool(addresses)
    report["resolved_addresses"] = addresses
    request = urllib.request.Request("https://" + host + "/", headers={"User-Agent":"CloudSandbox-ReadOnly-Diagnostic/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            report["http_status"] = response.status
            report["final_host"] = urllib.request.urlparse(response.geturl()).hostname if hasattr(urllib.request,"urlparse") else host
            report["server_header_present"] = bool(response.headers.get("Server"))
            response.read(2048)
    except urllib.error.HTTPError as error:
        report["http_status"] = error.code
        report["final_host"] = host
except Exception as error:
    report["network_error_type"] = type(error).__name__
    report["network_error"] = str(error)[:350]
Path(os.environ["CLOUD_TASK_ARTIFACTS"],"site-root-http-probe.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print("PASSIVE_SITE_HTTP_PROBE=" + json.dumps(report))
