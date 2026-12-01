import os, sys, re, json
from pathlib import Path
sys.path.insert(0, os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
c = SiteFilesApiClient.from_environment()

targets = [
    "pages/home.php",
    "includes/header.php",
    "includes/footer.php",
    "includes/page-hero.php",
    "pages/our-works.php",
    "nashi-raboty/index.php",
    "assets/css/our-works.css",
    "assets/js/our-works.js",
]
out = {}
for path in targets:
    try:
        raw = c.read_bytes(path)
        text = raw.decode("utf-8-sig", errors="replace")
        lines = text.splitlines()
        keywords = ("отзыв", "review", "testimonial", "наши работы", "page-hero", "nav", "dropdown", "submenu")
        matches = [i for i, line in enumerate(lines) if any(k in line.lower() for k in keywords)]
        ranges = []
        for i in matches:
            start, end = max(0, i-12), min(len(lines), i+28)
            if ranges and start <= ranges[-1][1] + 3:
                ranges[-1] = (ranges[-1][0], max(ranges[-1][1], end))
            else:
                ranges.append((start,end))
        excerpts = []
        for start,end in ranges[:12]:
            excerpts.append({"lines": [start+1,end], "text": "\n".join(f"{n+1}: {lines[n]}" for n in range(start,end))})
        out[path] = {"bytes": len(raw), "line_count": len(lines), "match_count": len(matches), "excerpts": excerpts}
    except Exception as e:
        out[path] = {"error": type(e).__name__ + ": " + str(e)}
print(json.dumps(out, ensure_ascii=False, indent=2))
