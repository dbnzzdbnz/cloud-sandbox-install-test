import os,sys,subprocess,tempfile,json
from pathlib import Path
from io import BytesIO
sys.path.insert(0,os.environ["CLOUD_SANDBOX_HELPERS"])
from site_handler import SiteFilesApiClient
c=SiteFilesApiClient.from_environment()
src="001/WhatsApp Video 2026-12-01 at 17.43.53.mp4"
raw=c.read_bytes(src)
with tempfile.TemporaryDirectory() as td:
    video=Path(td)/"sample.mp4"; video.write_bytes(raw)
    subprocess.run([sys.executable,"-m","pip","install","--disable-pip-version-check","imageio-ffmpeg","pillow"],check=True,capture_output=True,text=True)
    import imageio_ffmpeg
    from PIL import Image
    ff=imageio_ffmpeg.get_ffmpeg_exe()
    cmd=[ff,"-hide_banner","-loglevel","error","-ss","1.2","-i",str(video),"-frames:v","1","-vf","scale=960:960:force_original_aspect_ratio=decrease","-f","image2pipe","-vcodec","png","pipe:1"]
    p=subprocess.run(cmd,capture_output=True)
    if p.returncode or not p.stdout:
        raise RuntimeError("Frame extraction failed: "+p.stderr.decode("utf-8","replace")[-2000:])
    im=Image.open(BytesIO(p.stdout)).convert("RGB")
    out=Path(os.environ["CLOUD_TASK_ARTIFACTS"])/"sample-video-poster.webp"
    im.save(out,format="WEBP",quality=80,method=6)
    print(json.dumps({"source_bytes":len(raw),"ffmpeg":ff,"poster_width":im.width,"poster_height":im.height,"poster_bytes":out.stat().st_size,"poster_path":str(out),"status":"ok"},ensure_ascii=False,indent=2))
