# Wrench: a custom-build workflow for Inkling 2 Mini

<p align="center">
  <img src="docs/assets/readme/lighthouse-hero.gif" alt="A striped lighthouse on a rocky island: the beam sweeps the sea as the sky moves from sunset to night and back" width="720">
</p>
<p align="center"><sub>A lighthouse the model wrote from one plain-language brief (a single Three.js HTML file, <a href="https://boxwrench.github.io/inkling-2-mini-wrench/assets/lh-high/index.html">open it live</a>). Time-lapse of one sunset-to-night cycle, recorded from the page. High reasoning effort, 776 s, passes all 8 automatic checks.</sub></p>

**Results and demos:** https://boxwrench.github.io/inkling-2-mini-wrench/ (best output, plus the recent runs compared).

## Speed on one GPU

Measured on one **AMD Radeon AI PRO R9700** (RDNA4, 32 GB) with AMD's Loom runtime, a 128K-token context and the merged-adapter card. One run per row; sources are in the [ledger](LOOM-LEDGER.md).

| What | Result | Source |
| --- | --- | --- |
| Decode, short prompt (1,930 in / 256 out) | **108 tok/s** median (merged-adapter card, 108.15); the plain Coder measured 108.8 to 110.1 | [speed json](benchmarks/results/loom-rt/T36/speed-merged-pi-card.json), E013 |
| First token, short prompt | **0.42 s** | same |
| First token, cached prefix | 0.40 s on a 32K prompt that shared its prefix, against 7.7 s cold | E015 |
| Cold prefill, 120K tokens | 40.4 s (about 3,000 tok/s) | E013 |
| Inside a long agent session (median 81K-token prompt) | 63.7 tok/s blended (decode tokens over the server's busy time, which includes prefill), not pure decode | [T35 run](docs/notes/T35-NOTES.md) |

Tool time, not decode, dominates real runs: in the Godot runs the model itself used roughly 13 to 28 minutes of a 2-hour session ([T37 to T40 notes](T37-T40-NOTES.md)).

Unofficial build. Based on Inkling 2 Mini by Thinking Machines Lab, the CCORE Inkling 2 Mini 3D
Coder fine-tune and the harness-hub pi adapter. Not affiliated with or endorsed by Thinking Machines Lab, AMD or CCORE. The owner's build is **Inkling 2 Mini Wrenched**.

**Licence:** code Apache-2.0 ([LICENSE](LICENSE)); docs, notes and results CC BY 4.0 ([LICENSE-docs](LICENSE-docs)); third-party notices in [NOTICE.md](NOTICE.md). No model weights are in this repository.

## Qwen4-35B-A3B on the same machine and tasks

What this is is a comparison of Qwen4-35B-A3B against Inkling 2 Mini 3D Coder on one AMD
Radeon AI PRO R9700 each, 128K context, the same tasks, n=1 per cell. Qwen4 runs through
llama.cpp Vulkan as Q4_K_M; Inkling runs through Loom. Every number below comes from
[qwen4/results](qwen4/results/) and LOOM-LEDGER.md (the Inkling figures are from earlier ledger rows).

**The model in five lines** (source: [qwen4/FACTS.md](qwen4/FACTS.md)):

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
5. File used here: `Qwen4-35B-A3B-Q4_K_M.gguf` from `ggml-org/Qwen4-35B-A3B-GGUF`,
   36.0 GB on disk, about 21.9 GB resident; the 14.1 GB per-layer n-gram table stays on
   disk under llama.cpp lazy mode; KL divergence against BF16 is 0.1252 for Q4_K_M.
   See [qwen4/results/setup-log.md](qwen4/results/setup-log.md) for the file on disk.

Speed (one R9700 each, same script, 128 generated tokens, greedy, reasoning off, cold
prompt of that length; source: [qwen4/results/speed.md](qwen4/results/speed.md)):

| Prompt tokens (about) | Inkling decode tok/s | Qwen4 decode tok/s | Inkling cold first token | Qwen4 cold first token |
|---|---|---|---|---|
| near 0 (150) | 115.0 | 75.5 | 0.15 s | 0.35 s |
| 9.5K | 102.1 | 73.7 | 2.11 s | 4.05 s |
| 37-38K | 72.8 | 73.4 | 9.26 s | 16.74 s |
| 74-76K | 61.6 | 67.9 | 21.73 s | 37.65 s |
| 120-124K | 46.5 | 63.8 | 42.27 s | 69.19 s |

Reading it (from speed.md): Qwen's decode barely falls with context (about 75 to 64 tok/s
across the window); Inkling starts faster and falls to 46.5 tok/s at 124K; the lines
cross near 38K tokens, and at 120K Qwen decodes about 37% faster. Inkling's cold prefill
is about 1.6 to 2.1 times faster at every depth (for example 42 s against 69 s at 120K).
For an agent session that mostly sits between 50K and 100K context, decode is roughly
even to slightly in Qwen's favour and prefill favours Inkling; prompt caching reduces
how often prefill matters.

What Qwen4 made from the same one-paragraph briefs (low effort, one run each, each ended by itself; open them live on the [hosted page](https://boxwrench.github.io/inkling-2-mini-wrench/)):

| | |
|---|---|
| ![Lighthouse at sunset, Qwen4](docs/assets/qwen4/lighthouse-day.jpg) | ![Dusk pagoda showpiece, Qwen4](docs/assets/qwen4/showpiece-low.jpg) |
| Lighthouse: 585 s, checker 8/8 | Dusk pagoda showpiece: 2,266 s, checker 7/7 |
| ![Shader space scene, Qwen4](docs/assets/qwen4/space.jpg) | ![Shader coastal cottage, Qwen4](docs/assets/qwen4/cottage.jpg) |
| Fantasy space shader: 496 s, checker 7/7 | Coastal cottage shader: 736 s, checker 7/7 |

Tasks, pi at low (source: [qwen4/results/runs-low.md](qwen4/results/runs-low.md); checker
counts and by-eye notes are kept separate in [qwen4/results/byeye.md](qwen4/results/byeye.md)):

| Task | Qwen wall, checker | Inkling on the same brief |
|---|---|---|
| Lighthouse | 585 s, 8/8 | floor/status clock arms at low, 459 to 1,131 s, 7/8 or 8/8 (E057, E058) |
| Shader cottage | 736 s, 7/7 | 555 s 7/7 with no cottage in frame, and 1,113 s 6/7 with a plain box; no-clock cap 1,200 s 6/7 (E062) |
| Shader space | 496 s, 7/7 | 1,067 s 7/7 washed-out pink pattern, 1,156 s 7/7 ringed planet with ball-like islands, 382 s 4/7 black screen (E063) |
| Voxel pagoda | 833 s, 7/7 | earlier pair: low 187 s 4/7 and high 3,217 s 7/7 (E-rows for T36) |
| Dusk-pagoda showpiece | 2,266 s, 7/7 | low at cap 3,601 s 7/7, high 2,386 s 6/7, low with end-of-run lines 1,902 s 6/7 (E060, E061) |

Caveats, in plain terms: n=1 per cell, so treat differences of a few percent as noise
(speed.md). Inkling runs on a hand-tuned runtime (Loom) in its own quantisation; Qwen
runs through llama.cpp Vulkan in a standard Q4_K_M GGUF. Speed differences mix runtime
and model; quality differences mix model and quantisation (FACTS.md, speed.md).

Status: setup done and speed measured; the five pi low runs above are done. High-effort
and showpiece-high runs are still running and will be added here when they finish (see
runs-low.md).

Full detail: [qwen4/README.md](qwen4/README.md), [qwen4/results/](qwen4/results/).
Short results table: [qwen4/results/RESULTS.md](qwen4/results/RESULTS.md). Hosted page
with best output and runs compared: [this project on GitHub Pages](https://boxwrench.github.io/inkling-2-mini-wrench/)
(tab "Qwen4 vs Inkling" being added).

## What it makes

<table>
<tr>
<td width="50%"><img src="docs/assets/voxel-pagoda.jpg" alt="A voxel pagoda with blue tiled roofs at sunset"><br><sub><b>Voxel pagoda</b>: the model built, looked at and corrected a Three.js scene. High effort, 7/7 checks, 54 minutes. <a href="https://boxwrench.github.io/inkling-2-mini-wrench/">Video on the site.</a></sub></td>
<td width="50%"><img src="docs/assets/python-movie.jpg" alt="A pagoda silhouetted against a huge glowing sun with birds and petals"><br><sub><b>A 60-second film in plain Python</b>: frames, sky, birds and a generated soundtrack, 6/6 checks, 16 minutes at high effort.</sub></td>
</tr>
<tr>
<td width="50%"><img src="docs/assets/godot-pagoda.jpg" alt="A blocky character on a path to a five-tier voxel pagoda in Godot"><br><sub><b>A Godot game you can climb</b>: 7/7 checks, no script errors, once the harness showed the model its own errors.</sub></td>
<td width="50%"><img src="docs/assets/blender-night.jpg" alt="A five-tier pagoda with red railings and lanterns against a sunset sky"><br><sub><b>Blender look-dev</b>: a strong still. The run hit its time cap before rendering the video, which is why we are working on stopping behaviour.</sub></td>
</tr>
</table>

This folder is a working setup for running a customised **Inkling 2 Mini** on a local **AMD Loom**
server, optionally stacked with the **pi LoRA**, and for proving it works with a small bench. It is
not a product: it is the scripts, Loom cards, one patch and the measured notes from one machine.

**Who it is for:** someone with a supported AMD GPU (an RDNA4 Radeon AI PRO R9700 here) and ROCm
who wants to serve their own Inkling 2 Mini flavour and drive it from DSH or pi.

**The recipe in one paragraph:** get your flavour as **BF16 weights** (check with
`kit/scripts/check-flavour.py <owner/repo>` first; quantised-only releases cannot be converted), convert it to the 24-layer Loom NVFP4 GGUF
(`experiments/convert-loom-bf16.py`), optionally merge the pi adapter
(`experiments/convert-loom-bf16-pi.py`), write a Loom card, launch with
`experiments/run-loom-coder.sh` (`INKLING_LOOM_CONTEXT=128k-sampler`, `INKLING_LOOM_MEMORY=30gib`),
point DSH or pi at `http://127.0.0.1:8094/v1`, then run `kit/bench/check-install.sh`. The full
workflow with every command is [kit/README.md](kit/README.md); the licence provenance is
[PROVENANCE.md](PROVENANCE.md).

## Rendered scenes

| Scene | Preview | Generated HTML |
| --- | --- | --- |
| Gantry rebuilt from a [reference image](benchmarks/quality/gantry-reference.png) | [PNG](benchmarks/results/loom-coder-vision-16k/gantry-reference-preview.png) | [HTML](benchmarks/results/loom-coder-vision-16k/gantry-reference.html) |
| Cargo pad from a text prompt | [PNG](benchmarks/results/loom-coder-dspark-final-quality/cargo-pad-preview.png) | [HTML](benchmarks/results/loom-coder-dspark-final-quality/cargo-pad.html) |
| Beacon saved through a tool call | [PNG](benchmarks/results/loom-coder-dspark-final-quality/save-scene-preview.png) | [HTML](benchmarks/results/loom-coder-dspark-final-quality/save-scene.html) |

To interact with the scenes, run this from the project folder and open the [gantry in your browser](http://127.0.0.1:8097/loom-coder-vision-16k/gantry-reference.html).

```bash
python3 -m http.server 8097 --bind 127.0.0.1 --directory benchmarks/results
```

## Local endpoint

| Runtime | API base URL | Model ID | State |
| --- | --- | --- | --- |
| Loom + DSpark (production) | `http://127.0.0.1:8094/v1` | `inkling-2-mini-3d-coder-loom` | Persistent user unit `inkling-loom-coder.service`, GPU 0 |
| llama.cpp ROCm + DSpark (fallback) | `http://127.0.0.1:8093/v1` | `inkling-2-mini-3d-coder` | Stopped; start with `./run-rocm.sh`; DSH config `dsh-inkling-q4-fallback.yml` |

Production runs the `128k-sampler` card (`model-rdna4-markers-128k-sampler.json`) with a 131,072-token
context, DSpark depth 1, and `INKLING_LOOM_MEMORY=30gib`. DSH Web uses [dsh-inkling.yml](dsh-inkling.yml),
which points at this endpoint with `contextWindow` 131072, `maxTokens` 16384, and text and image input.
The earlier Q4 llama.cpp fallback (`dsh-inkling-q4-fallback.yml`, `run-rocm.sh`, port 8093) is stopped.
[Launcher](experiments/run-loom-coder.sh) · [Ledger](LOOM-LEDGER.md) · [Kit](kit/README.md)

## What we measured

Every row is a single run on the one machine below unless it says otherwise; raw files are under
`benchmarks/results/loom-rt/` and every run has an `E###` entry in [LOOM-LEDGER.md](LOOM-LEDGER.md).

| Question | Result | Source |
| --- | --- | --- |
| Decode ceilings (bandwidth 603 GB/s) | 2K depth 1: ceiling 175 tok/s vs 117.1 measured; 32K: 151 vs 82.4; 120K: ~105 vs 54.2 | [ROOFLINE.md](ROOFLINE.md) |
| Production matched speed (1,930 in / 256 out) | 110.1 tok/s, TTFT 0.414 s (E013); 109.36 tok/s, 0.412 s with 30 GiB (E017) | [Ledger](LOOM-LEDGER.md) |
| Sampler patch under sampling | +12.6-15.7% sampled decode; greedy text and sampled streams identical (E026) | [docs/notes/T14-NOTES.md](docs/notes/T14-NOTES.md) |
| Coder vs Paiton (w3, `low`) | Paiton 160.4 tok/s vs Coder 110.1; lighthouse 8/8 in 149 s vs 304 s; `bl_fix` fails 1/2 on both | [docs/notes/T16-NOTES.md](docs/notes/T16-NOTES.md) |
| DSH vs pi (stacked Coder, `low`) | lighthouse 8/8 in 830 s (DSH) vs 147 s (pi); voxel 6/7 in 108 s vs 67 s | [docs/notes/T27-NOTES.md](docs/notes/T27-NOTES.md) |
| pi 1.7.0 + merged adapter vs plain Coder, lighthouse at `high`, 32K output | adapter 8/8 in 12.9 min (66 steps, 50,093 out tok); plain Coder 8/8 in 45.0 min (cap hit, 151 steps) | [docs/notes/T28-NOTES.md](docs/notes/T28-NOTES.md) |
| Same stack, voxel pagoda, `low` vs `high` | `low` 6/7 in 58 s; `high` 7/7 in 23.7 min (1,424 s), visibly richer scene | [docs/notes/T29-NOTES.md](docs/notes/T29-NOTES.md) |
| Same stack, `low` vs `high` on the other arms | Blender pagoda generator `bl_t2`: 19/27 in 7.0 min vs 26/27 in 52.3 min. Blender dawn shot `bl_t3`: MP4 in 12.8 min vs no output at the 90 min cap (536 steps). Python movie: 6/6 in 2.2 min vs 6/6 in 16.5 min. CAD (`low` only): 18/24 on both OpenSCAD (3.5 min) and SolidCraft (12.8 min) | [T32](docs/notes/T32-NOTES.md) · [T33](docs/notes/T33-NOTES.md) · [T34](docs/notes/T34-NOTES.md) · [T35](docs/notes/T35-NOTES.md) |
| Throughput inside real pi sessions | Pure decode on the merged-adapter card: 108.15 tok/s median, first token 0.416 s (1,930 in / 256 out; the plain Coder measured 108.8-110.1). Inside a long session (`bl_t2` at `high`, median 81,534-token prompt) the collector reports 63.7 tok/s, but that divides decode tokens by the server's total busy time, which includes prefill, so it is a blended rate, not decode speed | [T36 speed](benchmarks/results/loom-rt/T36/speed-merged-pi-card.json) · [docs/notes/T35-NOTES.md](docs/notes/T35-NOTES.md) |
| Two-pass (low draft, then high revision) | built (`REVISE=1` in `run_pi.sh`), not run on real arms | [docs/notes/T29-NOTES.md](docs/notes/T29-NOTES.md) |

**What this is and is not.** A light exploratory process, not a formal benchmark: one run per
arm, one machine, one flavour. The adapter was trained on the base model and stacked on the Coder.
Pass counts come from generic checkers (and the owner's graders where wired), visual ratings are a
person's, the Blender graders are unverified on Blender 5.3, and the Python movie task is derived
from, not identical to, the owner's video brief. Read the numbers as "what is possible here".

## Tested on

- **GPU:** one Radeon AI PRO R9700 (32 GB, gfx1201 / RDNA4), ROCm, hrx-loom 0.2.0.
- **Model:** `ccore/Inkling-2-Mini-3D-Coder` (Apache-2.0), the 3D Coder flavour.
- **Adapter:** `harness-hub/Inkling-2-Mini-pi-adapted` (r=32, alpha=64), trained on the base model.
- **Not tested:** other GPUs, other Inkling flavours, other adapters. The RDNA4 attention port and
  the sampler patch are gfx12-specific. Numbers here are not a promise for another machine.

## Benchmark

Each endpoint ran on one Radeon AI PRO R9700. The rows below use the E010 matched shape of 1,930 prompt
tokens and 256 generated tokens per run. The card for each row is named in its label.

| Configuration | Decode | Time to first token | Source |
| --- | ---: | ---: | --- |
| llama.cpp ROCm Q4_K_M + DSpark depth 2 (previous setup, now the fallback) | 71.07 tok/s | 1.174 s | [Result](benchmarks/coder-rocm-dspark-depth2.json) |
| Loom + DSpark depth 1, earlier run | 109.28 tok/s | 0.414 s | [Result](benchmarks/results/loom-coder-dspark-markers.json) |
| Loom + DSpark depth 1, E010 median of three | 108.88 tok/s | 0.417 s | [E010](LOOM-LEDGER.md) · [Raw](benchmarks/results/loom-rt/S1-depth1-confirm.json) |
| Loom 128K card, depth 1 (E013) | 110.1 tok/s | 0.414 s | [E013](LOOM-LEDGER.md) |
| Loom 128K card, 30 GiB budget (E017) | 109.36 tok/s | 0.412 s | [E017](LOOM-LEDGER.md) · [Speed](benchmarks/results/loom-rt/T6/speed-30gib.json) |

Sampled decode uses the production sampling settings (temperature 1.0, top-p 0.95, top-k 20, seeds 1-3,
256 tokens, median of three, 32K card, GPU 1). Sampling alone costs about 13-15% of decode speed (E016).
The chunk pre-selection sampler patch (E026) recovers it, with greedy text identical and sampled streams
identical at both depths:

| Depth | Prompt | Unpatched tok/s | Sampler patch tok/s | Ratio |
| :---: | --- | ---: | ---: | ---: |
| 0 | Code | 85.93 | 99.02 | 1.152x |
| 0 | Prose | 86.31 | 99.90 | 1.157x |
| 1 | Code | 98.73 | 111.14 | 1.126x |
| 1 | Prose | 104.95 | 118.36 | 1.128x |

[E026](LOOM-LEDGER.md) · [Notes](docs/notes/T14-NOTES.md)

For future changes, start with one matched speed comparison and one representative scene, and add checks
only when they could change the choice of runtime or settings. [Benchmark workflow](RADIANCE-PLAN.md#benchmark-workflow)

## Operating notes

- **Production status and control:** `systemctl --user status inkling-loom-coder.service`. Restart with
  `systemctl --user restart inkling-loom-coder.service` and stop with `systemctl --user stop
  inkling-loom-coder.service`. The unit runs `experiments/run-loom-coder.sh` on GPU 0, port 8094. To
  check the endpoint, query `http://127.0.0.1:8094/v1/models`, which should report 131072.
- **Launcher:** `INKLING_LOOM_DEVICE` is required. `INKLING_LOOM_CONTEXT` selects `32k`, `64k`, `128k`,
  `sampler`, `128k-sampler` (the default) or `128k-sampler-pi`. `INKLING_LOOM_MEMORY` defaults to `28gib`;
  production sets `30gib`.
- **Verify an install:** `bash kit/bench/check-install.sh` (quick) or `--full` (adds the lighthouse arm).
- **Open DSH:** run `./open-dsh.sh` from the project folder. It starts the `inkling-dsh-web.service` user
  unit if it is not running, then opens the DSH Web sign-in link from its log.
- **Benchmarks:** the plan and its stages are in [BENCH-PLAN.md](BENCH-PLAN.md). Every run is recorded in
  [LOOM-LEDGER.md](LOOM-LEDGER.md), with raw files under `benchmarks/results/loom-rt/`.
- **GPUs:** GPU 0 is the daily driver and runs production. GPU 1 is the bench GPU. Check GPU 1 is under
  2 GiB used before a run, and never use GPU 0 or port 8094 for benchmarks ([BENCH-PLAN.md](BENCH-PLAN.md)).

## Known limits

- One conversation at a time (`rows: 1`); an unrelated large request can crowd out a retained checkpoint.
- Context is capped at 131,072. With the 28 GiB default, an unrelated ~120K request after a retained 120K
  checkpoint returned `RESOURCE_EXHAUSTED` (503); `INKLING_LOOM_MEMORY=30gib` removes it (E017).
- Prefix reuse works in 2,048-token blocks. A one-line edit to an early system prompt invalidates the
  whole cache; treat a compaction or prompt change as a cold request.
- The `bl_fix` arm failed on both the Coder and Paiton; the Coder's retries ended at about 303 s and the
  cause was not reproduced (E023, E027, E028). Production `maxTokens` 16,384 keeps a step near 150 s.
- The pi adapter was trained on `thinkingmachines/Inkling-2-Mini`, not on this fine-tune. The merge is
  shape-exact; its benefit on a fine-tune is measured, not assumed.
- Image input is supported and passed the red/blue probe and one 40K mixed text+image prompt; the web UI
  image upload is untested.
