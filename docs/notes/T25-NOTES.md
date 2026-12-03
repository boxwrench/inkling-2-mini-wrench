# T25 — Collector: waste and real-session stats (CPU only)

Done 2026-12-01. `bench-suite-local/collect.py`; notes here. No GPU, no service
(`inkling-loom-coder.service` untouched), no `.loom` file, no `*/hidden/*`. The only
external read was `~/.dsh/sessions/**` (the allowlist). Raw outputs under
`benchmarks/results/loom-rt/T25/`.

## What changed

`bench-suite-local/collect.py` keeps every existing column and adds:

| Column | Source |
| --- | --- |
| `retr` (bench) | Count of `llm/retry` events in the DSH session log named by `run.json` `session`, found under `~/.dsh/sessions/*/<session-id>/session.v4.jsonl.zstd` (`find_session_file`, `retries_from_session`). |
| `waste` (bench) | `(delta decode_tokens + delta prefill_tokens)` from the arm's `metrics_before.txt` / `metrics_after.txt` pair, divided by the output tokens DSH logged (`out tok`, sum of `usage.outputTokens` over `status`/`step_end`). `—` when there is no metrics pair or no output. |
| `prompt med`, `prompt max`, `cache%` (bench) | Per-step prompt tokens = `inputTokens + cacheReadTokens` from the arm's `status`/`step_end` usage (`prompt_stats_from_events`); `cache%` = `sum(cacheReadTokens) / sum(prompt)` over the same steps. |
| `steps`, `prompt med`, `prompt max`, `cache%`, `retr`, `out/step` (sessions) | From `step/end`, `assistant/message` usage, `llm/retry` and `assistant/message` output tokens in the session log (`session_row`). |

`--dsh-sessions` now scans `~/.dsh/sessions/*/` whose **directory name** contains
`harness-workspace` or `inkling-2-mini-3d-coder` (this project's paths only), instead of
T11's "model id contains `inkling-2-mini-3d-coder`" filter. The owner's `/ai/github`
film session is therefore no longer included. Bench sessions under
`--home-boxwrench-bench-iso-*` are not matched and are reached through `run.json`.

When both bench arms and sessions are collected, two tables are printed (bench columns,
then session columns); each table keeps its existing columns.

`bench-suite-local.patch`'s `collect.py` hunk was regenerated. `patch -p1` from a fresh
`bench-suite/` copy reproduces `bench-suite-local/collect.py` byte-for-byte (checked).

## Waste ratio

`waste = (Δ decode_tokens + Δ prefill_tokens) / DSH output tokens`. The numerator is the
server-side work recorded by Loom during the arm; the denominator is the useful output
DSH logged. A clean arm is around 1–3 (initial prefill plus draft overhead); a retry-heavy
arm is far higher.

| arm | Δ decode | Δ prefill | server total | DSH out | waste |
| --- | ---: | ---: | ---: | ---: | ---: |
| `bl_fix` | 142,213 | 255,712 | 397,925 | 4,657 | **85.45** |
| `bl_t1` | 7,701 | 5,375 | 13,076 | 8,027 | 1.63 |
| `lighthouse` | 22,627 | 10,027 | 32,654 | 12,633 | 2.58 |

`bl_fix` matches E023/T17: 5 retries of step 23, each ending `TRANSPORT: terminated`
after ~303 s; the server decoded 142,213 and prefilled 255,712 tokens while DSH logged
only 4,657 output tokens.

## Tests

1. **Three low-run arms** (`benchmarks/results/loom-rt/T25/low-run-arms.md`):

   | run | arm | score | wall | out tok | dec tok/s | retr | waste | prompt med | prompt max | cache% |
   | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
   | inkling-coder-low-20261201-1240 | bl_fix | 1/2 | 34.9m | 4,657 | 76.6 | 5 | 85.45 | 40,364 | 45,099 | 95.0% |
   | inkling-coder-low-20261201-1240 | bl_t1 | 23/24 | 1.6m | 8,027 | 103.2 | 0 | 1.63 | 12,158 | 20,373 | 95.9% |
   | inkling-coder-low-20261201-1240 | lighthouse | 8/8 | 5.1m | 12,633 | 83.3 | 0 | 2.58 | 20,086 | 23,798 | 96.8% |

   Median prompts 12.2K / 20.1K / 40K and cache share 95.0–96.8% reproduce the review's
   12.2K, 20.1K, 40K and 95–97%. `bl_fix` prompt max 45,099 equals T17's step-22 context.
2. **Reference arms** (`reference.md`): existing columns unchanged (24/24, 10/10, 7/7;
   wall, out tok, tools). `retr` 0 (their `run.json` has no `session`), `waste` `—` (no
   metrics pair), prompt/cache populated (86.8–88.7% cache).
3. **T11 fixture**: still 125.0 dec tok/s, 2/3 score, 2 continues, `medium` from
   `model.cordis.yml` when `run.json` has no `effort`; `retr` 0 (`session-x` not found).
4. **`--dsh-sessions`** (`dsh-sessions.md`): 41 sessions under the project paths.
   - 13 sessions have retries, 61 `llm/retry` events in total. 12 of them exhausted all
     5 retries with 0 output tokens (the `TRANSPORT: terminated` pattern from T17/T22);
     one (`T17/slow-work`) has 1 retry and 0 steps.
   - 5 sessions have more than one step. The only long interactive one is
     `harness-workspace/t22/L5` (`session-40d85037…`): 27 steps, 6,362 output tokens,
     236 out/step, median prompt 66,856, max 73,498, cache 96.3%, 1 continue.
   - The `t22/A/B/C/L0` sessions are the 300 s timeout probes: 1 step each, 9,455 prompt,
     16,384 or 49,152 output (hit `maxTokens`), cache 0–21.6%.
   - The 27 sessions in the project root are 1-step smoke checks (21–96 output tokens,
     ~9,400 prompt, 21.8% cache).
   - Max prompt across all sessions: 73,498; max out/step: 49,152.

Stopping here.
