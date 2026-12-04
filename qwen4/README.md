# Qwen4 comparison

This folder compares Qwen4-35B-A3B against Inkling 2 Mini 3D Coder on the same machine,
the same harnesses and the same tasks. Start here, then read the plan, then the measured
results.

- Same harnesses: pi (first pass) and DSH (on the arms it can drive; to be settled after
  the pi results).
- Same tasks: the five tasks listed in [PLAN.md](PLAN.md), run in the same order.
- Same budget-clock settings and caps as the Inkling runs.
- One run per task per harness per effort. No repeats to chase a better score. Rule and
  caps are in [PLAN.md](PLAN.md).

Two scores are reported for every run, never merged: the local checker pass count and a
by-eye note from real screenshots. See [PLAN.md](PLAN.md) section 5 and
[results/byeye.md](results/byeye.md).

## Hardware

All lines in this section are read from [FACTS.md](FACTS.md). Nothing here is a new
local measurement.

- Two AMD Radeon AI PRO R9700 cards, 32 GB each, RDNA 4, gfx1201, Vulkan/RADV.
- About 120 GB system RAM.
- Both models fit on one R9700 card.
- Inkling runs on one R9700 through Loom. Qwen runs through llama.cpp Vulkan through the
  separate upstream build. This difference is a caveat, not a fix.

## Model in five lines

Lines 1 to 5 are read from the Hugging Face model card, the ggml-org GGUF card, and the
llama.cpp git log. See [FACTS.md](FACTS.md). They are not measured here.

1. Release: Qwen/Qwen4-35B-A3B on Hugging Face, created 2026-12-03, Apache-2.0,
   image-text-to-text, architecture tag `qwen4_moe`.
2. Size: 35B parameters, 3B activated per token, plus a 20B n-gram embedding table and a
   2B MTP head; BF16 safetensors total about 56.8B parameters.
3. Layout: 40 layers; 256 routed experts, 8 active plus 1 shared; hidden dim 2048;
   Qwen Sparse Attention with 16 Q heads, 2 KV heads, head dim 256, indexer budget 512
   blocks or 2048 tokens; 4-branch gated residual; n-gram embeddings (10,000,000 entries)
   at layer 2.
4. Context and reasoning: 1,048,576 tokens natively; reasoning effort `off`, `low`,
   `high` (default) or `xhigh`; recommended thinking sampling is temp 1.0, top_p 0.95,
   top_k 20.
5. File used here: `Qwen4-35B-A3B-Q4_K_M.gguf`, 36.0 GB on disk, about 21.9 GB resident;
   the 14.1 GB per-layer n-gram table stays on disk under lazy mode; KL divergence
   against BF16 is 0.1252 for Q4_K_M (card number); optional MTP head uses Q4_K_M with
   draft settings.

## How to run it

All commands run from the project folder. The steps below are the verified ones: each
script and its setup are recorded in [results/setup-log.md](results/setup-log.md) and
[results/speed.md](results/speed.md). Do not start, stop or touch any server, GPU
service, bench or background job that another agent is using; start the server with the
script below and stop it the same way.

1. **Server** — `bash qwen4/scripts/start-qwen4.sh [unit-name]`
   Starts llama-server as a transient user unit (default `qwen4-bench`) with
   `-ngl 99 -c 131072 -fa on --jinja --reasoning-effort low`, sampling temp 1.0 /
   top_p 0.95 / top_k 20, one slot, mmproj loaded, and waits until it answers on port
   18497 (defaults; `Q4_PORT`, `Q4_DEVICE` and `Q4_CTX` change the port, GPU and
   context). Stop it with `systemctl --user stop <unit-name>`. Setup-log: came up in
   about 12 s; Vulkan1 used 26.9 GB during a 100K-token request.
2. **Smoke test** — `python3 qwen4/scripts/smoke.py [port=18497] [long_tokens=100000]`
   Text, per-request reasoning effort, image, tool call, and long context. Writes JSON
   lines to stdout; save them under `qwen4/results/`. Setup-log: text works, image
   describes the red square and blue circle, tool call returns `tool_calls`, needle at
   about 21K and 107K tokens passes.
3. **Speed** — `python3 qwen4/scripts/depth-curve.py <port> <model-id> <label> [depths]`
   Streaming request, unique filler so no prefix cache, 128 generated tokens, greedy,
   reasoning off. Default depths are 100, 8000, 32000, 64000, 120000. Writes JSON lines.
   Raw files are `depth-curve-qwen4.jsonl` and `depth-curve-inkling.jsonl` in
   [results/](results/).
4. **One bench run** — `bash qwen4/scripts/run-qwen4-bench.sh <label> <arm> <variant> <effort> <cap_s>`
   Arms are `lighthouse`, `shader_cottage`, `shader_space`, `voxel_vision` and
   `pagoda_showpiece` (anything run_pi.sh knows). Variant `S4r` is floor2 plus v1 text,
   the like-for-like setting for the Inkling T47-T49 runs; `S4v2` is the intended new
   wording. Effort is `low` or `high`. The script starts the server if it is not up,
   then runs pi through `bench-suite-local/run_pi.sh`.
5. **First batch (pi, low)** — `bash qwen4/scripts/run-qwen4-batch1.sh A|B`
   Chain A on port 18497 (Vulkan1): lighthouse, shader cottage, shader space, voxel
   pagoda at low with caps 1200, 1200, 1200 and 1800 s. Chain B on port 18498 (Vulkan0):
   dusk-pagoda showpiece at low then high, cap 3600 s. `DRY_RUN=1` prints the plan.
6. **Second batch (pi, high)** — `bash qwen4/scripts/run-qwen4-batch2.sh`
   The same four tasks at high with more generous caps: shader space, lighthouse and
   shader cottage at 1800 s, voxel pagoda at 2700 s. `DRY_RUN=1` prints the plan.

Harness wiring: pi uses `configs/pi-models.json` (port 18497, model id
`qwen4-35b-a3b`); a first pi lighthouse run wrote a page and looked at it within two
minutes, so tool calls and image reads work through pi (setup-log). DSH patch
`configs/qwen4-low.cordis.yml` composes (`dsh --dump-config`); no DSH task run yet.

## Folder layout

- `qwen4/scripts/` — launcher scripts for this comparison, kept on the pattern of
  `experiments/run-t49-ratio.sh`: `start-qwen4.sh`, `smoke.py`, `depth-curve.py`,
  `run-qwen4-bench.sh`, `run-qwen4-batch1.sh`, `run-qwen4-batch2.sh`, plus the
  `run-qwen4-server.sh` the start script launches, `collect.sh` and
  `start-loom-bench2.sh`.
- `qwen4/configs/` — `pi-models.json` for pi and `qwen4-low.cordis.yml` for DSH.
- `qwen4/results/` — run outputs, logs and checked scores, including
  [setup-log.md](results/setup-log.md), [speed.md](results/speed.md),
  [runs-low.md](results/runs-low.md), [byeye.md](results/byeye.md) and the short filled
  table [RESULTS.md](results/RESULTS.md).
- `qwen4/README.md` — this file.
- `qwen4/PLAN.md` — the step-by-step comparison plan.
- `qwen4/RESULTS-TEMPLATE.md` — empty tables to fill in as runs finish.
- `qwen4/NOTES.md` — running notes.
- `qwen4/FACTS.md` — the only source of model facts for this folder. Do not invent
  other facts.

## Status

Source files are named next to each line. Anything marked running was still in progress
when [runs-low.md](results/runs-low.md) was written; do not invent its results.

- Setup done, server up, smoke passing: [results/setup-log.md](results/setup-log.md).
- Speed measured (one pass per depth): [results/speed.md](results/speed.md).
- Five pi low runs done: lighthouse, shader cottage, shader space, voxel pagoda and
  dusk-pagoda showpiece (see [runs-low.md](results/runs-low.md) and
  [byeye.md](results/byeye.md); short table in [results/RESULTS.md](results/RESULTS.md)).
- High effort running: showpiece at high, and shader space, lighthouse, voxel pagoda
  and shader cottage at high with more generous caps (runs-low.md).
- DSH: patch composes, no DSH task run yet (setup-log.md).

## Caveats

- Inkling runs on a hand-tuned runtime (Loom) in its own quantisation. Qwen runs through
  llama.cpp Vulkan in a standard Q4_K_M GGUF.
- Speed differences mix runtime and model. Quality differences mix model and quantisation.
- One run per cell, so treat differences of a few percent as noise (speed.md).
- The checker cannot see content. A checker pass count is not a quality score; by-eye
  notes from real screenshots are the quality record, and the two are never merged.
- Inkling reference numbers quoted in this folder come from [FACTS.md](FACTS.md) (about
  27 GiB resident at 128K, decode about 108 tok/s median, first token 0.42 s, cached
  32K prefix 0.40 s versus 7.7 s cold, cold 120K prefill about 40 s). Per-depth Inkling
  numbers in [speed.md](results/speed.md) were measured with the same depth-curve script
  on the same machine class.

## Why this is not on Loom

Qwen is not on Loom. Loom-serve has no models built in; each model is a Loom program
written for its architecture (`.loom`/`.loombc`). No program exists for Qwen4, and the
architecture (Gated DeltaNet, sparse-attention indexer, n-gram embeddings,
hyper-connection residuals) would need new work. A Loom port is a separate decision for
the owner. Source: [FACTS.md](FACTS.md).
