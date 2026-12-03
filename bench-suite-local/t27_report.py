#!/usr/bin/env python3
"""Rebuild bench-runs/capability/t27-report.html every few seconds from the T27 run folders."""
import glob, html, json, os, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CAP = os.path.join(ROOT, "bench-runs", "capability")
OUT = os.path.join(CAP, "t27-report.html")
GROUPS = [
 ("A · Coder under DSH + guidance", ["t27b-dsh", "t27b-dsh-voxel"]),
 ("B · pi + merged model, low", ["t27b-pi", "t27b-pi-voxel"]),
 ("B · pi + merged model, medium", ["t27c-pi-medium"]),
 ("B · pi + merged model, high (900 s cap, cut off)", ["t27c-pi-high"]),
 ("B · pi + merged model, high (2700 s cap, pi 1.3.0, 16K out)", ["t27d-pi-high-2700"]),
  ("T28 · pi 1.7.0 + merged adapter, high, 32K out", ["t28-pi17-adapter-high"]),
  ("T28 · pi 1.7.0 + plain Coder, high, 32K out (control)", ["t28-pi17-coder-high"]),
  ("T29 · voxel pagoda, single pass high", ["t29-voxel-high"]),
  ("T29b · pi 1.7.0 + merged adapter, low, 32K out · lighthouse", ["t29b-lighthouse-low"]),
  ("T29b · pi 1.7.0 + merged adapter, low, 32K out · voxel pagoda", ["t29b-voxel-low"]),
  ("T32 · pi 1.7.0 + merged adapter, low, 32K out · Blender dawn shot (bl_t3)", ["t32-bl-t3-low"]),
  ("T32 · pi 1.7.0 + merged adapter, low, 32K out · Blender pagoda generator (bl_t2)", ["t32-bl-t2-low"]),
  ("T32 · pi 1.7.0 + merged adapter, low, 32K out · Python 2D pagoda movie (derived)", ["t32-pymovie-low"]),
  ("T33b · pi 1.7.0 + merged adapter, low, 32K out · OpenSCAD printable pagoda (cad_t3)", ["t33-cad-t3-low"]),
  ("T33b · pi 1.7.0 + merged adapter, low, 32K out · SolidCraft printable pagoda (cad_sc_t3)", ["t33-cadsc-t3-low"]),
  ("T34 · pi 1.7.0 + merged adapter, high, 32K out · Python 2D pagoda movie (derived)", ["t34-pymovie-high"]),
  ("T35 · pi 1.7.0 + merged adapter, HIGH, 32K out · Blender dawn shot (bl_t3)", ["t35-bl-t3-high"]),
  ("T35 · pi 1.7.0 + merged adapter, HIGH, 32K out · Blender pagoda generator (bl_t2)", ["t35-bl-t2-high"]),
  ("T36 · HIGH + vision · voxel pagoda (GPU 0 instance)", ["t36g0-voxel-vision-high-vision"]),
  ("T36 · LOW + vision · Blender dawn shot (bl_t3)", ["t36-bl-t3-low-vision"]),
  ("T40 · Godot harness fixed (guard, godot-shot, error summary), LOW + vision, guidance_v3 · Godot pagoda (gd_t3)", ["t40-gd-t3-low-vision-fixed"]),
  ("T38 · owner kit + guidance_v4, LOW + vision (v3 extension, 480p note) · Godot pagoda (gd_t3) and Blender dawn shot (bl_t3)", ["t38-gd-t3-kit-low-vision","t38-bl-t3-kit-low-vision"]),
  ("T37 · Godot explorable 3D pagoda (gd_t3), LOW, no vision / LOW + vision", ["t37-gd-t3-low", "t37-gd-t3-low-vision"]),
  ("T36 · LOW + vision (images readable), compaction reserve 32768", ["t36-voxel_vision-low-vision","t36-lighthouse-low-vision","t36-bl-t3-low-vision","t36-bl-t2-low-vision","t36-pymovie-low-vision"]),
 ]
def jload(p):
    try: return json.load(open(p))
    except Exception: return None
def collect(arm_dir):
    try:
        out = subprocess.run([sys.executable, os.path.join(ROOT,"bench-suite-local","collect.py"), arm_dir],
                             capture_output=True, text=True, timeout=60).stdout.strip().splitlines()
        rows = [l for l in out if l.startswith("|") and "---" not in l and "| run |" not in l]
        return [c.strip() for c in rows[-1].strip("|").split("|")] if rows else None
    except Exception: return None
def card(run, arm, sub=None):
    d = os.path.join(CAP, run, arm, sub) if sub else os.path.join(CAP, run, arm)
    rel = f"{run}/{arm}" + (f"/{sub}" if sub else "")
    rj = jload(os.path.join(d, "run.json"))
    ck = jload(os.path.join(d, "lighthouse_checks.json")) or jload(os.path.join(d, "pymovie_checks.json"))
    gl = os.path.join(d, "grade.log")
    if not rj: return f"<div class=card><h3>{html.escape(rel)}</h3><p class=run>running…</p></div>"
    row = collect(d) or []
    cols = ["run","arm","model","level","score","wall","steps","out tok","tools","cont","dec tok/s","retr","waste","prompt med","prompt max","cache%"]
    kv = dict(zip(cols, row))
    top = sorted(os.listdir(d))
    imgs = [f for f in top if f.lower().endswith((".png",".jpg",".jpeg")) and not f.startswith(("scene_after","scene_before"))
            and any(k in f for k in ("poster","contact","render","frame","preview","scene_frame","lighthouse_frame","view"))][:8]
    fdir = os.path.join(d, "frame")
    if os.path.isdir(fdir):  # Blender frame sequences: four evenly spaced stills
        fr = sorted(x for x in os.listdir(fdir) if x.lower().endswith(".png"))
        if fr: imgs += [f"frame/{fr[int(i*(len(fr)-1)/3)]}" for i in range(4)]
    th = "".join(f'<a href="{rel}/{i}"><img src="{rel}/{i}" loading=lazy></a>' for i in imgs)
    vids = [f for f in top if f.lower().endswith((".mp4",".webm"))][:4]
    vh = "".join(f'<figure><video src="{rel}/{v}" controls preload=none muted></video><figcaption>{html.escape(v)}</figcaption></figure>' for v in vids)
    files = [f for f in top if f.lower().endswith((".html",".stl",".glb",".gltf",".blend",".scad",".sc",".3mf",".wav",".mp4")) and not f.startswith(("AGENTS",))]
    fl = " · ".join(f'<a href="{rel}/{f}">{html.escape(f)}</a>' for f in files)
    fl_html = (f"<details><summary>{len(files)} output files</summary><p class=files>{fl}</p></details>" if len(files) > 6 else (f"<p class=files>{fl}</p>" if fl else ""))
    fails = [k for k,v in (ck or {}).get("checks",{}).items() if not v]
    check_txt = "no automated check" if not ck else ("failed checks: "+", ".join(fails) if fails else "all checks passed")
    stats = "".join(f"<div><b>{html.escape(str(kv.get(k,'—')))}</b><span>{k}</span></div>" for k in ("score","wall","steps","out tok","tools","retr","level"))
    wall = f'{rj.get("wall_s", 0)/60:.1f} min' if rj.get("wall_s") else ""
    return (f"<div class=card><h3>{html.escape(rel)} <small>{html.escape(str(rj.get('effort','')))} · {wall}</small></h3>"
            f"<div class=stats>{stats}</div>"
            f"<p>{check_txt}{' · timed out at cap' if rj.get('timed_out') else ''}</p>{vh}<div class=th>{th}</div>{fl_html}</div>")
NOTES = [  # (title, text, [(png in _previews, caption)])
 ("Recent · what the T37 Godot games actually render (2026-12-02)",
  "Both T37 runs hit the 2 h cap with the unfixed Godot setup. I played each finished game for 6 s at 854x480. "
  "No-vision: sky and the controls hint only (runtime error in main.gd:65). Vision: grey (main.gd fails to parse: AmbientLight3D, Points, InputMouseMode do not exist). "
  "Control: the owner's kit scene through the kit's preview tool renders fine, so 3D works here; the games were broken and the models never saw the errors.",
  [("t37-nonvision-game.png","T37 no-vision game, 6 s"),("t37-vision-game.png","T37 vision game, 6 s"),("kit-control-scene.png","control: kit template scene, kit preview.py")]),
 ("Recent · runs set aside",
  "t38-bl-t3-kit-low-vision-failed-epipe-0912: died at 14 min on a client connection error (write EPIPE; server fine, 92 requests, 0 cancelled), re-run at 22:00. "
  "t38-gd-t3-kit-low-vision-unfixed-stopped: stopped at about 1 h with the unfixed Godot tools, re-run at 22:12 with the guard, godot-shot and error summary. "
  "T40 is the same fix on the no-kit baseline (guidance_v3), queued on GPU 1.", []),
]
def notes_html():
    out = ""
    for title, txt, figs in NOTES:
        f = "".join(f'<figure><a href="_previews/{n}"><img src="_previews/{n}" style="width:100%;max-height:240px;object-fit:contain;background:#000;border-radius:4px"></a><figcaption>{html.escape(c)}</figcaption></figure>' for n,c in figs)
        out += f"<h2>{html.escape(title)}</h2><div class=card><p>{html.escape(txt)}</p><div class=grid>{f}</div></div>"
    return out
def build():
    body = notes_html()
    for title, runs in GROUPS:
        cards = ""
        for r in runs:
            for arm_dir in sorted(glob.glob(os.path.join(CAP, r, "*/run.json"))):
                arm = os.path.basename(os.path.dirname(arm_dir))
                cards += card(r, arm)
                if os.path.exists(os.path.join(CAP, r, arm, "pass1", "run.json")):
                    cards += card(r, arm, "pass1")
            if not glob.glob(os.path.join(CAP, r, "*/run.json")):
                cards += f"<div class=card><h3>{r}</h3><p class=run>{'running…' if os.path.isdir(os.path.join(CAP,r)) else 'queued'}</p></div>"
        body += f"<h2>{html.escape(title)}</h2><div class=grid>{cards}</div>"
    page = f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>pi vs DSH — Inkling 3D Coder</title>
<style>:root{{--bg:#f6f7f9;--fg:#1b1f24;--card:#fff;--mut:#6a737d;--ac:#2f6fed;--bd:#dde1e6}}
@media(prefers-color-scheme:dark){{:root{{--bg:#12151a;--fg:#e6e9ee;--card:#1b2027;--mut:#8b95a1;--ac:#7aa7ff;--bd:#2c333c}}}}
body{{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:15px system-ui,sans-serif;max-width:1200px;margin:auto}}
h1{{font-size:20px}}h2{{font-size:16px;margin:24px 0 8px}}h3{{font-size:14px;margin:0 0 8px}}small{{color:var(--mut);font-weight:400}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:12px}}
.card{{background:var(--card);border:1px solid var(--bd);border-radius:8px;padding:12px}}
.stats{{display:flex;flex-wrap:wrap;gap:12px}}.stats div{{display:flex;flex-direction:column}}.stats b{{font-size:16px}}.stats span{{color:var(--mut);font-size:11px}}
figure{{margin:8px 0}}video{{width:100%;max-height:220px;background:#000;border-radius:4px}}figcaption{{color:var(--mut);font-size:11px}}.files{{font-size:12px;word-break:break-all}}.th{{display:flex;gap:6px;flex-wrap:wrap}}.th img{{width:150px;border-radius:4px;border:1px solid var(--bd)}}
a{{color:var(--ac)}}.run{{color:var(--mut)}}p{{margin:8px 0}}</style>
<h1>pi harness vs DSH, Inkling 3D Coder</h1><p class=run>Auto-refreshes every 30 s (paused while a video plays) · updated {time.strftime('%H:%M:%S')}</p>{body}<script>setInterval(()=>{{if(![...document.querySelectorAll('video')].some(v=>!v.paused))location.reload()}},30000)</script></html>"""
    tmp = OUT + ".tmp"; open(tmp, "w").write(page); os.replace(tmp, OUT)
if __name__ == "__main__":
    if "--once" in sys.argv: build()
    else:
        while not os.path.exists(os.path.join(ROOT,"bench-runs/capability/.stop-report")):
            build(); time.sleep(15)
        build()
