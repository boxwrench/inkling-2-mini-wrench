#!/usr/bin/env python3
"""Generic checker for the environment-film briefs (F3D): finds the delivered MP4 and checks the brief's
measurable asks. It cannot judge content; by-eye review is separate.
Checks: one mp4 found; video stream; audio stream; duration 20-40 s; at least 854x480; >= 5 shots
(>= 4 hard cuts by ffmpeg scene detection, threshold 0.12); README present; at least one .py script."""
import json, subprocess, sys
from pathlib import Path
d = Path(sys.argv[1])
mp4s = sorted((p for p in d.rglob("*.mp4") if "frames" not in p.parts and "tmp" not in p.parts), key=lambda p: p.stat().st_size, reverse=True)
res = {}
def out(k, ok, note=""): res[k] = ok; print(f"  {k}: {'pass' if ok else 'FAIL'}{(' ('+note+')') if note else ''}")
print(f"film-env checks for {d}")
out("mp4_found", bool(mp4s), str(mp4s[0].relative_to(d)) if mp4s else "none")
if mp4s:
    m = mp4s[0]
    pr = json.loads(subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(m)],capture_output=True,text=True).stdout or "{}")
    st = pr.get("streams", []); v = [s for s in st if s.get("codec_type")=="video"]; a = [s for s in st if s.get("codec_type")=="audio"]
    dur = float(pr.get("format",{}).get("duration",0))
    out("video_stream", bool(v)); out("audio_stream", bool(a))
    out("duration_20_40s", 20 <= dur <= 40.5, f"{dur:.1f} s")
    w, h = (int(v[0]["width"]), int(v[0]["height"])) if v else (0,0)
    out("min_854x480", w >= 854 and h >= 480, f"{w}x{h}")
    sc = subprocess.run(["ffmpeg","-i",str(m),"-vf","select='gt(scene,0.12)',showinfo","-f","null","-"],capture_output=True,text=True).stderr.count("pts_time")
    out("five_shots", sc >= 4, f"{sc} hard cuts detected")
else:
    for k in ("video_stream","audio_stream","duration_20_40s","min_854x480","five_shots"): out(k, False)
out("readme", any(d.glob("README*")))
out("scripts", any(p for p in d.rglob("*.py") if "toolkit" not in p.parts and "sessions" not in p.parts))
# informational camera-clearance check on the delivered .blend (not counted in the score)
blends = sorted((b for b in d.rglob("*.blend") if "toolkit" not in b.parts), key=lambda b: b.stat().st_size, reverse=True)
if blends:
    cj = d / "camera_check.json"
    try:
        r = subprocess.run(["blender", "-b", str(blends[0]), "-P", str(Path(__file__).with_name("camera_check.py")), "--", str(cj)],
                           capture_output=True, text=True, timeout=600)
        line = next((l for l in r.stdout.splitlines() if l.startswith("camera-check:")), "camera-check: did not run")
    except Exception as ex:
        line = f"camera-check: did not run ({ex})"
    print(f"  info {line} [{blends[0].name}; not counted]")
else:
    print("  info camera-check: no .blend delivered [not counted]")
n = sum(res.values())
print(f"film-check: {'PASS' if n == len(res) else 'FAIL'} {n}/{len(res)}")
json.dump(res, open(d / "film_env_checks.json", "w"), indent=1)
