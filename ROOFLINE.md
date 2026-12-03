# Decode and prefill ceilings, Coder NVFP4 on one R9700

Computed 2026-12-01 from the tensor census of `experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-Loom-NVFP4.gguf` and a measured memory bandwidth. Batch-1 decode is memory-bound, so ceiling = bandwidth / bytes read per token.

## Inputs
- Read bandwidth: **603 GB/s** (torch read-reduce, 2 GiB, GPU 1, 2026-12-01; copy 537 GB/s counting reads and writes). Loom's published R9700 figure is 620 GB/s. Compute: 191 TFLOP/s (Loom's published sustained figure, not measured here).
- Model: 24 blocks, 48 visits (blocks 6-17 are visited 3 times, so their weights are read 3 times per token), 128 experts with 8 used, hidden 2304, expert FFN 1152, vocab 200,058, 8 global-attention visits, 40 sliding-window visits (window 1024).
- Bytes per token at batch 1 (from the GGUF): routed experts 1.85 GB (8 of 128 per visit, 48 visits) + non-expert block weights 1.79 GB (attention, loop controllers, norms; 0.84 GB once, 3x for looped blocks) + output head 0.49 GB + KV.
- KV (assumed f16, 4 KiB per position per visit): 0.23 GB at 2K, 1.24 GB at 32K, 2.32 GB at 64K, 4.10 GB at 120K.

## Decode ceilings and what we measure
| Context | Depth | Bytes/step | Ceiling tok/s | Measured tok/s (greedy; sampled now equals greedy) | Efficiency |
|---|---|---:|---:|---:|---:|
| 2K | 0 | 4.36 GB | 138 | 98.9 | 72% |
| 2K | 1 | 5.74 GB | 175 | 117.1 | 67% |
| 32K | 0 | 5.37 GB | 112 | 75.8 | 68% |
| 32K | 1 | 6.75 GB | 151 | 82.4 | 55% |
| 120K | 1 | 9.60 GB | about 105 | 54.2 | about 50% |

Depth 1 ceilings assume 14 distinct experts per visit for the 2-row verify (unmeasured; 12 to 16 gives 165 to 190 at 2K) and the measured tokens per step (1.67 at short context, 1.69 at 32K, about 1.7 at 120K).

## What the numbers say
- Short-context decode runs at about 70% of the bandwidth wall. The step cost of the second row (1.41x) matches the expert-union estimate, so the verify cost is bytes, not a defect. Realistic best is 85-90% (Loom reaches 78-82% on the base model), so at most +15-25%.
- Long-context decode is worse: 50-55%. From 2K to 32K the step grows by 3.1 ms for 1.0 GB of extra KV, which is an effective KV read rate of about 320 GB/s, about half the wall. This is the best remaining kernel lead. Reaching the wall would give about +11% at 32K and up to about +45% at 120K.
- Bytes: non-expert weights are 41% of traffic only because looped blocks are read 3 times. Lower-bit attention weights would cut up to about 0.9 GB per token (about +20-25%), but that changes the model's maths, so it is the owner's decision. KV in fp8 would halve KV bytes (about 11% at 32K, 25% at 120K), also a quality question.
- Speculative decoding: raising acceptance from 67% to 100% at depth 1 lifts tokens per step from 1.67 to 2.0, a +20% cap; a realistic gain is +5-8%.
- Prefill: about 8.4 GFLOP per token for the weights plus attention that grows with context (about 6 GFLOP per token at 120K), so a ceiling of roughly 13-23K tok/s against 4.7K measured at 2K and 3.0K at 120K: 20-35% of ceiling. Largest relative gap, but prefix reuse already makes most agent turns skip it.

## Unverified
Expert union per verify visit, KV element type and layout in the Coder library, drafter bytes (not counted), and cache effects (the 64 MB Infinity Cache may help the small looped tensors, making real ceilings a little higher).
