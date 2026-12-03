#!/usr/bin/env python3
"""Sample a Loom /metrics endpoint into a timestamped JSONL file.

  python3 bench-suite-local/loom_metrics.py http://127.0.0.1:18495/metrics OUT.jsonl [interval_s]
"""
import json
import re
import sys
import time
import urllib.request

COUNTER_RE = re.compile(
    r'^loom_serve_model_observation_total\{[^}]*field="([^"]+)"[^}]*\}\s+([0-9.]+)\s*$', re.M)


def snapshot(url):
    with urllib.request.urlopen(url, timeout=5) as r:
        text = r.read().decode('utf-8', 'replace')
    return {f: float(v) for f, v in COUNTER_RE.findall(text)}


def main():
    url, out = sys.argv[1], sys.argv[2]
    interval = float(sys.argv[3]) if len(sys.argv) > 3 else 15.0
    while True:
        t = time.time()
        try:
            counters = snapshot(url)
        except Exception as exc:
            counters = {'error': str(exc)}
        with open(out, 'a') as f:
            f.write(json.dumps({'t': t, 'counters': counters}) + '\n')
        time.sleep(interval)


if __name__ == '__main__':
    main()
