#!/usr/bin/env python3
"""Attach per-arm Loom decode tok/s to bench runs from a metrics timeline.

  python3 bench-suite-local/arm_metrics.py RUN_ROOT TIMELINE.jsonl

For each arm directory under RUN_ROOT with a run.json, take the timeline samples
nearest the arm's start/end epochs, write metrics_before.txt and metrics_after.txt
next to the run (the form bench-suite-local/collect.py reads), and print one row.
"""
import json
import pathlib
import sys


def load_timeline(path):
    rows = []
    for line in pathlib.Path(path).read_text(errors='replace').splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


def nearest(rows, t):
    return min(rows, key=lambda r: abs(r['t'] - t))


def fmt(counters):
    return '\n'.join(
        f'loom_serve_model_observation_total{{field="{k}"}} {v}'
        for k, v in sorted(counters.items()) if k != 'error')


def main():
    root, timeline = pathlib.Path(sys.argv[1]), load_timeline(sys.argv[2])
    for arm in sorted(p for p in root.iterdir() if p.is_dir()):
        rj = arm / 'run.json'
        if not rj.exists():
            continue
        r = json.loads(rj.read_text())
        b, a = nearest(timeline, r['start']), nearest(timeline, r['end'])
        (arm / 'metrics_before.txt').write_text(fmt(b['counters']) + '\n')
        (arm / 'metrics_after.txt').write_text(fmt(a['counters']) + '\n')
        cb, ca = b['counters'], a['counters']
        dt = ca.get('decode_tokens', 0) - cb.get('decode_tokens', 0)
        dd = ca.get('model_duration', 0) - cb.get('model_duration', 0)
        dec = f'{dt / (dd / 1e9):.1f}' if dt > 0 and dd > 0 else '-'
        print(f"{r['arm']}\t{r['wall_s']}s\tout={r.get('continues', 0)}cont\tdec={dec} tok/s\t"
              f"decode_tokens={dt:.0f}\tmodel_duration={dd / 1e9:.1f}s")


if __name__ == '__main__':
    main()
