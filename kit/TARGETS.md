# Targets

Part of **Wrench: a custom-build workflow for Inkling 2 Mini**. The owner's build is **Inkling 2
Mini Wrenched**.

Unofficial build. Based on Inkling 2 Mini by Thinking Machines Lab, the CCORE Inkling 2 Mini 3D
Coder fine-tune and the harness-hub pi adapter.

The workflow in [`README.md`](README.md) was **run and measured on one Radeon AI PRO R9700
(gfx1201, RDNA4, 32 GB)**. This file records what is known for the two other targets the owner
wants to try, and gives a place for the measured numbers.

Status legend: **verified** = this project ran it; **prepared** = the kernels and cards exist and
the steps below are written, but this project has not run them.

Phase order (owner): **A Strix Halo first, alone; B RX 7900 XT second**, never both at once. The
dispatchable runbook is [`DISPATCH.md`](DISPATCH.md).

## Target table

| Target | GPU | Target id | Status | Largest context justified | Decode (short / 32K) | TTFT | Lighthouse | Checker | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Radeon AI PRO R9700 | 32 GB, gfx1201, RDNA4 | `gfx1201` | **verified** | 131,072 | 110.1 / 82.4 tok/s (depth 1) | 0.414 s | 147 s, 34 steps, 14,033 tok (pi, `low`) | 8/8 | Production. See [README.md](README.md) and [ROOFLINE.md](../ROOFLINE.md). |
| Strix Halo (Ryzen AI Max+ 395, 8060S) | unified memory, gfx1151, RDNA3.5 | `gfx1151` | **prepared, not yet run** | 131,072 (if free RAM allows) | about 50-58 / 35-40 tok/s (estimate, see below) | unknown | not run | not run |Sibling packages measured on this GPU; fill in from `TARGET-RESULT-strix-halo.md`. |
| Radeon RX 7900 XT | 20 GB, gfx1100, RDNA3 | `gfx1100` | **prepared, not yet run** | 32,768 (64K borderline, 131K does not fit) | unknown (bandwidth blank, see below) | unknown | not run | not run | Owner's card is the XT 20 GB, not the XTX. Fill in from `TARGET-RESULT-rx-7900-xt.md`. |

Numbers in the two "prepared" rows are **estimates or sibling measurements, not this project's
measurements**. Do not quote them as tested.

## What runs on which target (kernels and packages)

The Coder's served program is `experiments/build/loom-coder/program-rdna4-sampler/llm.loom`. It
declares two architecture families (`:2-3`):

```
amdgpu.target<gfx11-generic> @rdna3
amdgpu.target<gfx12-generic> @rdna4
```

and carries both variants of every attention, MoE and GEMM kernel it uses (for example
`g_ink_attention_flash2_ts2` at `:24662` and `..._rdna4` at `:25701`). So the program **compiles
for gfx11-generic and gfx12-generic as-is**; it does not need a rebuild to attempt gfx1100 or
gfx1151. What differs is tuning and memory, below.

| Target family | Members (from the Loom target catalog) | kernels in the Coder program |
| --- | --- | --- |
| `gfx12-generic` | `gfx1200`, `gfx1201` | rdna4 WMMA attention + rdna4 MoE/GEMM |
| `gfx11-generic` | `gfx1100`, `gfx1101`, `gfx1102`, `gfx1103`, `gfx1150`, `gfx1151`, `gfx1152`, `gfx1153` | rdna3 flash2 attention (portable base) + rdna3 MoE/GEMM |
| `gfx10-3-generic` | `gfx1030`-`gfx1036` | not declared by this program |
| `gfx10-1-generic` | `gfx1010`-`gfx1013` | not declared by this program |
| `gfx12-5-generic` | `gfx1250`, `gfx1251` | not declared by this program |
| CDNA (`gfx900`-`gfx950`) | Instinct | not declared by this program |

Catalog citations: `experiments/assets/loom-base/venv/lib/python3.12/site-packages/loom/target/arch/amdgpu/target_catalog.py:143-155`
and `.../target_info.py:1736,1760,1771`. The SDK's associated model catalog is
`github:ROCm/hrx-loom-library@v0.2.0`
(`experiments/assets/loom-base/venv/lib/python3.12/site-packages/hrx_loom-0.2.0.dist-info/loom.json`);
its contents are not in this project (no download), so the library's model list is **unknown locally**.

Model packages that exist locally:

| Package | Path | Targets it names | Licence (local) |
| --- | --- | --- | --- |
| Base Inkling Loom package (fetched) | `experiments/assets/loom-base/model` | stock (gfx11/generic) | MIT card |
| Tuned R9700 package | `experiments/sources/loom-r9700/package` | gfx1201 only (launcher hard-codes it) | Apache-2.0 |
| 24-layer vision + DSpark reference | `experiments/sources/loom-mainline-vision` | generated on gfx1151; declares gfx11+gfx12 | Apache-2.0 |
| 0.3.0 base package (fetched reference) | `runtime/loom-r9700` | presets `chat` (gfx1151) and `chat-r9700` (gfx1201) | MIT card |
| This project's Coder cards | `experiments/build/loom-coder/` | **R9700-specific** (see note) | ours |

**The locally built cards are R9700-specific.** They bind `program-rdna4-sampler/llm.loom`, one row,
`INKLING_LOOM_MEMORY=30gib`, and 128K/131K contexts tuned on the R9700. They are not validated on
gfx1100 or gfx1151. On another target, start from the checklist below and expect to change the
memory budget and the context.

## What the R9700 package changed versus stock

`experiments/sources/loom-r9700/README.md:43-51` lists five changes, with the scripts in `tools/`:

1. **RDNA4 attention** (`tools/port_rdna4.py`): gfx12 twins of the four flash2 attention kernels,
   with per-target dispatch. This is the change the Coder program uses
   (`experiments/build/loom-coder/program-rdna4/llm.loom`).
2. **Faster sampled top-k** (`tools/patch_sampler.py`): chunk pre-selection in `g_head_select`.
   The Coder program uses this too (`patches/loom-sampler.patch`). It is **target-neutral** (it
   patches an untargeted kernel), so it also applies to gfx11.
3. **Image input**: vision programs and the mixed text/image embedding, plus the Unsloth BF16
   mmproj. The Coder program uses this.
4. **int8 KV cache** (`tools/kv8_patch.py`): q8_0-style int8 values, 2048 -> 1088 bytes per position
   per plane, 16 full-attention planes. **The Coder program does not include this** (it uses f16
   KV). The README's 448K context claim depends on it.
5. **Drafter**: DSpark speculative decoding at depth 3. The Coder cards use depth 1.

## What has to be rebuilt or retuned for gfx1100 / gfx1151

Nothing has to be rebuilt to *attempt* them, because the rdna3 (gfx11-generic) kernel variants are
already in the program. The following are the real gaps:

- **Launcher target check.** `experiments/sources/loom-r9700/bin/inkling-r9700:39` filters
  `target == "gfx1201"` and dies with `no gfx1201 (R9700) GPU found`. Use the kit's
  `scripts/run-loom-coder.sh` (which takes any `INKLING_LOOM_DEVICE`) on gfx11 instead.
- **Per-arch tuning.** The 0.2.0 Coder program has no per-arch tune providers; the rdna3 path is
  the portable flash2 base. The 0.3.0 base package (`runtime/loom-r9700`) does have them, keyed by
  family: `program/dispatch/hooks_attn.loom:35-42` (split blocks, `gfx1151` vs `gfx1201`),
  `program/dispatch/hooks_experts.loom:43-48` (`down_wave` 64 for gfx11, 32 default),
  `program/lib/inkling/targets_w64.loom` (wave64 for gfx11). Those numbers were measured on
  gfx1201 and gfx1151, not gfx1100.
- **gfx1100 is not gfx1151.** Both are `gfx11-generic`, so a gfx1100 would select the gfx1151 tune
  data (for example wave64 down kernel). RDNA3 (Navi 31) and RDNA3.5 (Navi 35) differ in CU count
  and cache, so the gfx1151 numbers are not transferable. Treat gfx1100 as **untuned**.
- **Memory.** The Coder program uses f16 KV (no int8 KV). On gfx1151 (unified memory) that is
  affordable; on gfx1100 (20 GB) it is the binding constraint. Applying `tools/kv8_patch.py` to the
  Coder library would halve KV bytes but is a rebuild and a retune, and it is not part of this
  workflow.

## Fit estimates (labelled estimates, not measurements)

Method: [`ROOFLINE.md`](../ROOFLINE.md). Weights are the Coder NVFP4 GGUF
(`experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-Loom-NVFP4.gguf`, 17,629,761,312 B
= 16.42 GiB) plus the drafter (0.402 GB) and projector (0.642 GB) = **17.39 GiB total**.
KV is f16: 8 global visits x 4 KiB = **32 KiB per position**, plus the 40 sliding windows capped at
1024 tokens = **160 MiB fixed** (`experiments/build/loom-coder/llm_config.json`: 48 visits, 8
global, 40 sliding). Fixed Loom pool + conv/state overhead is about **1.0 GiB**, derived from the
R9700 measurement (19.6 GiB used at 32K, `benchmarks/results/loom-rt/T14/gpu-during-patched-d1.txt`).
A full-length request needs several GiB more headroom: the 120K long run peaked at 26.9-28.8 GiB
on the 32 GB card (E013, E017).

Estimated usage = 17.39 + 1.0 + 0.156 + 0.0000305 x context GiB.

| Context | Estimated usage | R9700 32 GB | Strix Halo (unified) | RX 7900 XT 20 GB (18.6 GiB) |
| ---: | ---: | --- | --- | --- |
| 8,192 | 18.8 GiB | fits | fits | marginal (about 0.2 GiB free) |
| 32,768 | 19.5 GiB | fits (measured 19.6) | fits | tight; about 0.9 GiB short of the pool + drafter |
| 65,536 | 20.5 GiB | fits | fits | does not fit (KV alone 2.0 GiB) |
| 131,072 | 22.5 GiB | fits (measured 24.5 boot) | fits if free RAM allows | does not fit (KV alone 4.2 GiB) |

**Strix Halo (gfx1151).** The GPU is unified with system RAM. `amdf-info --format=json` reports a
`system` memory pool (on this R9700 box it is 186 GB; on Strix Halo it is the machine's RAM). The
Loom `--memory_bytes` / `INKLING_LOOM_MEMORY` setting is backed by that pool, and the display and
every other process share it. So the context is limited by **free system RAM**, not a VRAM carve-out:
leave room for the display (a few GiB) and anything else running. The 0.3.0 base package's own
`chat` preset serves 131,072 on the 8060S (`runtime/loom-r9700/model.json`), and the 24-layer
vision package was generated on Strix Halo (`experiments/sources/loom-mainline-vision/info.json`),
so 131,072 is the largest justified context **if free RAM allows**. Measure free RAM in
pre-flight and lower the context if the pool cannot be satisfied.

**RX 7900 XT (gfx1100, 20 GB).** The 17.6 GB model leaves about 2.4 GB for KV, activations and
Loom's pool, so 131K will not fit. At 32K the KV is about 1.0 GiB, leaving about 1.2 GB for the
pool and activations: **32,768 is the largest context this workflow can justify**. 64K is
borderline (KV about 2.0 GiB leaves almost nothing for the pool) and 131K does not fit. If the
owner wants more, the choices are a smaller context, a smaller quant, or CPU/host offload; this
project does not choose or build a different quant. (An XTX 24 GB would add about 4 GB and make
64K plausible, but the owner's card is the XT 20 GB.)

## Speed estimates (labelled estimates, not measurements)

| Target | Bandwidth (local source) | Estimate |
| --- | --- | --- |
| R9700 gfx1201 | 603 GB/s measured, [`ROOFLINE.md`](../ROOFLINE.md); 620 GB/s published in `runtime/loom-r9700/README.md:122` | **measured**, not estimated: 110.1 tok/s short, 82.4 at 32K, 54.2 at 120K (E013). |
| Strix Halo gfx1151 | 230 GB/s measured, `runtime/loom-r9700/README.md:92` | Sibling packages on this GPU: 45.0 / 42.1 / 35.4 tok/s (0.3.0 base, Q4, no vision) and 58.27 / 51.42 / 39.83 tok/s (24-layer vision + DSpark, `experiments/sources/loom-mainline-vision/info.json`). The Coder is the same architecture and quant class, so expect roughly **50-58 tok/s short and 35-40 at 32K at depth 1**. Estimate only. |
| RX 7900 XT gfx1100 | **blank** - not in any local file | No local bandwidth figure. Run a copy-bandwidth test (or `rocm-smi`) on the card and fill this in. The gfx1151 numbers are not transferable (different CU count and memory subsystem). |

## Per-target checklist

Run these in order. The runbook with the exact commands is [`DISPATCH.md`](DISPATCH.md).

1. **Pre-flight (read-only).** `rocm-smi`, `amdf-info --format=json`; record the target string,
   memory pool size, free memory, disk, ROCm/Python/Node versions, and what else is using the GPU.
   If the GPU or more than 2 GiB of its memory is busy with someone else's work, stop and report.
2. **Install Loom** in a new venv in a new folder (no system changes, no `sudo`). Record versions.
   If the target has no Loom support, stop and quote the exact error.
3. **Get the model files** from the owner's source path and verify checksums against
   `experiments/assets/checksums.json`. Never download weights without the owner's command.
4. **Launch with a context ladder** 8K, 32K, 64K, 131K. At each step run
   `kit/bench/check-install.sh --device-note "<target>"` quick, record decode, TTFT and memory
   used, and stop climbing at the first failure. Never go past what fits with at least 1 GiB free.
5. **At the best passing context**, run `kit/bench/check-install.sh --device-note "<target>" --full`
   (lighthouse through the checker, pi 1.7.0 settings, `high`, 32K output per turn) with a wall-time
   cap of 1.5x the reference time for that target; run it a second time if the cap cuts it short.
6. **Write `TARGET-RESULT-<target>.md`** with the copy-paste row for this table and attach raw logs
   and frames. Stop the server it started. No GPU left running.

## Where the measured numbers go

When a target has been run, paste the copy-paste block from `check-install.sh` into the target
table above and write `TARGET-RESULT-<target>.md` (format in [`DISPATCH.md`](DISPATCH.md)). Until
then the two prepared rows stay marked "not yet run".
