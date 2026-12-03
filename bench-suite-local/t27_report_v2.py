#!/usr/bin/env python3
"""Rebuild bench-runs/capability/t27-report-v2.html every few seconds from the T27 run folders.
Copy of t27_report.py: same data, reorganized (sticky TOC, newest-first theme groups,
status chips, summary table, video-first media, Previews section). Never reused by the
live refresh loop, which still runs t27_report.py -> t27-report.html.
Test only with: python3 bench-suite-local/t27_report_v2.py --once
"""
import glob, html, json, os, re, subprocess, sys, time
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CAP = os.path.join(ROOT, "bench-runs", "capability")
OUT = os.path.join(CAP, "t27-report-v2.html")
GROUPS = [
 ("A · Coder under DSH + guidance", ["t27b-dsh", "t27b-dsh-voxel"],
  "Coder under DSH with guidance, lighthouse and voxel arms, low effort."),
 ("B · pi + merged model, low", ["t27b-pi", "t27b-pi-voxel"],
  "pi harness with the merged model at low effort, lighthouse and voxel arms."),
 ("B · pi + merged model, medium", ["t27c-pi-medium"],
  "Cedar switched to medium effort on the lighthouse arm."),
 ("B · pi + merged model, high (900 s cap, cut off)", ["t27c-pi-high"],
  "Cedar at high effort on the lighthouse arm, cut off at the 900 s cap."),
 ("B · pi + merged model, high (2700 s cap, pi 1.3.0, 16K out)", ["t27d-pi-high-2700"],
  "High effort on the lighthouse arm with the cap raised to 2700 s."),
 ("T28 · pi 1.7.0 + merged adapter, high, 32K out", ["t28-pi17-adapter-high"],
  "First pi 1.7.0 adapter run: high effort, 32K output budget, lighthouse."),
 ("T28 · pi 1.7.0 + plain Coder, high, 32K out (control)", ["t28-pi17-coder-high"],
  "Plain Coder control at the same settings, timed out at cap."),
 ("T29 · voxel pagoda, single pass high", ["t29-voxel-high"],
  "Voxel pagoda at high effort in a single pass."),
 ("T29b · pi 1.7.0 + merged adapter, low, 32K out · lighthouse", ["t29b-lighthouse-low"],
  "Low-effort adapter baseline on the lighthouse arm."),
 ("T29b · pi 1.7.0 + merged adapter, low, 32K out · voxel pagoda", ["t29b-voxel-low"],
  "Low-effort adapter baseline on the voxel pagoda."),
 ("T32 · pi 1.7.0 + merged adapter, low, 32K out · Blender dawn shot (bl_t3)", ["t32-bl-t3-low"],
  "Blender dawn-shot generator at low effort."),
 ("T32 · pi 1.7.0 + merged adapter, low, 32K out · Blender pagoda generator (bl_t2)", ["t32-bl-t2-low"],
  "Blender turntable pagoda generator at low effort, graded."),
 ("T32 · pi 1.7.0 + merged adapter, low, 32K out · Python 2D pagoda movie (derived)", ["t32-pymovie-low"],
  "Python 2D pagoda movie at low effort."),
 ("T33b · pi 1.7.0 + merged adapter, low, 32K out · OpenSCAD printable pagoda (cad_t3)", ["t33-cad-t3-low"],
  "OpenSCAD printable pagoda at low effort, graded."),
 ("T33b · pi 1.7.0 + merged adapter, low, 32K out · SolidCraft printable pagoda (cad_sc_t3)", ["t33-cadsc-t3-low"],
  "SolidCraft printable pagoda at low effort, graded."),
 ("T34 · pi 1.7.0 + merged adapter, high, 32K out · Python 2D pagoda movie (derived)", ["t34-pymovie-high"],
  "Python 2D pagoda movie at high effort."),
 ("T35 · pi 1.7.0 + merged adapter, HIGH, 32K out · Blender dawn shot (bl_t3)", ["t35-bl-t3-high"],
  "Blender dawn shot at high effort, timed out at cap."),
 ("T35 · pi 1.7.0 + merged adapter, HIGH, 32K out · Blender pagoda generator (bl_t2)", ["t35-bl-t2-high"],
  "Blender pagoda generator at high effort, graded."),
 ("T36 · HIGH + vision · voxel pagoda (GPU 0 instance)", ["t36g0-voxel-vision-high-vision"],
  "Voxel pagoda at high effort with vision tools, isolated instance."),
 ("T36 · LOW + vision · Blender dawn shot (bl_t3)", ["t36-bl-t3-low-vision"],
  "Blender dawn shot at low effort with vision tools."),
 ("T36 · LOW + vision (images readable), compaction reserve 32768", ["t36-voxel_vision-low-vision","t36-lighthouse-low-vision","t36-bl-t3-low-vision","t36-bl-t2-low-vision","t36-pymovie-low-vision"],
  "Low-effort vision batch (voxel, lighthouse, Blender, movie) with a larger compaction reserve."),
 ("T37 · Godot explorable 3D pagoda (gd_t3), LOW, no vision / LOW + vision", ["t37-gd-t3-low", "t37-gd-t3-low-vision"],
  "Godot pagoda at low effort, blind vs vision; both hit the 2 h cap with the unfixed setup (see Recent)."),
 ("T38 · owner kit + guidance_v4, LOW + vision (v3 extension, 480p note) · Godot pagoda (gd_t3) and Blender dawn shot (bl_t3)", ["t38-gd-t3-kit-low-vision","t38-bl-t3-kit-low-vision","t38-gd-t3-kit-low-vision-unfixed-stopped","t38-bl-t3-kit-low-vision-failed-epipe-0912"],
  "Godot pagoda and Blender dawn shot at low effort with vision, using the owner kit; the last two are the set-aside attempts (unfixed tools, client EPIPE)."),
 ("T40 · Godot harness fixed (guard, godot-shot, error summary), LOW + vision, guidance_v3 · Godot pagoda (gd_t3)", ["t40-gd-t3-low-vision-fixed"],
  "Godot pagoda at low effort with vision, on the fixed harness (guard, godot-shot, error summary), no kit."),
 ("T41 smoke · budget clock v1 (stop-early wording) · lighthouse, LOW + vision, cap 1200 s", ["t41-lighthouse-low-vision-budget"],
  "Lighthouse at low effort with the budget clock on: finished in 104 s, checker 7/8 (sky_darkens fails); the model's own screenshots were black and it delivered after a syntax check."),
]
NEWEST = ("T36", "T37", "T38", "T40", "T41")
def is_newest(title):
    return title.split(" ")[0].rstrip("·").strip() in NEWEST
SET_ASIDE_SUFFIXES = ("-unfixed-stopped", "-failed-epipe-0912")
def set_aside(run):
    return run.endswith(SET_ASIDE_SUFFIXES)
def jload(p):
    try: return json.load(open(p))
    except Exception: return None
_collect_cache = {}
def collect(arm_dir):
    if arm_dir in _collect_cache: return _collect_cache[arm_dir]
    try:
        out = subprocess.run([sys.executable, os.path.join(ROOT,"bench-suite-local","collect.py"), arm_dir],
                             capture_output=True, text=True, timeout=60).stdout.strip().splitlines()
        rows = [l for l in out if l.startswith("|") and "---" not in l and "| run |" not in l]
        res = [c.strip() for c in rows[-1].strip("|").split("|")] if rows else None
    except Exception: res = None
    _collect_cache[arm_dir] = res
    return res
COUNTER_RE = re.compile(r'^loom_serve_model_observation_total\{[^}]*field="([^"]+)"[^}]*\}\s+([0-9.]+)\s*$', re.M)
def model_rest_min(arm_dir):
    """(model_min, rest_min) from the arm's metrics pair (same data collect.py reads).
    model = delta(model_duration)/1e9/60 min; rest = wall_s/60 - model. None if unavailable.
    """
    rj = jload(os.path.join(arm_dir, "run.json"))
    if not rj or not rj.get("wall_s"): return (None, None)
    cands = [p for p in (os.path.join(arm_dir, f) for f in os.listdir(arm_dir))
             if os.path.isfile(p) and "metric" in os.path.basename(p).lower()]
    before = next((p for p in cands if "before" in p.lower()), None)
    after = next((p for p in cands if "after" in p.lower()), None)
    if not before or not after: return (None, None)
    add = {}
    for p in (before, after):
        try: c = {f: float(v) for f, v in COUNTER_RE.findall(open(p, errors="replace").read())}
        except Exception: return (None, None)
        for k, v in c.items(): add[k] = add.get(k, 0.0) + v
    # need deltas, not sums: recompute properly
    try:
        cb = {f: float(v) for f, v in COUNTER_RE.findall(open(before, errors="replace").read())}
        ca = {f: float(v) for f, v in COUNTER_RE.findall(open(after, errors="replace").read())}
    except Exception: return (None, None)
    dd = ca.get("model_duration", 0) - cb.get("model_duration", 0)
    if dd <= 0: return (None, None)
    model_min = dd / 1e9 / 60
    wall_min = rj["wall_s"] / 60
    return (model_min, wall_min - model_min)
def status(run, arm, sub=None):
    """(chip text, chip class) for an arm card or a run placeholder."""
    if set_aside(run): return ("set aside", "setaside")
    d = os.path.join(CAP, run, arm, sub) if sub else os.path.join(CAP, run, arm)
    rj = jload(os.path.join(d, "run.json"))
    if not rj:
        return ("running", "running") if os.path.isdir(os.path.join(CAP, run)) else ("queued", "queued")
    if rj.get("timed_out"): return ("timed out at cap", "timeout")
    if rj.get("exit", 0) != 0: return ("failed", "failed")
    return ("finished", "finished")
def arm_summary_row(run, arm, sub=None):
    """(run label, level, vision, wall_min, (model,rest) or None, result) from run.json + collect."""
    d = os.path.join(CAP, run, arm, sub) if sub else os.path.join(CAP, run, arm)
    rel = f"{run}/{arm}" + (f"/{sub}" if sub else "")
    rj = jload(os.path.join(d, "run.json"))
    st, _ = status(run, arm, sub)
    if not rj:
        return (rel, "—", "—", "—", None, st)
    level = str(rj.get("effort", "—"))
    vision = "vision" if "vision" in str(rj.get("label", "")) else "no vision"
    wall = f"{rj['wall_s'] / 60:.1f}m" if rj.get("wall_s") else "—"
    m, r = model_rest_min(d)
    split = f"{m:.1f} → {r:.1f}" if m is not None else "—"
    kv = collect(d) or []
    cols = ["run","arm","model","level","score","wall","steps","out tok","tools","cont","dec tok/s","retr","waste","prompt med","prompt max","cache%"]
    score = dict(zip(cols, kv)).get("score", "—")
    result = st + (f" · {score}" if score and score != "—" else "")
    return (rel, level, vision, wall, split, result)
def card(run, arm, sub=None):
    d = os.path.join(CAP, run, arm, sub) if sub else os.path.join(CAP, run, arm)
    rel = f"{run}/{arm}" + (f"/{sub}" if sub else "")
    st, cls = status(run, arm, sub)
    rj = jload(os.path.join(d, "run.json"))
    if not rj:
        return (f"<div class=card id=\"{html.escape(rel.replace('/','-'))}\"><h3>{html.escape(rel)} "
                f"<span class=\"chip {cls}\">{html.escape(st)}</span></h3><p class=run>{html.escape(st)}…</p></div>")
    row = collect(d) or []
    cols = ["run","arm","model","level","score","wall","steps","out tok","tools","cont","dec tok/s","retr","waste","prompt med","prompt max","cache%"]
    kv = dict(zip(cols, row))
    top = sorted(os.listdir(d))
    img_names = [f for f in top if f.lower().endswith((".png",".jpg",".jpeg")) and not f.startswith(("scene_after","scene_before"))
            and any(k in f for k in ("poster","contact","render","frame","preview","scene_frame","lighthouse_frame","view"))]
    fdir = os.path.join(d, "frame")
    if os.path.isdir(fdir):
        fr = sorted(x for x in os.listdir(fdir) if x.lower().endswith(".png"))
        if fr: img_names += [f"frame/{fr[int(i*(len(fr)-1)/3)]}" for i in range(4)]
    vids = [f for f in top if f.lower().endswith((".mp4",".webm"))]
    vid_html, thumb_html = "", ""
    if vids:
        v = vids[0]
        poster = f' poster="{rel}/{img_names[0]}"' if img_names else ""
        vid_html = (f'<figure><video src="{rel}/{v}"{poster} controls preload=none muted playsinline></video>'
                    f'<figcaption>{html.escape(v)}</figcaption></figure>')
    else:
        more = "".join(f'<figure><video src="{rel}/{v}" controls preload=none muted playsinline></video>'
                       f'<figcaption>{html.escape(v)}</figcaption></figure>' for v in vids[1:4])
        thumb_html = more
    imgs = img_names[:4]
    # stills of the preferred video's frames are shown as thumbs only when there is no video
    th = "".join(f'<a href="{rel}/{i}"><img src="{rel}/{i}" loading=lazy></a>' for i in imgs[:4])
    if vids and len(vids) > 1:
        extra = "".join(f'<figure><video src="{rel}/{v}" controls preload=none muted playsinline></video>'
                        f'<figcaption>{html.escape(v)}</figcaption></figure>' for v in vids[1:4])
        th += extra
    files = [f for f in top if f.lower().endswith((".html",".stl",".glb",".gltf",".blend",".scad",".sc",".3mf",".wav",".mp4")) and not f.startswith(("AGENTS",))]
    fl = " · ".join(f'<a href="{rel}/{f}">{html.escape(f)}</a>' for f in files)
    fl_html = (f"<details><summary>{len(files)} output files</summary><p class=files>{fl}</p></details>" if len(files) > 6 else (f"<p class=files>{fl}</p>" if fl else ""))
    ck = jload(os.path.join(d, "lighthouse_checks.json")) or jload(os.path.join(d, "pymovie_checks.json"))
    fails = [k for k,v in (ck or {}).get("checks",{}).items() if not v]
    check_txt = "no automated check" if not ck else ("failed checks: "+", ".join(fails) if fails else "all checks passed")
    stats = "".join(f"<div><b>{html.escape(str(kv.get(k,'—')))}</b><span>{k}</span></div>" for k in ("score","wall","steps","out tok","tools","retr","level"))
    wall = f'{rj.get("wall_s", 0)/60:.1f} min' if rj.get("wall_s") else ""
    m, r = model_rest_min(d)
    split_txt = f" · model {m:.1f} min → rest {r:.1f} min" if m is not None else ""
    return (f"<div class=card id=\"{html.escape(rel.replace('/','-'))}\"><h3>{html.escape(rel)} <span class=\"chip {cls}\">{html.escape(st)}</span> <small>{html.escape(str(rj.get('effort','')))} · {wall}</small></h3>"
            f"<div class=stats>{stats}</div>"
            f"<p>{check_txt}{' · timed out at cap' if rj.get('timed_out') else ''}{split_txt}</p>{vid_html}<div class=th>{th}</div>{fl_html}</div>")
NOTES = [  # (title, text, [(png in _previews, caption)])
 ("Recent · what the T37 Godot games actually render (2026-12-02)",
  "Both T37 runs hit the 2 h cap with the unfixed Godot setup. I played each finished game for 6 s at 854x480. "
  "No-vision: sky and the controls hint only (runtime error in main.gd:65). Vision: grey (main.gd fails to parse: AmbientLight3D, Points, InputMouseMode do not exist). "
  "Control: the owner's kit scene through the kit's preview tool renders fine, so 3D works here; the games were broken and the models never saw the errors.",
  [("t37-nonvision-game.png","T37 no-vision game, 6 s"),("t37-vision-game.png","T37 vision game, 6 s"),("kit-control-scene.png","control: kit template scene, kit preview.py")]),
 ("Recent · T38/T40 output (2026-12-03, all exit 124 at cap)",
  "T38 gd (kit, vision): 7/7, 0 script errors, godot-shot 7 lines, guard block 28. "
  "T38 bl (kit, vision): no auto grade; eye-judged night render of a five-tier pagoda. "
  "T40 gd (fixed tools, NO kit, vision): grade 1/1 is NOT a pass — run/main_scene is empty so the game cannot run and the grader stops at its first check (godot-shot 8 lines, guard 35). "
  "Kit vs no-kit is confounded (kit also gives assets and a template). T37 grades quoted as unfixed environment.",
  [("t38-gd-t3-kit-low-vision-now.png","T38 gd (kit) game, 6 s"),("t38-bl-t3-kit-render3.png","T38 bl (kit) night render"),("t38-gd-kit-pair1.png","T38 gd pair 1"),("t38-gd-kit-pair2.png","T38 gd pair 2"),("t38-gd-kit-pair3.png","T38 gd pair 3"),("t38-gd-kit-pair4.png","T38 gd pair 4")]),
 ("Recent · T41 smoke: budget clock v1, lighthouse (2026-12-03)",
  "Same settings as the T36 lighthouse baseline (767 s, 58 calls, 0/8 inline then 8/8 on recheck) plus the budget clock and a stopping policy. It finished in 104 s with 10 messages, checker 7/8. "
  "The model's own headless screenshots came out black, so it delivered after node --check. The stopping wording (ceiling not a target, completeness over refinement) read as permission to stop at the first runnable version. Playable: _previews/t41-lighthouse-budget/index.html (served from this site).",
  [("t41-lighthouse-budget-5s.png","T41 lighthouse at 5 s (checker capture)"),("t41-lighthouse-budget-120s.png","T41 lighthouse at 120 s (checker capture)")]),
 ("Recent · runs set aside",
  "t38-bl-t3-kit-low-vision-failed-epipe-0912: died at 848 s on a client connection error (write EPIPE; server fine, 92 requests, 0 cancelled), re-run; cause not confirmed. "
  "t38-gd-t3-kit-low-vision-unfixed-stopped: stopped at about 1 h with the unfixed Godot tools, re-run at 22:12 with the guard, godot-shot and error summary. "
  "T40 finished: same fix on the no-kit baseline (guidance_v3), exit 124 at 7200 s.", []),
]
def notes_html():
    out = ""
    for title, txt, figs in NOTES:
        f = "".join(f'<figure><a href="_previews/{n}"><img src="_previews/{n}" style="width:100%;max-height:240px;object-fit:contain;background:#000;border-radius:4px"></a><figcaption>{html.escape(c)}</figcaption></figure>' for n,c in figs)
        out += f"<h2 id=\"recent\">{html.escape(title)}</h2><div class=card><p>{html.escape(txt)}</p><div class=grid>{f}</div></div>"
    return out
PREVIEW_CAPTIONS = {
    "kit-control-scene.png": "control: kit template scene, kit preview.py",
    "t37-nonvision-game.png": "T37 no-vision game, 6 s (still)",
    "t37-vision-game.png": "T37 vision game, 6 s (still)",
    "t37-nonvision-game.mp4": "T37 no-vision game, 6 s clip (854x480)",
    "t37-vision-game.mp4": "T37 vision game, 6 s clip (854x480)",
    "t38-gd-t3-kit-low-vision-now.png": "T38 gd (kit) game, 6 s (still)",
    "t38-bl-t3-kit-render3.png": "T38 bl (kit) night render (five-tier pagoda)",
    "t38-gd-kit-pair1.png": "T38 gd pair 1",
    "t38-gd-kit-pair2.png": "T38 gd pair 2",
    "t38-gd-kit-pair3.png": "T38 gd pair 3",
    "t38-gd-kit-pair4.png": "T38 gd pair 4",
    "t41-lighthouse-budget-5s.png": "T41 lighthouse 5 s (checker capture)",
    "t41-lighthouse-budget-120s.png": "T41 lighthouse 120 s (checker capture)",
}
def previews_html():
    d = os.path.join(CAP, "_previews")
    try: names = sorted(os.listdir(d))
    except Exception: return ""
    figs = ""
    for n in names:
        cap = PREVIEW_CAPTIONS.get(n, n)
        if n.lower().endswith((".mp4",".webm")):
            stem = os.path.splitext(n)[0] + ".png"
            poster = f' poster="_previews/{stem}"' if stem in names else ""
            figs += (f'<figure><video src="_previews/{n}"{poster} controls preload=none muted playsinline></video>'
                     f'<figcaption>{html.escape(cap)}</figcaption></figure>')
        elif n.lower().endswith((".png",".jpg",".jpeg")):
            figs += (f'<figure><a href="_previews/{n}"><img src="_previews/{n}" loading=lazy></a>'
                     f'<figcaption>{html.escape(cap)}</figcaption></figure>')
    if not figs: return ""
    return f"<h2 id=\"previews\">Previews · _previews/ (6 s game clips + stills)</h2><div class=card><div class=grid>{figs}</div></div>"
def summary_html():
    rows = []
    for title, runs, _what in reversed(GROUPS):
        for r in runs:
            arms = sorted(glob.glob(os.path.join(CAP, r, "*/run.json")))
            rdir = os.path.join(CAP, r)
            if arms:
                for arm_dir in arms:
                    arm = os.path.basename(os.path.dirname(arm_dir))
                    rows.append(arm_summary_row(r, arm))
                    if os.path.exists(os.path.join(CAP, r, arm, "pass1", "run.json")):
                        rows.append(arm_summary_row(r, arm, "pass1"))
            elif os.path.isdir(rdir):
                st, _ = status(r, r) if False else (("set aside" if set_aside(r) else "running"), None)
                rows.append((r, "—", "—", "—", "—", st))
            else:
                rows.append((r, "—", "—", "—", "—", "queued"))
    trs = ""
    for run, level, vision, wall, split, result in rows:
        trs += (f"<tr><td><a href=\"#{html.escape(run.replace('/','-'))}\">{html.escape(run)}</a></td>"
                f"<td>{html.escape(level)}</td><td>{html.escape(vision)}</td><td>{html.escape(wall)}</td>"
                f"<td>{html.escape(split)}</td><td>{html.escape(result)}</td></tr>")
    return ("<h2 id=\"summary\">Summary · one row per arm (newest first)</h2>"
            "<div class=card><p class=run>wall from run.json wall_s; model → rest in min from the metrics pair "
            "(delta model_duration, same data collect.py reads; rest = wall − model). "
            "Score from collect.py where available.</p><div class=twrap><table><thead><tr>"
            "<th>run</th><th>level</th><th>vision</th><th>wall min</th><th>model → rest min</th><th>result</th></tr></thead>"
            f"<tbody>{trs}</tbody></table></div></div>")
def slug(title):
    return "g-" + re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40]
def build():
    ordered = list(reversed(GROUPS))  # newest first
    toc = "<nav class=toc><a href=\"#recent\">Recent</a><a href=\"#summary\">Summary</a><a href=\"#previews\">Previews</a>"
    for title, _runs, _what in ordered:
        toc += f"<a href=\"#{slug(title)}\">{html.escape(title[:46])}</a>"
    toc += "</nav>"
    body = notes_html() + summary_html() + previews_html()
    for title, runs, what in ordered:
        cards = ""
        for r in runs:
            for arm_dir in sorted(glob.glob(os.path.join(CAP, r, "*/run.json"))):
                arm = os.path.basename(os.path.dirname(arm_dir))
                cards += card(r, arm)
                if os.path.exists(os.path.join(CAP, r, arm, "pass1", "run.json")):
                    cards += card(r, arm, "pass1")
            if not glob.glob(os.path.join(CAP, r, "*/run.json")):
                st, cls = ("set aside", "setaside") if set_aside(r) else \
                          (("running", "running") if os.path.isdir(os.path.join(CAP, r)) else ("queued", "queued"))
                cards += (f"<div class=card id=\"{html.escape(r.replace('/','-'))}\"><h3>{html.escape(r)} "
                          f"<span class=\"chip {cls}\">{html.escape(st)}</span></h3><p class=run>{html.escape(st)}…</p></div>")
        inner = f"<p class=run>{html.escape(what)}</p><div class=grid>{cards}</div>"
        if is_newest(title):
            body += f"<h2 id=\"{slug(title)}\">{html.escape(title)}</h2><div class=card>{inner}</div>"
        else:
            body += (f"<details><summary><h2 style=\"display:inline\">{html.escape(title)}</h2></summary>"
                     f"{inner}</details>")
    page = f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>pi vs DSH — Inkling 3D Coder (v2)</title>
<style>:root{{--bg:#f6f7f9;--fg:#1b1f24;--card:#fff;--mut:#6a737d;--ac:#2f6fed;--bd:#dde1e6}}
@media(prefers-color-scheme:dark){{:root{{--bg:#12151a;--fg:#e6e9ee;--card:#1b2027;--mut:#8b95a1;--ac:#7aa7ff;--bd:#2c333c}}}}
body{{margin:0;padding:16px;background:var(--bg);color:var(--fg);font:15px system-ui,sans-serif;max-width:1200px;margin:auto}}
h1{{font-size:20px}}h2{{font-size:16px;margin:24px 0 8px}}h3{{font-size:14px;margin:0 0 8px}}small{{color:var(--mut);font-weight:400}}
.toc{{position:sticky;top:0;z-index:10;display:flex;gap:4px;flex-wrap:wrap;background:var(--bg);padding:8px 0;border-bottom:1px solid var(--bd);margin:0 -16px;padding-left:16px;padding-right:16px}}
.toc a{{background:var(--card);border:1px solid var(--bd);border-radius:999px;padding:2px 10px;font-size:12px;text-decoration:none}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(340px,100%),1fr));gap:12px}}
.card{{background:var(--card);border:1px solid var(--bd);border-radius:8px;padding:12px}}
details.card,details{{background:var(--card);border:1px solid var(--bd);border-radius:8px;padding:12px;margin:4px 0}}
details>summary{{cursor:pointer;padding:4px 0}}
.stats{{display:flex;flex-wrap:wrap;gap:12px}}.stats div{{display:flex;flex-direction:column}}.stats b{{font-size:16px}}.stats span{{color:var(--mut);font-size:11px}}
figure{{margin:8px 0}}video{{width:100%;max-height:220px;background:#000;border-radius:4px}}img{{max-width:100%}}figcaption{{color:var(--mut);font-size:11px}}.files{{font-size:12px;word-break:break-all}}.th{{display:flex;gap:6px;flex-wrap:wrap}}.th img{{width:150px;border-radius:4px;border:1px solid var(--bd)}}
a{{color:var(--ac)}}.run{{color:var(--mut)}}p{{margin:8px 0}}
.chip{{display:inline-block;font-size:11px;font-weight:700;border-radius:999px;padding:1px 8px;border:1px solid var(--bd);vertical-align:middle}}
.chip.running{{color:#92400e;background:#fde68a}}.chip.finished{{color:#065f46;background:#a7f3d0}}.chip.timeout{{color:#9a3412;background:#fed7aa}}.chip.failed{{color:#7f1d1d;background:#fecaca}}.chip.setaside{{color:#4c1d95;background:#ddd6fe}}.chip.queued{{color:var(--mut);background:var(--card)}}
.twrap{{overflow-x:auto}}table{{border-collapse:collapse;font-size:13px;width:100%}}th,td{{border:1px solid var(--bd);padding:6px 8px;text-align:left;white-space:nowrap}}th{{background:var(--bg)}}</style>
<h1>pi harness vs DSH, Inkling 3D Coder <small>v2 reorganized · does not replace t27-report.html</small></h1><p class=run>Auto-refreshes every 30 s (paused while a video plays) · updated {time.strftime('%H:%M:%S')}</p>{toc}{body}<script>setInterval(()=>{{if(![...document.querySelectorAll('video')].some(v=>!v.paused))location.reload()}},30000)</script></html>"""
    tmp = OUT + ".tmp"; open(tmp, "w").write(page); os.replace(tmp, OUT)
if __name__ == "__main__":
    if "--once" in sys.argv: build()
    else:
        while not os.path.exists(os.path.join(ROOT,"bench-runs/capability/.stop-report")):
            build(); time.sleep(15)
        build()
