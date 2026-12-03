# Wrench kit: a custom-build workflow for Inkling 2 Mini

The owner's build is **Inkling 2 Mini Wrenched**.

Unofficial build. Based on Inkling 2 Mini by Thinking Machines Lab, the CCORE Inkling 2 Mini 3D
Coder fine-tune and the harness-hub pi adapter.

Not affiliated with or endorsed by Thinking Machines Lab, AMD or CCORE.

A workflow for running your own flavour of **Inkling 2 Mini** on a local **AMD Loom** server,
optionally stacked with the **pi LoRA**, and for proving it works with a small bench.

Read [`PROVENANCE.md`](../PROVENANCE.md) first: this is not a fork, and the licences of the
upstream parts are listed there. Everything here was validated on **one** machine (one Radeon
AI PRO R9700, RDNA4/gfx12, ROCm, hrx-loom 0.2.0) with **one** flavour (the 3D Coder). Treat the
numbers as that machine's, not as a guarantee for another GPU or flavour.

## Layout

```
kit/
  README.md               this file
  scripts/                verbatim copies of the project scripts (header names the original)
  cards/                  the two 128K sampler cards + the 32K sampler card
  config/                 dsh Loom overlay, pi models.json template
  bench/check-install.sh  quick server check; --full adds the lighthouse arm
  scripts/check-flavour.py  is a flavour's repo a BF16 source? (reads one header, no weights)
patches/loom-sampler.patch  the one-file sampler change (see patches/README.md)
```

The scripts are copies for reading and adapting. The canonical, maintained versions live at the
paths named in their header comments; the cards and configs must be used from
`experiments/build/loom-coder/` because they reference sibling `program/`, `parameter/` and
`tokenizer*.json` paths.

## 0. Prerequisites

- An AMD GPU that Loom supports. The RDNA4 attention port and the sampler patch are **gfx12
  specific**; on another GPU start from the upstream package's own kernels instead.
- x86_64 Linux, glibc >= 2.39, the in-kernel `amdgpu` driver, ROCm, systemd user sessions.
- Python >= 3.12 for Loom; a separate Python with `numpy`, `torch`, `safetensors` for the
  exporter (this project used `/ai/environments/comfyui-rocm10/bin/python`).
- Disk: about 20 GB for the Loom venv + base package, about 18 GB per exported GGUF, about
  50 GB if you keep the merged BF16 source.
- Node 22.19+ and npm for pi 1.7.0; Google Chrome for the scene checker.
- An internet connection for the first `pip` / `loom-fetch` / `npm` downloads.

Install Loom 0.2.0 and fetch a base Inkling package (the DSpark drafter and the BF16 projector
come from it). This project installed the venv into `experiments/assets/loom-base/venv` and the
base model into `experiments/assets/loom-base/model`; the exact commands are logged in
`experiments/logs/loom-base-install.log`:

```bash
python3 -m venv experiments/assets/loom-base/venv
experiments/assets/loom-base/venv/bin/pip install 'hrx-loom[hf]==0.2.0'
experiments/assets/loom-base/venv/bin/loom-fetch <base-package-model.json> \
  --output experiments/assets/loom-base/model --no-input --no-lock
```

The tuned R9700 repo's `bin/inkling-r9700 install` does the same two steps against its own
`package/model.json`. Copy or symlink the drafter and projector into
`experiments/build/loom-coder/parameter/` under the names the card expects
(`dspark-Inkling-2-Mini-Q8_0.gguf`, `mmproj-Inkling-2-Mini-BF16.gguf`).

## 1. Pick a flavour and convert it for Loom

### You need the BF16 weights (check before you download anything)

The exporter reads **BF16 safetensors only**. It encodes the 40 routed-expert tensors to NVFP4
with llama.cpp's CPU encoder and writes attention as Q8_0. It cannot read a GGUF quant
(Q4_K_M, Q6_K, UD-Q4_K_XL) or a checkpoint whose experts are already packed 4-bit. The pi adapter
merge needs BF16 attention too: its delta is tiny (mean `||delta|| / ||W||` about 0.0015), so
adding it to already-quantised weights would mostly drown in quantisation noise.

Many community flavours publish **only quantised files**. Check first; it reads one safetensors
header (a few KB) and downloads no weights:

```bash
python3 -I kit/scripts/check-flavour.py <owner/repo>
```

It reports `BF16 source`, `already quantised` or `GGUF-only`. Results from the day this was written:

| Repo | Verdict | Why |
| --- | --- | --- |
| `ccore/Inkling-2-Mini-3D-Coder` | BF16 source (25 shards, 50 GB) | the flavour this project used |
| `Jackrong/Inkling-2-Mini-DSFlash` | already quantised | 11 shards, 20 GB: experts packed NVFP4 (`U8` + `F8_E4M3` scales), attention BF16 |
| `Jackrong/Inkling-2-Mini-DSFlash-GGUF` | GGUF-only | Q4_K_M and Q6_K plus a vision projector |

If your flavour is not a BF16 source, **ask the author** for either the merged BF16 checkpoint
(the step before they quantised) or the LoRA adapter plus the exact base revision it was trained
on; the adapter is small and lets you merge onto the public BF16 base yourself. A flavour's card
usually says it merged a LoRA into a 16-bit checkpoint, so one exists, but not necessarily online.
Do not quantise from a quant and call it the same model: re-encoding adds a second rounding step.
A community Loom package for the same flavour exists in some cases (for example a UD-Q4_K_XL
package for another GPU), which is fine for a quick try but is a different quant and a different
GPU target, so do not compare it against an NVFP4 build as if only the model differed.

Any Inkling 2 Mini flavour with the same architecture (`inkling2_loop`, 24 layers, 128 routed
experts) works. This project used the merged BF16 of `ccore/Inkling-2-Mini-3D-Coder`
(`experiments/assets/ccore-bf16`, 25 shards, 50 GB). The exporter writes the 24-layer Loom
NVFP4 profile directly from BF16:

```bash
python=/ai/environments/comfyui-rocm10/bin/python
"$python" experiments/convert-loom-bf16.py \
  experiments/assets/ccore-bf16 \
  experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-Loom-NVFP4.gguf \
  experiments/build/loom-mapping/mainline-types.json \
  experiments/build/loom-mapping/mainline-unit-scales.json --dry-run
# then the same command without --dry-run
"$python" experiments/compare-gguf-layout.py \
  experiments/assets/headers/unsloth-mainline-q4.gguf.header \
  experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-Loom-NVFP4.gguf \
  --require-identical
```

`experiments/export-coder.sh` wraps the dry run, the conversion and the 744-tensor layout check.
The exporter needs `experiments/build/llama-cpu/bin/libggml-base.so` (built from
`experiments/sources/llama.cpp-b12887`) and expects exactly 704 weights and 40 outer scales of
width 128. Produces: a 17.6 GB GGUF whose routed experts are NVFP4 and whose attention is Q8_0.

## 2. Stack the pi LoRA

The adapter `harness-hub/Inkling-2-Mini-pi-adapted` (r=32, alpha=64, scale 2.0) targets the
language-model attention q/k/v/o. `convert-loom-bf16-pi.py` adds `scale * (B @ A)` in float32 to
those weights before the existing quantise/cast:

```bash
"$python" experiments/convert-loom-bf16-pi.py \
  experiments/assets/ccore-bf16 \
  experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-pi-NVFP4.gguf \
  experiments/build/loom-mapping/mainline-types.json \
  experiments/build/loom-mapping/mainline-unit-scales.json \
  --adapter experiments/assets/pi-adapter \
  --ratios-out benchmarks/results/loom-rt/T13/delta-ratios.json --dry-run
```

Check the 96-tensor mapping and the `||delta|| / ||W||` ratios against
[`docs/notes/T13-NOTES.md`](../docs/notes/T13-NOTES.md): all 96 pairs must map 1:1 with exact shapes, and the mean
ratio should be about 0.0015 (near or above 1 means something is wrong). **The adapter was
trained on `thinkingmachines/Inkling-2-Mini`, not on a fine-tune.** The merge is shape-exact on
a fine-tune, but whether it helps is an empirical question you must measure.

## 3. Quantise/export and write the card

The GGUF from step 1 or 2 is already the NVFP4 Loom profile. Put it where the card expects it:
`experiments/build/loom-coder/parameter/<name>.gguf`. Copy the matching card from `kit/cards/`
into `experiments/build/loom-coder/`:

| Card | Model file | Context | Draft |
| --- | --- | --- | --- |
| `model-rdna4-markers-128k-sampler.json` | `Inkling-2-Mini-3D-Coder-Loom-NVFP4.gguf` | 131,072 | depth 1 |
| `model-rdna4-markers-128k-sampler-pi.json` | `Inkling-2-Mini-3D-Coder-pi-NVFP4.gguf` | 131,072 | depth 1 |
| `model-rdna4-markers-sampler-32k.json` | either | 32,768 | depth 1 |

The card binds `program-rdna4-sampler/llm.loom`, the vision `program/*.loom`, the DSpark drafter
(`parameter/dspark-Inkling-2-Mini-Q8_0.gguf`), the BF16 projector and the markers tokenizer.
If you rebuilt the program library, regenerate it with:

```bash
python3 -I experiments/sources/loom-r9700/tools/port_rdna4.py \
  experiments/sources/loom-mainline-vision/program/llm.loom \
  experiments/build/loom-coder/program-rdna4/llm.loom
cp -a experiments/build/loom-coder/program-rdna4 experiments/build/loom-coder/program-rdna4-sampler
python3 -I experiments/sources/loom-r9700/tools/patch_sampler.py \
  experiments/build/loom-coder/program-rdna4-sampler/llm.loom
```

## 4. Launch

```bash
INKLING_LOOM_DEVICE=amdgpu://id/<id> \
INKLING_LOOM_CONTEXT=128k-sampler \        # or 128k-sampler-pi
INKLING_LOOM_PRESET=chat \
INKLING_LOOM_MEMORY=30gib \
INKLING_LOOM_PORT=8094 \
bash experiments/run-loom-coder.sh
```

Get the device id from `experiments/assets/loom-base/venv/bin/amdf-info --format=json`. The
first start compiles about 2,000 GPU kernels and takes a few minutes; later starts take seconds.
Wait for `curl http://127.0.0.1:8094/v1/models` to report `context_length` 131072.

- **Context 131,072** is the largest the package supports; do not raise it.
- **`INKLING_LOOM_MEMORY=30gib`** (not the 28gib default) removes the `RESOURCE_EXHAUSTED` 503
  when an unrelated ~120K request follows a retained 120K checkpoint, at no measured speed cost.
- **The sampler patch** (`patches/loom-sampler.patch`) recovers the 13-15% decode loss that
  sampling otherwise costs, with greedy text and sampled streams identical (E026).

## 5. Point a harness at it

**DSH.** Use `kit/config/dsh-loom.yml` as a `--patch` overlay (or copy it over
`experiments/dsh-loom.yml`): `api: openai-completions`, `baseURL: http://127.0.0.1:8094/v1`,
model id `inkling-2-mini-3d-coder-loom`, `contextWindow: 131072`, `maxTokens: 16384`,
`compat.supportsDeveloperRole: false`, `supportsReasoningEffort: true`, `reasoningEffort: low`.
Check with `dsh --profile headless --patch kit/config/dsh-loom.yml --dump-config`.

**pi 1.7.0.** Install it without touching the global pi:

```bash
npm install --prefix tools/pi-1.7.0 @earendil-works/pi-coding-agent@1.7.0 --ignore-scripts
```

Copy `kit/config/pi-models.json` to `~/.pi/agent/models.json` (back up any existing file first).
It sets `api: openai-completions`, `compat.supportsDeveloperRole: false` (Loom rejects the
`developer` role pi would otherwise send), `contextWindow: 131072`, `maxTokens: 32768`,
`thinkingLevelMap` and `samplingParams.temperature: 1.0`. Then:

```bash
PI_BIN=tools/pi-1.7.0/node_modules/.bin/pi \
MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local LABEL=my-run ARMS=lighthouse \
THINKING=low GUIDE=1 GUIDE_DIR=guidance_3d CAP=900 MODEL_URL=http://127.0.0.1:8094/v1 \
bash bench-suite-local/run_pi.sh
```

`--thinking low|medium|high` is the reasoning level; the card's sampling is temperature 1.0,
top-p 0.95, top-k 20. Loom's `chat` preset applies its own defaults for fields a client omits.

## 6. Verify with the bench

```bash
bash kit/bench/check-install.sh                 # quick: liveness, reply, tool call, speed, vision
bash kit/bench/check-install.sh --full          # adds the lighthouse arm + 8-check scene checker
```

Quick mode prints the measured decode tok/s and TTFT next to this machine's reference
(109 tok/s, 0.414 s TTFT, 2K shape, R9700 production build). Set `MIN_TOK_S` to your own floor
(default 100). `--full` prints wall time, steps and output tokens next to the T27 reference
(147 s, 34 steps, 14,033 output tokens, 8/8 for pi + stacked Coder on lighthouse).

## Assumptions and what to check

- One GPU, one flavour, single runs. Do not read a number here as a promise for another machine.
- The RDNA4 port and sampler patch are gfx12-specific.
- The adapter was trained on the base model; its effect on a fine-tune is untested.
- A flavour must be available as BF16 weights (or as a LoRA adapter on the public BF16 base). A
  repo that ships only GGUF quants or packed-4-bit safetensors cannot go through this exporter;
  see step 1 and `scripts/check-flavour.py`.
- Loom 0.2.0 is the validated runtime; 0.3.0 is present in `runtime/loom-venv` but was not the
  served version.
- The cards, program library and GGUF are large; the kit ships scripts and cards, not weights.
