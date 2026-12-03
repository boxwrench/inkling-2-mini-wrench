#!/usr/bin/env python3
"""Record a page as numbered PNG frames with the same headless Chrome flags the lighthouse checker uses.
usage: page-timelapse.py <folder-with-index.html> <out-dir> [frames=100] [interval_s=0.4] [WxH=960x600]
Encode afterwards with ffmpeg (see docs/README on the GIF recipe)."""
import sys, os, time, importlib.util, tempfile, urllib.parse
from pathlib import Path
here = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("chk", here.parent / "lighthouse" / "check_lighthouse.py")
chk = importlib.util.module_from_spec(spec); spec.loader.exec_module(chk)
folder, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
n = int(sys.argv[3]) if len(sys.argv) > 3 else 100
dt = float(sys.argv[4]) if len(sys.argv) > 4 else 0.4
w, h = map(int, (sys.argv[5] if len(sys.argv) > 5 else "960x600").split("x"))
server = chk.start_server(folder)
tmp = tempfile.mkdtemp(prefix="timelapse-")
chrome, ws = chk.launch_chrome(chk.find_chrome(), os.path.join(tmp, "profile"))
cdp = chk.CDP(ws)
try:
    t = cdp.send("Target.createTarget", {"url": "about:blank"})
    s = cdp.send("Target.attachToTarget", {"targetId": t["targetId"], "flatten": True})["sessionId"]
    for d in ("Page", "Runtime"): cdp.send(d + ".enable", {}, s)
    cdp.send("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 1, "mobile": False}, s)
    cdp.send("Page.navigate", {"url": f"http://127.0.0.1:{server.server_address[1]}/index.html"}, s, 30000)
    time.sleep(2)
    t0 = time.time()
    for i in range(n):
        (out / f"f{i:04d}.png").write_bytes(chk.screenshot(cdp, s))
        time.sleep(dt)
    print(f"{n} frames in {time.time()-t0:.1f}s")
finally:
    chk.kill_chrome(chrome)
