# T3 — Does Loom reuse the prefix across turns?

Measured directly on the production endpoint `127.0.0.1:8094` (GPU 0, 128K card,
preset `chat` / DSpark depth 1, temperature 0, streaming). Raw files are under
`benchmarks/results/loom-rt/T3/`. No configs were edited.

The production unit was stopped and restarted with the same unit name and
environment between tests to clear the prefix cache. The paired 8K/32K run
(`run3`) and the isolated 32K run were each taken on a freshly booted service;
the 503 runs were taken on a freshly booted service as well. The service was
left running on 8094.

## TTFT table

| Request | Prompt tokens | `cached_tokens` | TTFT (s) | Note |
|---|---:|---:|---:|---|
| 8K A (cold seed) | 7,952 | 0 | 3.419 | first request after boot |
| 8K B = A + 300-token tail | 8,232 | 6,144 | 0.554 | prefix reused |
| 8K cold (different first line) | 8,230 | 0 | 1.847 | cold reference |
| 32K A (isolated, cold seed) | 31,562 | 0 | 8.471 | |
| 32K B = A + 300-token tail | 31,849 | 30,720 | 0.400 | prefix reused |
| 32K cold (different first line) | 31,864 | 0 | 7.703 | cold reference |
| 32K B after the 8K pair | 32,299 | 2,048 | 7.290 | cache polluted by the 8K pair |
| 32K A-again (reseed) | 32,016 | 2,048 | 7.323 | |
| 32K A-edit (one system line changed) | 32,017 | 0 | 7.823 | cache invalidated |

Sources: `prefix-reuse-run3.json` (8K pair, 32K-after-8K, system edit),
`32k-fresh/32k-fresh.json` (isolated 32K pair), `run3.log`, `32k-fresh.log`.

## Cache-hit behaviour

- The cache is block-based with 2,048-token blocks; `cached_tokens` is always a
  multiple of 2,048.
- On a fresh service the whole complete prefix is reused: 8K → 6,144 cached,
  32K → 30,720, 100K → 98,304, 120K → 118,784. TTFT falls from seconds to
  0.4–0.8 s.
- The cache has limited capacity and is order-dependent. After the 8K pair had
  filled it, the following 32K pair matched only 2,048 tokens and B's TTFT was
  7.29 s (no better than the 7.81 s cold request). The isolated 32K pair on a
  fresh service matched 30,720 tokens and TTFT was 0.40 s. So an earlier large
  prefix can crowd out a later one.
- Changing one early system line invalidates the cache completely
  (`cached_tokens` 0, full 7.82 s prefill). A compaction or prompt edit should
  be treated as a cold request.
- A large-prefix reuse is also what makes the next large unrelated request
  fail: at 120K the retained checkpoint is pinned, and a new unrelated 120K
  request gets HTTP 503. At 100K the same sequence does not 503.

## 503 reproduction

| Step | Prompt tokens | `cached_tokens` | TTFT (s) | Result |
|---|---:|---:|---:|---|
| 100K needle | 99,485 | 0 | 31.793 | 200 |
| 100K probe (max_tokens 1) | 99,485 | 98,304 | 0.648 | 200 |
| 100K followup | 99,503 | 98,304 | 0.679 | 200 |
| 100K distinct (unrelated) | 99,481 | 0 | — | **200, no 503** |
| 120K needle | 119,651 | 0 | 40.882 | 200 |
| 120K probe (max_tokens 1) | 119,651 | 118,784 | 0.628 | 200 |
| 120K followup | 119,669 | 118,784 | 0.669 | 200 |
| 120K distinct attempt 0 | 119,647 | — | — | **503** |
| 120K distinct retry 1 s | 119,647 | — | — | **503** |
| 120K distinct retry 2 s | 119,647 | — | — | **503** |
| 120K distinct retry 4 s | 119,647 | — | — | **503** |
| small "Say hi" | 17 | 0 | 0.084 | 200 |
| 120K distinct after small | 119,647 | 0 | 41.136 | 200 |

- Error body: `RESOURCE_EXHAUSTED` — "retained state leaves insufficient
  completion capacity; release a checkpoint, lower max_tokens, or use elastic
  backing with a larger memory budget".
- The 1/2/4 s retry loop did not recover: four attempts over 8.12 s all
  returned 503. A small request released the checkpoint, and the large request
  then succeeded as a cold prefill (41.1 s). From the first 503 to the
  successful response was 49.1 s, dominated by the cold prefill.
- Sources: `503-100k/503-100k.json`, `503-recover/503-recover.json`,
  `503-100k.log`, `503-recover.log`.

## What DSH should do

- Prefix reuse is real and worth keeping: at 32K it cuts TTFT from ~7.7 s to
  ~0.4 s, and at 120K from ~40 s to ~0.7 s. Keep sending the whole session
  prefix; do not trim it.
- The cache is small and order-dependent. Avoid switching between large
  unrelated prompts in one session; an earlier large prefix can crowd out a
  later one and silently turn a would-be cache hit into a full prefill.
- A 503 is not fixed by retrying the same large request with 1/2/4 s backoff
  (four attempts over 8 s all failed). On 503, send a small request (a tiny
  ping is enough) to release the retained checkpoint, then retry the large
  request. Lowering `max_tokens` is suggested by the error but did not help
  here: the failing request already used `max_tokens: 1`.
- The 503 appeared at 120K but not at 100K. With `contextWindow` 131,072, DSH
  sessions can reach the danger zone; treat 503 as expected above ~100K and
  use the small-request release rather than a plain retry loop.

## Raw files

- `benchmarks/results/loom-rt/T3/prefix-reuse-run3.json`, `prompts-run3/`,
  `run3.log` — 8K pair, 32K-after-8K, 32K system edit.
- `benchmarks/results/loom-rt/T3/32k-fresh/32k-fresh.json`, `32k-fresh.log` —
  isolated 32K pair on a fresh service.
- `benchmarks/results/loom-rt/T3/503-100k/`, `503-100k.log` — 100K sequence, no
  503.
- `benchmarks/results/loom-rt/T3/503-recover/503-recover.json`,
  `503-recover.log` — 120K sequence, 503 and recovery.
- `benchmarks/results/loom-rt/T3/prefix_reuse.py` — measurement script.
- `benchmarks/results/loom-rt/T3/metrics-before-restart.txt`,
  `metrics-after-t3.txt`, `gpu-before-restart.txt`, `gpu-after-t3.txt`,
  `final-model.json`, `final-reply.json` — service and GPU state.
