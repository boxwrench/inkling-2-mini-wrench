# T13 — Stacked-adapter candidate export

Question: can the pi adapter be added to the 3D Coder and exported for Loom?

**Answer: yes, mechanically.** All 96 adapter pairs map 1:1 onto the Coder's language-model
attention tensors with exact shape matches, the merged export passes the existing 744-tensor
layout verification, and the delta lands only on the 96 intended tensors. Loading the result
is a later GPU task (not done here).

## 1. Adapter

The repo name in the orders (`harness-hub/Inkling-2-Mini-pi-adapter`) does not exist; the card
is `harness-hub/Inkling-2-Mini-pi-adapted`. Downloaded with:

```
nice -n 19 ionice -c3 hf download harness-hub/Inkling-2-Mini-pi-adapted \
  adapter_config.json adapter_model.safetensors --local-dir experiments/assets/pi-adapter
```

- `adapter_model.safetensors`: 53,507,400 bytes (51 MiB), 192 tensors.
- `adapter_config.json`: `r=32`, `lora_alpha=64` (scale 2.0), `use_dora=false`,
  `base_model_name_or_path=thinkingmachines/Inkling-2-Mini`,
  `target_modules=.*language_model.*self_attn\.(q_proj|k_proj|v_proj|o_proj)\.linear`.
- 192 = 24 layers × 4 projections × (`lora_A`, `lora_B`). Names are
  `base_model.model.model.language_model.layers.{L}.self_attn.{proj}.linear.lora_{A,B}.weight`.
- Shapes: q `A(32,2304) B(3072,32)`, k `A(32,2304) B(1024,32)`,
  v `A(32,2304) B(1024,32)`, o `A(32,3072) B(2304,32)`.

Raw: [download log](benchmarks/results/loom-rt/T13/download.log) ·
[adapter tensors](benchmarks/results/loom-rt/T13/adapter-tensors.txt) ·
[adapter shapes](benchmarks/results/loom-rt/T13/adapter-shapes.json).

## 2. Mapping to Coder tensor names

The Coder index (`experiments/assets/ccore-bf16/model.safetensors.index.json`) stores the
language-model attention as `model.llm.layers.{L}.attn.{wq_du,wk_dv,wv_dv,wo_ud}.weight`.
The projection roles are confirmed by `experiments/sources/omlx-v0.8.4/omlx/patches/inkling2/loader.py`
(`wq_du`→`q_proj`, `wk_dv`→`k_proj`, `wv_dv`→`v_proj`, `wo_ud`→`o_proj`).

| adapter | Coder tensor | delta shape | Coder shape |
| --- | --- | --- | --- |
| q_proj | `model.llm.layers.{L}.attn.wq_du.weight` | (3072, 2304) | (3072, 2304) |
| k_proj | `model.llm.layers.{L}.attn.wk_dv.weight` | (1024, 2304) | (1024, 2304) |
| v_proj | `model.llm.layers.{L}.attn.wv_dv.weight` | (1024, 2304) | (1024, 2304) |
| o_proj | `model.llm.layers.{L}.attn.wo_ud.weight` | (2304, 3072) | (2304, 3072) |

All 96 pairs (24 layers × 4 projections) matched; **no missing tensor and no shape mismatch**,
so the run continued. Visual tensors were not touched.

Raw: [mapping](benchmarks/results/loom-rt/T13/adapter-mapping.txt) ·
[mapping JSON](benchmarks/results/loom-rt/T13/adapter-mapping.json) ·
[Coder attention shapes](benchmarks/results/loom-rt/T13/coder-attn-shapes.txt).

## 3. Patched exporter

`experiments/convert-loom-bf16-pi.py` is a copy of `experiments/convert-loom-bf16.py` plus:

- `--adapter` (default `experiments/assets/pi-adapter`), `--ratios-out`.
- Loads the adapter, computes `delta = (lora_alpha / r) * (B @ A)` in float32, keyed by the
  output GGUF name (`blk.{L}.attn_{q,k,v,output}.weight`).
- Wraps `Inkling2LoopModel.modify_tensors`; for those 96 names it adds the delta to the float32
  weight before the existing quantize/cast step, and records `||delta|| / ||W||`.

Command (dry run first, then full):

```
nice -n 19 ionice -c3 env PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
  /ai/environments/comfyui-rocm10/bin/python -u experiments/convert-loom-bf16-pi.py \
  experiments/assets/ccore-bf16 \
  experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-pi-NVFP4.gguf \
  experiments/build/loom-mapping/mainline-types.json \
  experiments/build/loom-mapping/mainline-unit-scales.json \
  --ratios-out benchmarks/results/loom-rt/T13/delta-ratios.json --dry-run
```

Mean `||delta|| / ||W||` over the 24 layers (sanity: near or above 1 would mean something is
wrong; all are ~0.0015):

| projection | mean ratio |
| --- | ---: |
| attn_q | 0.001457 |
| attn_k | 0.001446 |
| attn_v | 0.001589 |
| attn_output | 0.001609 |

Raw: [dry run](benchmarks/results/loom-rt/T13/dry-run.log) ·
[conversion](benchmarks/results/loom-rt/T13/conversion.log) ·
[ratios](benchmarks/results/loom-rt/T13/delta-ratios.json).

## 4. Export and verification

- Dry run: 744 tensors, 17.6 G, exit 0.
- Full conversion: exit 0, 96 merged tensors, output
  `experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-pi-NVFP4.gguf`
  (17,629,761,312 bytes, same size as the unmerged export).
- Existing 744-tensor name/shape/type verification
  (`compare-gguf-layout.py assets/headers/unsloth-mainline-q4.gguf.header <pi gguf> --require-identical`):
  exit 0, 744 shared tensors, no missing, no extra, no shape mismatches, all types identical.
- Merge check against the unmerged export: 96/96 attention tensors differ; 648/648 other
  tensors are byte-identical.

Raw: [layout verify](benchmarks/results/loom-rt/T13/layout-verify.json) ·
[merge verify](benchmarks/results/loom-rt/T13/merge-verify.txt) ·
[merge JSON](benchmarks/results/loom-rt/T13/merge-verify.json).

## Notes / limits

- The adapter was trained on `thinkingmachines/Inkling-2-Mini`; the Coder is
  `ccore/Inkling-2-Mini-3D-Coder`. The merge is exact and shape-correct, but whether the delta
  is *useful* on the Coder's weights is untested — loading and measuring is the later GPU task.
- No Loom card was created and no service was started. `experiments/assets/ccore-bf16` was not
  modified. CPU only; every heavy command ran as `nice -n 19 ionice -c3`.
