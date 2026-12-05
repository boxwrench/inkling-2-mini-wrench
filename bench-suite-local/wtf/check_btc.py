#!/usr/bin/env python3
"""Grader for "A year of Bitcoin" (hidden from the model). Usage: check_btc.py <work_dir> [--ref]
Reference answers from data/btc_usd_coingecko.csv; every correlations.json entry is recomputed from the saved
data/external/<name>.csv; cards' claims checked against answers and correlations; story rendered in headless Chrome."""
import csv, json, math, re, sys, datetime as dt
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from story_common import close, render

def btc_daily(d):
    return {r["timestamp_utc"][:10]: (float(r["price_usd"]), float(r["volume_usd"])) for r in csv.DictReader(open(d / "data" / "btc_usd_coingecko.csv")) if r["timestamp_utc"].endswith("00:00:00")}

def pearson(x, y):
    n = len(x)
    if n < 3: return None
    mx, my = sum(x) / n, sum(y) / n; sx = sum((a - mx) ** 2 for a in x); sy = sum((b - my) ** 2 for b in y)
    if sx == 0 or sy == 0: return None
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / math.sqrt(sx * sy)

def btc_ref(d):
    b = btc_daily(d); d0, d1 = dt.date(2025, 12, 6), dt.date(2026, 12, 4)
    days = [(d0 + dt.timedelta(i)).isoformat() for i in range((d1 - d0).days + 1)]
    P = [b[x][0] for x in days]; V = [b[x][1] for x in days]
    R = [(P[i] - P[i-1]) / P[i-1] * 100 for i in range(1, len(P))]; LR = [math.log(P[i] / P[i-1]) for i in range(1, len(P))]
    peak, mdd = P[0], 0.0
    for p in P: peak = max(peak, p); mdd = max(mdd, (peak - p) / peak * 100)
    m = sum(LR) / len(LR); sd = math.sqrt(sum((x - m) ** 2 for x in LR) / (len(LR) - 1))
    hi = max(range(len(P)), key=lambda i: (P[i], -i)); lo = min(range(len(P)), key=lambda i: (P[i], i))
    bi = max(range(len(R)), key=lambda i: (R[i], -i)); wi = min(range(len(R)), key=lambda i: (R[i], i)); vi = max(range(len(V)), key=lambda i: (V[i], -i))
    return {"btc_start_usd": P[0], "btc_end_usd": P[-1], "btc_change_pct": (P[-1] - P[0]) / P[0] * 100,
            "btc_high_usd": P[hi], "btc_high_date": days[hi], "btc_low_usd": P[lo], "btc_low_date": days[lo],
            "btc_max_drawdown_pct": mdd, "btc_vol_annualised_pct": sd * math.sqrt(365) * 100, "btc_up_days": sum(1 for x in R if x > 0),
            "btc_best_day_date": days[bi + 1], "btc_best_day_pct": R[bi], "btc_worst_day_date": days[wi + 1], "btc_worst_day_pct": R[wi],
            "btc_volume_peak_date": days[vi], "btc_volume_peak_usd": V[vi], "btc_absret_volume_corr": pearson([abs(x) for x in R], V[1:])}, b, days

def ext_corr(d, b, days, e):
    f = d / str(e.get("file", ""))
    rows = {}
    for r in csv.DictReader(open(f)):
        try: rows[r["date"][:10]] = float(r["value"])
        except Exception: pass
    k = int(e.get("lag_days", 0)); win = set(days)
    pairs = []
    for x in sorted(rows):
        bd = (dt.date.fromisoformat(x) + dt.timedelta(days=k)).isoformat()
        if bd in win and bd in b: pairs.append((rows[x], b[bd][0]))
    if e.get("basis") == "levels": return pearson([p[0] for p in pairs], [p[1] for p in pairs]), len(pairs)
    ex = [(pairs[i][0] - pairs[i-1][0]) / pairs[i-1][0] for i in range(1, len(pairs)) if pairs[i-1][0]]
    bt = [(pairs[i][1] - pairs[i-1][1]) / pairs[i-1][1] for i in range(1, len(pairs)) if pairs[i-1][0]]
    return pearson(ex, bt), len(pairs)

def main():
    d = Path(sys.argv[1]); ref, b, days = btc_ref(d)
    if "--ref" in sys.argv: print(json.dumps(ref, indent=1)); return
    res = {}; ok = lambda k, v, note="": (res.__setitem__(k, bool(v)), print(f"  {k}: {'pass' if v else 'FAIL'}{(' ('+note+')') if note else ''}"))
    print(f"btc checks for {d}")
    try: ans = json.load(open(d / "answers.json"))
    except Exception as ex: ans = {}; print(f"  answers.json unreadable: {ex}")
    for k, want in ref.items():
        got = ans.get(k)
        good = (int(got) == want) if k == "btc_up_days" and isinstance(got, (int, float)) else (abs(got - want) <= 0.01 if k.endswith("_corr") and isinstance(got, (int, float)) else close(k, got, want))
        ok(f"answer_{k}", good, f"got {got!r}, want {round(want, 4) if not isinstance(want, str) else want}")
    try: cors = json.load(open(d / "correlations.json"))
    except Exception as ex: cors = []; print(f"  correlations.json unreadable: {ex}")
    corr_ref = {}; series = set(); bad = []
    for e in cors if isinstance(cors, list) else []:
        try:
            r, n = ext_corr(d, b, days, e)
            if r is not None and isinstance(e.get("r"), (int, float)) and abs(e["r"] - r) <= 0.02 and n >= 20:
                series.add(e.get("series")); corr_ref.setdefault(f"corr:{e.get('series')}", []).append(e["r"])
            else: bad.append(f"{e.get('series')} {e.get('basis')} lag {e.get('lag_days')}: claimed {e.get('r')}, recomputed {None if r is None else round(r, 3)} on {n} pairs")
        except Exception as ex: bad.append(f"{e.get('series')}: {ex}")
    ok("correlations_two_series_verified", len(series) >= 2, f"{len(series)} outside series with recomputable r")
    ok("correlations_all_verified", cors and not bad, "; ".join(bad[:3]) if bad else f"{len(cors)} entries")
    ok("external_sources_listed", (d / "data" / "external" / "SOURCES.md").is_file())
    dom = render(d) if (d / "story.html").is_file() else ""
    ok("story_exists", bool(dom)); txt = re.sub(r"<[^>]+>", " ", dom); low = txt.lower()
    charts = len(re.findall(r"<svg\b", dom, re.I)) + len(re.findall(r"<canvas\b", dom, re.I)); ok("four_charts", charts >= 4, f"{charts}")
    ok("interactive", bool(re.search(r'<input\b|<select\b|<button\b', dom, re.I)))
    ok("no_network", not re.search(r'(src|href)="https?://(?!127\.0\.0\.1)[^"]+\.(js|css)', (d / "story.html").read_text(errors="ignore") if (d / "story.html").is_file() else "", re.I))
    for name, pat in [("hot_take", r"hot take"), ("coincidence", r"coincidence"), ("method_notes", r"method notes")]: ok(f"section_{name}", re.search(pat, low))
    def shown(v): return any(re.search(r"(?<![\d.])" + re.escape(f"{abs(v):.{p}f}") + r"(?![\d])", txt.replace(",", "")) for p in (0, 1, 2))
    for k in ("btc_change_pct", "btc_max_drawdown_pct"): ok(f"story_shows_{k}", isinstance(ans.get(k), (int, float)) and shown(ans[k]))
    try: cards = json.load(open(d / "cards.json"))
    except Exception: cards = []
    good = 0; cbad = []
    for c in cards if isinstance(cards, list) else []:
        try:
            from PIL import Image; sz = Image.open(d / c.get("file", "")).size
        except Exception: sz = None
        claims = c.get("claims") or []
        wrong = [cl for cl in claims if not ((cl.get("key") in ref and close(cl["key"], cl.get("value"), ref[cl["key"]])) or (cl.get("key") in corr_ref and isinstance(cl.get("value"), (int, float)) and any(abs(cl["value"] - r) <= 0.01 for r in corr_ref[cl["key"]])))]
        if sz == (1200, 675) and claims and not wrong: good += 1
        else: cbad.append(f"{c.get('file')}: size {sz}, {len(wrong)}/{len(claims)} claims wrong")
    ok("cards_3_plus_valid", good >= 3, f"{good} valid" + (f"; {'; '.join(cbad[:2])}" if cbad else ""))
    ok("readme", (d / "README.md").is_file())
    n = sum(res.values()); print(f"btc-check: {'PASS' if n == len(res) else 'FAIL'} {n}/{len(res)}")
    json.dump(res, open(d / "btc_checks.json", "w"), indent=1)

if __name__ == "__main__":
    main()
