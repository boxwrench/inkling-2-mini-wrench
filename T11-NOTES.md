# T11 — Bench results collector (CPU only)

Done 2026-12-01. `bench-suite-local/collect.py`; notes here; ledger E024. No GPU, no
`inkling-loom-coder.service`, no `.loom` file, no `*/hidden/*` file was touched. The
collector only reads run directories, DSH session logs, and the user journal (via
`analyze.py`).

## What it does

```
python3 bench-suite-local/collect.py bench-runs/ [more dirs or session files...]
python3 bench-suite-local/collect.py --dsh-sessions
```

With no arguments it collects `bench-runs/`. Each path may be a run root, one arm
directory, or a DSH session directory/file. Output is one markdown table:

| run | arm | model | level | score | wall | out tok | tools | cont | dec tok/s |
|---|---|---|---|---|---|---|---|---|---|
| reference | bl_fix | ernie55-htr-v2 | — | 10/10 | 41.9m | 60493 | 78 | 0 | — |
| reference | bl_t1 | ernie55-htr-v2 | — | 24/24 | 5.6m | 11370 | 18 | 0 | — |
| reference | cad_sc_t1 | ernie55-htr-v2 | — | 7/7 | 19.6m | 28985 | 54 | 0 | — |

## Column sources

| Column | Source |
| --- | --- |
| `run` | Arm directory's parent name (run root). For a raw DSH session, the session's `cwd`. |
| `arm` | `run.json` `arm`, else the directory name. For a session, the DSH session id. |
| `model` | `run.json` `label`. For a session, `request/header` `config.model` (fallback `config.provider`). |
| `level` | `run.json` `effort`; if absent, `reasoningEffort:` in the run root's `model.cordis.yml`; else `—`. For a session, `request/header` `config.reasoningEffort`. |
| `score` | First `N/M passed` in `grade_after_look.log`, then `grade.log`, then `grade.local.log`; else `passed`/`total` from a `*_checks.json` (CAD/Blender grader output, and the future lighthouse checker). Else `—`. |
| `wall` | `run.json` `wall_s` via `analyze.analyse()` (`wall_min`). For a session, first-to-last event `time`. |
| `out tok` | Sum of `usage.outputTokens` over `status`/`step_end` events in `events*.jsonl` — the same source as `bench-suite/capability/results/collect.py`. For a session, sum of `data.usage.outputTokens` over `assistant/message` events. |
| `tools` | `analyze.analyse()` `tool_calls` (count of `tool_call` events inside steps). For a session, count of `tool/call` events. |
| `cont` | `run.json` `continues`. For a session, count of `agent/inbox/spliced` inserts whose text contains `continue` (the runner resumes with `Continue.`). |
| `dec tok/s` | From a Loom `/metrics` before/after pair next to the arm: `delta(decode_tokens) / delta(model_duration)` in `loom_serve_model_observation_total`. Else `—`. |

Reuse: `bench-suite-local/analyze.py` is imported for wall time and tool calls (it also
writes `<arm>/metrics.json`, its normal output). `output_tokens` mirrors the existing
`bench-suite/capability/results/collect.py`. `checks.py` is not reused: it computes
contamination and video checks, which are not among the requested columns.

## Decode tok/s convention (for T10)

The collector looks in each arm directory for a pair of files whose names contain
`metric` and `before`/`after` (for example `loom-metrics-before.txt` and
`loom-metrics-after.txt`, or T3-style `metrics-before.txt` / `metrics-after.txt`), and
reads `loom_serve_model_observation_total{field="decode_tokens"}` and
`...{field="model_duration"}` (nanoseconds) from both. It also accepts
`loom_metrics.json` / `metrics.snapshot.json` with `{"before": ..., "after": ...}`.
`decode_tokens / model_duration` is decode tokens per model-second; `model_duration`
includes prefill, so for a prefill-heavy arm this is a lower bound. With only one
snapshot there is no delta and the column is `—`.

## Tests

1. `python3 bench-suite-local/collect.py bench-runs/reference/` — table above. Scores
   match Nimo's `grade.log` (24/24, 10/10, 7/7). `level` is `—` because the reference
   `run.json` predates the `effort` field and the reference arms carry no
   `model.cordis.yml`; RUNNING.md records them as low.
2. `python3 bench-suite-local/collect.py --dsh-sessions` — scans
   `~/.dsh/sessions/*/*/session.v4.jsonl.zstd`, peeks at `request/header`, and keeps
   sessions whose model id contains `inkling-2-mini-3d-coder` (this project's model;
   0.97 s, 580 session files). Three sessions match:

| run | arm | model | level | score | wall | out tok | tools | cont | dec tok/s |
|---|---|---|---|---|---|---|---|---|---|
| /ai/github | session-f695b937-a0da-45da-978f-444547a38c32 | inkling-2-mini-3d-coder | high | — | 60.2m | 92228 | 104 | 5 | — |
| /tmp/inkling-dsh-check.TuOpHs | session-669a46f0-2e8d-49e4-aded-a20568091d67 | inkling-2-mini-3d-coder | low | — | 0.1m | 64 | 1 | 0 | — |
| /tmp/loom-dsh-smoke-XXtxQ1 | session-1d2123be-682a-437a-91f6-0c9eee08f551 | inkling-2-mini-3d-coder-loom | low | — | 0.0m | 63 | 1 | 0 | — |

   The two `/tmp` sessions are this project's DSH smoke checks; the `/ai/github`
   session is the owner's voxel-film task on the same model. Passing the two `/tmp`
   session directories explicitly gives the same two rows. Sessions have no grader, so
   `score` is `—`; `cont` 5 on the film session is its five `Continue.` resumes.
3. Fixture `benchmarks/results/loom-rt/T11/fixture/` (synthetic arm with a
   `loom-metrics-before.txt` / `loom-metrics-after.txt` pair, delta 500 decode tokens
   over 4 s) reports `125.0` dec tok/s, `2/3` score, `2` continues, and the `medium`
   level from `model.cordis.yml` when `run.json` has no `effort`.

`bench-suite-local.patch` now also carries the new `collect.py` (verified: `patch -p1`
from a fresh `bench-suite/` copy reproduces `bench-suite-local/` exactly, ignoring
`__pycache__`).

Stopping here.
