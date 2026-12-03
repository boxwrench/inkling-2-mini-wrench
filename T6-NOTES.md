# T6 — Remove the 503 at ~120K

Question: does a larger Loom memory budget (or elastic backing) remove
`RESOURCE_EXHAUSTED` when an unrelated ~120K request follows a retained 120K
checkpoint, at no cost to speed?

Setup: GPU 1, device `amdgpu://id/000000e200000081013dbf7dd7035513`, 128K card
(`model-rdna4-markers-128k.json`), preset `chat` (DSpark depth 1), temperature 0,
port 18494, transient unit `inkling-loom-exp`. GPU 1 showed 1.90 GiB used at the
start, below the 2 GiB stop threshold. Production (`inkling-loom-coder.service`,
GPU 0, port 8094) was not touched. Raw files are under
`benchmarks/results/loom-rt/T6/`.

The 120K sequence is T3's: a 119,651-token needle request, a 1-token probe, a
256-token follow-up on the same prefix, then an unrelated 119,647-token request
with 1/2/4 s retries, a small "Say hi", and the unrelated request again.

## Step 1 — default `INKLING_LOOM_MEMORY=28gib`: 503 reproduced

| Step | Prompt tokens | `cached_tokens` | TTFT (s) | Result |
|---|---:|---:|---:|---|
| needle | 119,651 | 0 | 45.842 | 200 |
| probe (max_tokens 1) | 119,651 | 118,784 | 0.642 | 200 |
| followup | 119,669 | 118,784 | 0.665 | 200 |
| distinct attempt 0 | 119,647 | — | — | **503** |
| distinct retry 1 s | 119,647 | — | — | **503** |
| distinct retry 2 s | 119,647 | — | — | **503** |
| distinct retry 4 s | 119,647 | — | — | **503** |
| small "Say hi" | 17 | 0 | 0.079 | 200 |
| distinct after small | 119,647 | 0 | — | 200 (cold prefill) |

Error body: `RESOURCE_EXHAUSTED` — "retained state leaves insufficient completion
capacity; release a checkpoint, lower max_tokens, or use elastic backing with a
larger memory budget". Peak VRAM 29.16 GiB used / 2.70 GiB free; after the run
24.77 GiB used / 7.09 GiB free.

## Step 2 — `INKLING_LOOM_MEMORY=30gib`: no 503

Fresh boot with `--setenv=INKLING_LOOM_MEMORY=30gib`, same sequence:

| Step | Prompt tokens | `cached_tokens` | TTFT (s) | Result |
|---|---:|---:|---:|---|
| needle | 119,651 | 0 | 40.444 | 200 |
| probe (max_tokens 1) | 119,651 | 118,784 | 0.637 | 200 |
| followup | 119,669 | 118,784 | 0.675 | 200 |
| distinct attempt 0 | 119,647 | 0 | — | **200** (cold prefill, 40.4 s) |
| small "Say hi" | 17 | 0 | 0.140 | 200 |
| distinct after small | 119,647 | 2,048 | — | 200 |

The unrelated 120K request now succeeds on the first attempt; no
`RESOURCE_EXHAUSTED` and no retry loop. The elastic-backing option was not
needed, so it was not tried.

## Step 3 — winning setting (`30gib`)

- Peak VRAM during the long run: 28.84 GiB used / 3.02 GiB free. After the run:
  28.84 GiB used / 3.02 GiB free (retained 120K checkpoint). Keeps well over
  1 GiB free.
- Matched speed (fresh 30gib boot, `benchmarks/compare.py`, depth 1, median of
  3): **109.36 tok/s**, TTFT **0.412 s**. Within 5% of 110 tok/s. Vision probe
  answered "red, blue".
- 120K sequence succeeds without a 503.

## Recommendation

Apply `INKLING_LOOM_MEMORY=30gib` to production
(`inkling-loom-coder.service`) and nothing else. The 2 GiB budget increase
removes the ~120K `RESOURCE_EXHAUSTED` with no measurable speed cost and keeps
~3 GiB free after the long run.

## Raw files

- `benchmarks/results/loom-rt/T6/503-recover-28gib/` — 28gib reproduction
  (503 on all four retries).
- `benchmarks/results/loom-rt/T6/503-recover-30gib/` — 30gib run (no 503).
- `benchmarks/results/loom-rt/T6/speed-30gib.json`, `speed-30gib.log` — matched
  speed on a fresh 30gib boot.
- `benchmarks/results/loom-rt/T6/gpu-before.txt`, `gpu-before-30gib.txt`,
  `gpu-after.txt` — GPU 1 VRAM.
- `benchmarks/results/loom-rt/T6/systemd-run-*.txt`, `model-30gib.json` — unit
  and model state.
- `benchmarks/results/loom-rt/T6/prefix_reuse.py`, `t6_503_recover.py` —
  measurement scripts (T3 copies pointed at GPU 1 / port 18494).
