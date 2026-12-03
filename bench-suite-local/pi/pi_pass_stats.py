#!/usr/bin/env python3
"""Totals from a pi session JSONL for one arm dir, as a single JSON object.

  python3 bench-suite-local/pi/pi_pass_stats.py <arm-dir> [--skip-steps N]

Wraps collect.pi_stats so the runner and the notes read the same numbers. `--skip-steps N`
drops the first N assistant messages, which is how run_pi.sh REVISE mode splits a continued
session: pass 1 is measured on the pass1 snapshot, pass 2 on the continued session with the
pass-1 step count skipped. Prints steps (assistant messages), tool calls, output tokens and
the per-step prompt/cache columns. No service or GPU is touched.
"""
import argparse
import json
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import collect  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("arm_dir")
    ap.add_argument("--skip-steps", type=int, default=0)
    args = ap.parse_args()
    out, tools, prompts, cache_reads, steps = collect.pi_stats(
        pathlib.Path(args.arm_dir), args.skip_steps
    )
    if prompts:
        row = {
            "steps": steps,
            "tools": tools,
            "out": out,
            "prompt_med": statistics.median(prompts),
            "prompt_max": max(prompts),
            "cache_pct": 100.0 * sum(cache_reads) / sum(prompts),
        }
    else:
        row = {"steps": steps, "tools": tools, "out": out,
               "prompt_med": None, "prompt_max": None, "cache_pct": None}
    print(json.dumps(row))


if __name__ == "__main__":
    sys.exit(main())
