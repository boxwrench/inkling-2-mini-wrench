# Camera clearance check for a delivered .blend (run: blender -b scene.blend -P camera_check.py -- out.json).
# Samples every 6th frame of the scene range; for each camera that is active on that frame, casts a 9x5 grid of
# rays through the view. Flags a frame when 70%+ of rays hit one object closer than 1.5 m (camera inside or
# pressed against geometry), and names the object. Informational: it does not see what the final film shows.
import bpy, sys, json
from mathutils import Vector
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "camera_check.json"
markers = sorted(((m.frame, m.camera) for m in sc.timeline_markers if m.camera), key=lambda t: t[0])
def cam_at(f):
    c = sc.camera
    for mf, mc in markers:
        if mf <= f: c = mc
    return c
flags = []; n = 0
for f in range(sc.frame_start, sc.frame_end + 1, 6):
    sc.frame_set(f); cam = cam_at(f)
    if cam is None: continue
    n += 1; dg = bpy.context.evaluated_depsgraph_get()
    mw = cam.matrix_world; o = mw.translation
    fr = [mw @ v for v in cam.data.view_frame(scene=sc)]  # tr, br, bl, tl
    hits = {}
    for i in range(9):
        for j in range(5):
            u, v = (i + 0.5) / 9, (j + 0.5) / 5
            top = fr[3].lerp(fr[0], u); bot = fr[2].lerp(fr[1], u); p = bot.lerp(top, v)
            ok, loc, nor, idx, ob, _ = sc.ray_cast(dg, o, (p - o).normalized(), distance=1.5)
            if ok: hits[ob.name] = hits.get(ob.name, 0) + 1
    if hits:
        name, k = max(hits.items(), key=lambda t: t[1])
        if k >= 0.7 * 45: flags.append({"frame": f, "camera": cam.name, "object": name, "share": round(k / 45, 2)})
json.dump({"frames_checked": n, "flagged": flags}, open(out, "w"), indent=1)
print(f"camera-check: {n} frames checked, {len(flags)} flagged" + (f" (first: frame {flags[0]['frame']} inside/against {flags[0]['object']})" if flags else ""))
