# T16 — Stage 1: Paiton against the Coder (GPU 1)

Done 2026-12-01 21:16–21:55. GPU 1 only; `inkling-loom-coder.service`, port 8094 and GPU 0
untouched throughout. Paiton was already up (`paiton-bench-run.service`, container `paiton-bench`,
port 8195, W3 v1.3.0), so T16 steps 1–2 were skipped as instructed. The Scope cut was followed
exactly: level check, one `compare.py` run plus one cold 32K TTFT, `lighthouse` (cap 900 s),
`bl_t1` (cap 600 s), `bl_fix` (hard cap 900 s), all at `low`; no `high`, no other arms, no
`fast`/`default` modes. No `/tmp` use — every scratch file is under
`benchmarks/results/loom-rt/T16/`. T21 and T18 were not started. Paiton was stopped afterwards.

## Step 3 — level check (proxy not needed)

`bench-suite/models/paiton-low.cordis.yml` and `paiton-high.cordis.yml` were made from
`inkling-coder-low/high.cordis.yml` with `baseURL` `http://127.0.0.1:8195/v1`, model id
`inkling-2-mini`, and `maxTokens: 16384` (production's value; `contextWindow` left at 65536).
Both pass `dsh --profile headless --patch FILE --dump-config` (exit 0).

Same math prompt through headless DSH, 96-token copies of the patches:

| level | thinking chars | output tokens | end |
| --- | ---: | ---: | --- |
| low | 69 | 56 | completed |
| high | 247 | 96 | max-tokens |

The lengths are not equal, so the level reaches Paiton and the proxy was **not** needed. DSH
sends top-level `reasoning_effort` only (T9's stub log: body keys `max_tokens`, `messages`,
`model`, `reasoning_effort`, `store`, `stream`, `stream_options`[, `tools`]; no
`chat_template_kwargs`), and Paiton honors it. Raw: `benchmarks/results/loom-rt/T16/level/`.

## Step 4 — speed

`benchmarks/compare.py http://127.0.0.1:8195` (1,930 prompt / 256 output, median of 3):

| metric | Paiton | Coder (E013) |
| --- | ---: | ---: |
| decode tok/s (median) | 160.38 | 110.1 |
| time to first token (median) | 0.347 s | 0.414 s |

Trials 160.38 / 168.74 / 153.29 tok/s; TTFT 0.347 / 0.347 / 0.348 s. The vision check also
passed (`red, blue`). Paiton is 1.46x the Coder's matched decode and 0.067 s faster to first
token.

One cold 32K prompt (distinct prefix, vLLM `/tokenize` fit, measured cold): **5.99 s** TTFT at
32,023 prompt tokens. The Coder's nearest matching figure is T3's isolated 32K cold of 7.703 s
on the 128K production build (different rig). Raw: `benchmarks/results/loom-rt/T16/cold32k.json`.

## Step 5 — arms at `low` (label `paiton-w3-low`)

| arm | score | wall | output tok | tools | continues | prompt med | prompt max | retries |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| lighthouse | 8/8 | 149 s | 23,062 | 33 | 0 | 25,370 | 41,745 | 0 |
| bl_t1 | 23/24 | 228 s | 21,851 | 41 | 0 | 19,972 | 41,620 | 0 |
| bl_fix | 1/2 | 595 s | 38,616 | 90 | 5 | 44,614 | 89,967 | 0 |

- **lighthouse**: checker 8/8 (all seven checks pass; 23.7 ms/frame; `sky_darkens` true). Coder:
  8/8 in 304 s. Screenshots for Claude's visual review are in the run dir
  (`lighthouse_frame_5s/60s/120s.png`, drag/zoom frames).
- **bl_t1**: 23/24, failing the same check as the Coder (`Plinth 4x4x1 at (0,0,0.5)`). Coder:
  23/24 in 96 s.
- **bl_fix**: 1/2 — `fixed.blend` never written. It hit `max-tokens` five times (continues
  exhausted) and exited 1 at 595 s. Coder: 1/2 in 2,094 s. No `llm/retry` events.
- **decode tok/s**: no per-arm server snapshot was captured, so the collector reports `—`. The
  matched-shape number is 160.4 tok/s. Paiton's server log during the arms shows speculative
  decoding (DFlash2): mean acceptance length ~3.5–4.6, draft acceptance ~63–91%, accepted
  throughput ~32–127 tok/s during `bl_fix`, prefix cache hit rate ~94.8–96.5%. Cumulative at
  stop: 85,126 generation tokens, 6.77 M prompt tokens, 6.54 M prefix-cache hits, 168 `stop` +
  17 `length` requests. DSH reports `cacheReadTokens` 0 for vLLM, so the collector's cache% is
  0.0%; the server's own prefix cache hit rate is ~95%.

## Shutdown

`systemctl --user stop paiton-bench-run.service`; `docker ps` empty; unit inactive; GPU 1 at
60 MB (< 2 GiB); GPU 0 unchanged (~27.2 GB). Raw: `gpu-before-stop.txt`, `gpu-after-stop.txt`.

## Artifacts and one harness note

- Run dirs: `bench-runs/capability/paiton-w3-low-20261201-2121/lighthouse`,
  `...-20261201-2131/bl_t1`, `...-20261201-2141/bl_fix`.
- The `bl_fix` unit exited 2 with `run_capability.sh: line 111: unexpected EOF while looking for
  matching '"'` **after** the arm had completed and graded; the script's mtime is 21:51:45 (a
  concurrent edit took it from 107 to 115 lines). `lighthouse` and `bl_t1` units exited 0. The
  arm results are unaffected. Not fixed (out of scope).
- Ledger: E027/E028 were already used by T17/T22, so T16's entries are E029–E032.

Stopping after these notes.
