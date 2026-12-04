# Qwen4 comparison

This folder compares Qwen4-35B-A3B against Inkling 2 Mini 3D Coder on the same harnesses and the same tasks.

- Same harnesses: pi and DSH.
- Same tasks: the five tasks listed in PLAN.md, run in the same order.
- Same budget-clock settings and caps as the Inkling runs.

## Status

Status: setup done and speed measured (see results/setup-log.md and results/speed.md); first task batch (pi, low) running.

## Hardware

- Two AMD Radeon AI PRO R9700 cards, 32 GB each, RDNA 4, gfx1201, Vulkan/RADV.
- About 120 GB system RAM.
- Both models fit on one R9700 card.
- Inkling runs on one R9700 through Loom. Qwen runs through llama.cpp Vulkan through the separate upstream build. This difference is a caveat, not a fix.

All hardware lines in this section are read from qwen4/FACTS.md. Nothing here is a new local measurement.

## Model in five lines

1. Release: Qwen/Qwen4-35B-A3B on Hugging Face, created 2026-12-03, Apache-2.0, image-text-to-text, architecture tag qwen4_moe.
2. Size: 35B parameters, 3B activated per token, plus a 20B n-gram embedding table and a 2B MTP head; BF16 safetensors total about 56.8B parameters.
3. Layout: 40 layers; 256 routed experts, 8 active plus 1 shared; hidden dim 2048; Qwen Sparse Attention with 16 Q heads, 2 KV heads, head dim 256, indexer budget 512 blocks or 2048 tokens; 4-branch gated residual; n-gram embeddings with 10,000,000 entries at layer 2.
4. Context and reasoning: 1,048,576 tokens natively; reasoning effort off, low, high (default) or xhigh; recommended thinking sampling is temp 1.0, top_p 0.95, top_k 20.
5. File used here: Qwen4-35B-A3B-Q4_K_M.gguf, 36.0 GB on disk, about 21.9 GB resident; the 14.1 GB per-layer n-gram table stays on disk under lazy mode; KL divergence against BF16 is 0.1252 for Q4_K_M (card number); optional MTP head uses Q4_K_M with draft settings.

Lines 1 to 5 are read from the Hugging Face model card, the ggml-org GGUF card, and the llama.cpp git log. See qwen4/FACTS.md. They are not measured here.

## Folder layout

- qwen4/scripts/ — launcher scripts for this comparison, kept on the pattern of experiments/run-t49-ratio.sh.
- qwen4/configs/ — harness and server settings for pi, DSH and llama-server.
- qwen4/results/ — run outputs, logs and checked scores.
- qwen4/README.md — this file.
- qwen4/PLAN.md — the step-by-step comparison plan.
- qwen4/RESULTS-TEMPLATE.md — empty tables to fill in as runs finish.
- qwen4/NOTES.md — running notes.
- qwen4/FACTS.md — the only source of model facts for this folder. Do not invent other facts.

## Caveats

- Inkling runs on a hand-tuned runtime (Loom) in its own quantisation. Qwen runs through llama.cpp Vulkan in a standard Q4_K_M GGUF.
- Speed differences mix runtime and model. Quality differences mix model and quantisation.
- Qwen is not on Loom. There is no Loom program for this architecture, and a port is a separate decision for the owner.
- Inkling reference numbers quoted in this folder come from qwen4/FACTS.md (about 27 GiB resident at 128K, decode about 108 tok/s median, first token 0.42 s, cached 32K prefix 0.40 s versus 7.7 s cold, cold 120K prefill about 40 s). Treat them as read values until re-checked on the same machine.
