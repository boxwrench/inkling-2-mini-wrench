#!/usr/bin/env python3
"""Record a three.js page as smooth frames on a controlled clock, then encode an mp4.
The page's clock (performance.now, Date.now, requestAnimationFrame) is replaced before any page script
runs. Each captured frame advances page time by exactly 1/fps, so animation plays at true speed in the
video however slow software rendering is.
usage: page-video.py <folder-with-index.html> <out.mp4> [seconds=20] [fps=24] [WxH=1280x720] [warmup_s=2]"""
import sys, os, time, subprocess, importlib.util, tempfile, shutil
from pathlib import Path
here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("chk", here.parent / "lighthouse" / "check_lighthouse.py")
chk = importlib.util.module_from_spec(spec); spec.loader.exec_module(chk)
folder, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
secs = float(sys.argv[3]) if len(sys.argv) > 3 else 20
fps = int(sys.argv[4]) if len(sys.argv) > 4 else 24
w, h = map(int, (sys.argv[5] if len(sys.argv) > 5 else "1280x720").split("x"))
warm = float(sys.argv[6]) if len(sys.argv) > 6 else 2
INJECT = """
(() => {
  let now = 1000, q = [], id = 0; const dt = 1000 / %d;
  performance.now = () => now;
  const D = Date, base = D.now();
  Date.now = () => base + (now - 1000);
  window.requestAnimationFrame = cb => { q.push([++id, cb]); return id; };
  window.cancelAnimationFrame = i => { q = q.filter(e => e[0] !== i); };
  window.__step = (n = 1) => { for (let k = 0; k < n; k++) { now += dt; const run = q; q = []; for (const [, cb] of run) { try { cb(now); } catch (e) { console.error(e); } } } return q.length; };
})();
""" % fps
server = chk.start_server(folder)
tmp = tempfile.mkdtemp(prefix="pagevideo-")
frames = Path(tmp) / "frames"; frames.mkdir()
chrome, ws = chk.launch_chrome(chk.find_chrome(), os.path.join(tmp, "profile"))
cdp = chk.CDP(ws)
try:
    t = cdp.send("Target.createTarget", {"url": "about:blank"})
    s = cdp.send("Target.attachToTarget", {"targetId": t["targetId"], "flatten": True})["sessionId"]
    for d in ("Page", "Runtime"): cdp.send(d + ".enable", {}, s)
    cdp.send("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False}, s)
    cdp.send("Page.addScriptToEvaluateOnNewDocument", {"source": INJECT}, s)
    cdp.send("Page.navigate", {"url": f"http://127.0.0.1:{server.server_address[1]}/index.html"}, s, 30000)
    time.sleep(3)
    ev = lambda e: chk.evaluate(cdp, s, e)
    if warm > 0: ev(f"window.__step({int(warm*fps)})")
    n = int(secs * fps); t0 = time.time()
    for i in range(n):
        ev("window.__step(1)")
        (frames / f"f{i:05d}.png").write_bytes(chk.screenshot(cdp, s))
        if i % 48 == 0: print(f"frame {i}/{n} {time.time()-t0:.0f}s", flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(fps), "-i", str(frames / "f%05d.png"),
                    "-c:v", "libx264", "-crf", "20", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)], check=True)
    print(f"wrote {out} ({n} frames, {secs}s @ {fps}fps, {time.time()-t0:.0f}s)")
finally:
    chk.kill_chrome(chrome); shutil.rmtree(tmp, ignore_errors=True)
