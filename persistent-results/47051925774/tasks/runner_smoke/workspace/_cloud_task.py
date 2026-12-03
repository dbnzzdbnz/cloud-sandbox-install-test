import os, sys, shutil, subprocess, json
from pathlib import Path
assert sys.platform == "win32", "Expected Windows runner"
chrome_candidates = []
for base in (os.environ.get("ProgramFiles",""), os.environ.get("ProgramFiles(x86)","")):
    if base:
        chrome_candidates.append(Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe")
chrome = next((p for p in chrome_candidates if p.is_file()), None)
assert chrome is not None, "Google Chrome executable not found"
pwsh = shutil.which("pwsh")
assert pwsh, "PowerShell 7 (pwsh) not found"
p = subprocess.run([pwsh,"-NoLogo","-NoProfile","-Command","$PSVersionTable.PSVersion.ToString()"],
                   text=True,capture_output=True,timeout=15)
assert p.returncode == 0 and p.stdout.strip()
import playwright, cryptography
report = {"platform":sys.platform,"python":sys.version.split()[0],
          "chrome_version":None,"powershell":p.stdout.strip(),
          "playwright_import":True,"cryptography_import":True}
try:
    import winreg
except ImportError:
    raise AssertionError("Windows registry module is unavailable")
report["chrome_executable_present"] = True
Path(os.environ["CLOUD_TASK_ARTIFACTS"],"runner-smoke.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print(json.dumps(report,indent=2))
print("RUNNER_SMOKE_TEST=SUCCESS")