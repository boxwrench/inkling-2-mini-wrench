#!/usr/bin/env python3
"""T39d: derive per-run messages/tool calls/tokens/cache/decode/time split."""
import json, glob, re, os, sys
C_RE = re.compile(r'^loom_serve_model_observation_total\{[^}]*field="([^"]+)"[^}]*\}\s+([0-9.]+)\s*$', re.M)
def ctr(p): return {f: float(v) for f, v in C_RE.findall(open(p, errors="replace").read())}
def report(label, arm):
    sess = glob.glob(os.path.join(arm, "sessions/*.jsonl"))[0]
    msgs, tools, out, inp, cache = 0, 0, 0, 0, 0
    ev = []
    for line in open(sess, errors="replace"):
        try: j = json.loads(line)
        except: continue
        if j.get("type") != "message": continue
        m = j.get("message") or {}
        ts = (m.get("timestamp") or j.get("timestamp") or 0)
        if isinstance(ts, str):
            import datetime; ts = int(datetime.datetime.fromisoformat(ts.replace("Z","+00:00")).timestamp()*1000)
        if m.get("role") == "assistant":
            u = m.get("usage") or {}; out += u.get("output",0) or 0
            inp += u.get("input",0) or 0; cache += u.get("cacheRead",0) or 0
            for b in m.get("content") or []:
                if isinstance(b,dict) and b.get("type")=="toolCall": tools += 1
            ev.append(("assistant", ts)); msgs += 1
        elif m.get("role") == "toolResult":
            ev.append(("toolResult", ts)); msgs += 1
    cr = cache/(inp+cache) if (inp+cache) else 0
    b, a = os.path.join(arm,"metrics_before.prom"), os.path.join(arm,"metrics_after.prom")
    dt = da = 0; dec = "—"
    if os.path.exists(b) and os.path.exists(a):
        cb, ca = ctr(b), ctr(a)
        dt = ca.get("decode_tokens",0)-cb.get("decode_tokens",0); da = ca.get("model_duration",0)-cb.get("model_duration",0)
        dec = f"{dt/(da/1e9):.1f}" if dt>0 and da>0 else "—"
    model_s = tool_s = 0
    for i in range(len(ev)-1):
        gap = (ev[i+1][1]-ev[i][1])/1000
        if ev[i][0]=="toolResult": model_s += gap
        elif ev[i][0]=="assistant": tool_s += gap
    print(f"{label}: msgs={msgs} tools={tools} out={out} cache={cr*100:.1f}% dec={dec}tok/s model={model_s/60:.1f}m tool={tool_s/60:.1f}m")
for lbl, arm in [
 ("t37-low","bench-runs/capability/t37-gd-t3-low/gd_t3"),
 ("t37-vision","bench-runs/capability/t37-gd-t3-low-vision/gd_t3"),
 ("t38-gd","bench-runs/capability/t38-gd-t3-kit-low-vision/gd_t3"),
 ("t38-bl","bench-runs/capability/t38-bl-t3-kit-low-vision/bl_t3"),
 ("t40-gd","bench-runs/capability/t40-gd-t3-low-vision-fixed/gd_t3")]:
    report(lbl, arm)
