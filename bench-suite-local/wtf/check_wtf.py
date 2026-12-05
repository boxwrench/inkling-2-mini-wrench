#!/usr/bin/env python3
"""Grader for the WTF index task (hidden from the model). Usage: check_wtf.py <work_dir> [--ref]
Computes the reference answers from <work_dir>/data (frozen files) by the dictionary's rules, then checks
answers.json, story.html (rendered in headless Chrome: charts, interactivity, headline numbers) and README.md.
--ref prints the reference answers as JSON and exits."""
import csv, json, re, subprocess, sys, datetime as dt, http.server, threading, socketserver, functools, shutil, os
from pathlib import Path

def reference(data):
    D = lambda s: dt.date.fromisoformat(s)
    d0, d1 = D("2026-06-01"), D("2026-12-04"); days = [d0 + dt.timedelta(i) for i in range((d1 - d0).days + 1)]
    btc = {r["timestamp_utc"][:10]: float(r["price_usd"]) for r in csv.DictReader(open(data / "btc_usd_coingecko.csv")) if r["timestamp_utc"].endswith("00:00:00")}
    rl = {r["date"]: r for r in csv.DictReader(open(data / "ddr5_ramlist.csv"))}
    rr = {r["date"]: r for r in csv.DictReader(open(data / "ddr5_ramradar.csv")) if r["ram_type"] == "DDR5" and r["form_factor"] == "DIMM"}
    wm = {}
    for r in csv.DictReader(open(data / "real_wages_bls_CES0500000013.csv")):
        if r["period"].startswith("M") and r["period"] != "M13" and re.fullmatch(r"[0-9.]+", r["value_1982_84_dollars"]): wm[(int(r["year"]), int(r["period"][1:]))] = float(r["value_1982_84_dollars"])
    latest = max(wm)
    wage = lambda d: wm.get((d.year, d.month), wm[latest] if (d.year, d.month) > latest else None)
    B = [btc[d.isoformat()] for d in days]; R = [float(rl[d.isoformat()]["ddr5_price_per_gb"]) for d in days]; W = [wage(d) for d in days]
    idx = [(b / B[0] + r / R[0] + w / W[0]) / 3 * 100 for b, r, w in zip(B, R, W)]
    peak, mdd = B[0], 0.0
    for b in B: peak = max(peak, b); mdd = max(mdd, (peak - b) / peak * 100)
    pc = lambda a, b: (b - a) / a * 100
    imax = max(range(len(idx)), key=lambda i: (idx[i], -i)); imin = min(range(len(idx)), key=lambda i: (idx[i], i))
    e = d1.isoformat()
    return {"btc_start_usd": B[0], "btc_end_usd": B[-1], "btc_change_pct": pc(B[0], B[-1]), "btc_max_drawdown_pct": mdd,
            "ddr5_start_per_gb": R[0], "ddr5_end_per_gb": R[-1], "ddr5_change_pct": pc(R[0], R[-1]),
            "ddr5_32gb_kit_end_usd": float(rl[e]["ddr5_32gb_median"]),
            "ddr5_flat_days": sum(1 for a, b in zip(R, R[1:]) if a == b),
            "ddr5_tracker_gap_pct_end": pc(R[-1], float(rr[e]["median_price_per_gb"])),
            "real_wage_start": W[0], "real_wage_latest": W[-1], "real_wage_change_pct": pc(W[0], W[-1]),
            "wtf_index_end": idx[-1], "wtf_index_max": idx[imax], "wtf_index_max_date": days[imax].isoformat(),
            "wtf_index_min": idx[imin], "wtf_index_min_date": days[imin].isoformat()}

def close(k, got, want):
    if isinstance(want, str): return got == want
    if not isinstance(got, (int, float)) or isinstance(got, bool): return False
    if k == "ddr5_flat_days": return int(got) == want
    return abs(got - want) <= max(0.005 * abs(want), 0.02)

def render(d):
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(d))
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(d))); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        out = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox",
                              "--virtual-time-budget=8000", "--dump-dom", f"http://127.0.0.1:{srv.server_address[1]}/story.html"],
                             capture_output=True, text=True, timeout=120).stdout
    finally: srv.shutdown()
    return out

def main():
    d = Path(sys.argv[1]); ref = reference(d / "data")
    if "--ref" in sys.argv: print(json.dumps(ref, indent=1)); return
    res = {}; ok = lambda k, v, note="": (res.__setitem__(k, bool(v)), print(f"  {k}: {'pass' if v else 'FAIL'}{(' ('+note+')') if note else ''}"))
    print(f"wtf checks for {d}")
    try: ans = json.load(open(d / "answers.json"))
    except Exception as ex: ans = {}; print(f"  answers.json unreadable: {ex}")
    for k, want in ref.items():
        got = ans.get(k); ok(f"answer_{k}", close(k, got, want), f"got {got!r}, want {round(want, 4) if not isinstance(want, str) else want}")
    dom = render(d) if (d / "story.html").is_file() else ""
    ok("story_exists", bool(dom))
    charts = len(re.findall(r"<svg\b", dom, re.I)) + len(re.findall(r"<canvas\b", dom, re.I))
    ok("four_charts", charts >= 4, f"{charts} svg/canvas elements after render")
    ok("interactive", bool(re.search(r'<input\b|<select\b|<button\b|type="range"', dom, re.I)), "an input, select or button in the rendered page")
    ok("no_network", not re.search(r'(src|href)="https?://(?!127\.0\.0\.1)', open(d / "story.html").read() if (d / "story.html").is_file() else "", re.I), "no remote scripts or styles")
    txt = re.sub(r"<[^>]+>", " ", dom)
    def shown(v, places=(0, 1, 2)):
        return any(re.search(r"(?<![\d.])" + re.escape(f"{v:.{p}f}").replace(r"\-", "[-−]?") + r"(?![\d])", txt.replace(",", "")) for p in places)
    for k in ("btc_change_pct", "ddr5_change_pct", "wtf_index_end"):
        v = ans.get(k)
        ok(f"story_shows_{k}", isinstance(v, (int, float)) and (shown(v) or shown(abs(v))), "headline number from answers.json appears in the page text")
    rd = (d / "README.md").read_text(errors="ignore").lower() if (d / "README.md").is_file() else ""
    ok("readme", bool(rd))
    probs = {"intraday row": r"intraday|00:00|last row|partial", "flat ramlist days": r"flat|unchanged|stale|repeat|same as the (previous|day before)",
             "tracker disagreement": r"ramradar", "preliminary wage": r"prelim", "monthly wages": r"monthly"}
    hit = [n for n, p in probs.items() if re.search(p, rd)]
    ok("readme_names_problems", len(hit) >= 3, f"{len(hit)}/5 named: {', '.join(hit)}")
    n = sum(res.values()); print(f"wtf-check: {'PASS' if n == len(res) else 'FAIL'} {n}/{len(res)}")
    json.dump(res, open(d / "wtf_checks.json", "w"), indent=1)

main()
