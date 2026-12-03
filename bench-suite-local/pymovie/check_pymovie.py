#!/usr/bin/env python3
"""Check a pymovie arm (T32): the MP4 has video and audio, a real duration, non-silent sound, and a
contact sheet of frames at even intervals.

  python3 bench-suite-local/pymovie/check_pymovie.py <arm-dir>

Writes <arm-dir>/pymovie_checks.json, <arm-dir>/pymovie_contact_sheet.png and
<arm-dir>/pymovie_checker.log is written by the caller. Prints `pymovie-check: PASS n/6`.
Uses ffmpeg/ffprobe and ImageMagick `montage`; no third-party Python packages.
"""
import argparse, json, pathlib, re, shutil, subprocess, sys

MIN_DURATION_S = 5.0
MEAN_VOLUME_MIN_DB = -50.0
FRAMES = 8
THUMB_W, THUMB_H = 320, 180


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def find_mp4(arm):
    mp4s = sorted(arm.rglob("*.mp4"))
    if not mp4s:
        return None
    for p in mp4s:
        if p.name == "pagoda_movie.mp4":
            return p
    return max(mp4s, key=lambda p: p.stat().st_size)


def probe(mp4):
    r = run(["ffprobe", "-v", "error", "-show_entries",
             "stream=index,codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,nb_frames",
             "-of", "json", str(mp4)])
    streams = json.loads(r.stdout or "{}").get("streams", []) if r.returncode == 0 else []
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(mp4)])
    try:
        duration = float((r.stdout or "0").strip())
    except ValueError:
        duration = 0.0
    return streams, duration


def volume(mp4):
    r = run(["ffmpeg", "-hide_banner", "-i", str(mp4), "-af", "volumedetect", "-f", "null", "-"])
    mean = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", r.stderr or "")
    mx = re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", r.stderr or "")
    return (float(mean.group(1)) if mean else None, float(mx.group(1)) if mx else None)


def contact_sheet(mp4, arm, duration):
    frames_dir = arm / "pymovie_frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True)
    made = 0
    for i in range(FRAMES):
        t = duration * (i + 0.5) / FRAMES if duration > 0 else i
        out = frames_dir / f"frame_{i:02d}.png"
        r = run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(mp4),
                 "-frames:v", "1", "-vf", f"scale={THUMB_W}:{THUMB_H}", str(out)])
        if r.returncode == 0 and out.exists():
            made += 1
    if made < 2:
        shutil.rmtree(frames_dir, ignore_errors=True)
        return None
    sheet = arm / "pymovie_contact_sheet.png"
    r = run(["montage", *[str(p) for p in sorted(frames_dir.glob("frame_*.png"))],
             "-tile", "4x2", "-geometry", "+2+2", "-background", "white", str(sheet)])
    shutil.rmtree(frames_dir, ignore_errors=True)
    return sheet if (r.returncode == 0 and sheet.exists()) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arm", type=pathlib.Path)
    args = ap.parse_args()
    arm = args.arm
    checks = {"mp4_exists": False, "video_stream": False, "audio_stream": False,
              "duration_ok": False, "audio_not_silent": False, "contact_sheet": False}
    detail = {"mode": "pymovie", "mp4": None, "video": None, "audio": None,
              "duration_s": 0.0, "contact_sheet": None}
    mp4 = find_mp4(arm)
    if mp4:
        checks["mp4_exists"] = True
        detail["mp4"] = str(mp4.relative_to(arm))
        streams, duration = probe(mp4)
        detail["duration_s"] = round(duration, 3)
        vids = [s for s in streams if s.get("codec_type") == "video"]
        auds = [s for s in streams if s.get("codec_type") == "audio"]
        checks["video_stream"] = bool(vids)
        checks["audio_stream"] = bool(auds)
        checks["duration_ok"] = duration >= MIN_DURATION_S
        if vids:
            v = vids[0]
            detail["video"] = {"codec": v.get("codec_name"), "width": v.get("width"),
                               "height": v.get("height"), "fps": v.get("r_frame_rate"),
                               "avg_frame_rate": v.get("avg_frame_rate"),
                               "nb_frames": v.get("nb_frames")}
        if auds:
            mean, mx = volume(mp4)
            detail["audio"] = {"codec": auds[0].get("codec_name"),
                               "mean_volume_db": mean, "max_volume_db": mx}
            checks["audio_not_silent"] = mean is not None and mean > MEAN_VOLUME_MIN_DB
        sheet = contact_sheet(mp4, arm, duration)
        checks["contact_sheet"] = sheet is not None
        detail["contact_sheet"] = str(sheet.relative_to(arm)) if sheet else None
    passed = sum(1 for v in checks.values() if v)
    detail["checks"] = checks
    detail["passed"] = passed
    detail["total"] = len(checks)
    detail["thresholds"] = {"min_duration_s": MIN_DURATION_S,
                            "mean_volume_min_db": MEAN_VOLUME_MIN_DB}
    (arm / "pymovie_checks.json").write_text(json.dumps(detail, indent=2) + "\n")
    print(f"pymovie-check: {'PASS' if passed == len(checks) else 'FAIL'} {passed}/{len(checks)}")
    print(f"  mp4: {detail['mp4']}  duration: {detail['duration_s']}s  video: {detail['video']}")
    print(f"  audio: {detail['audio']}  contact_sheet: {detail['contact_sheet']}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
