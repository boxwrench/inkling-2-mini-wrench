# Facts about Qwen4-35B-A3B (source material for the docs in this folder)

All of this was read on 2026-12-03/04 from the Hugging Face model card (Qwen/Qwen4-35B-A3B), the ggml-org GGUF card, and the upstream llama.cpp git log. Nothing here is a local measurement.

- Release: Qwen/Qwen4-35B-A3B on Hugging Face, created 2026-12-03, licence Apache-2.0, image-text-to-text, architecture tag `qwen4_moe`.
- Size: 35B parameters, 3B activated per token, plus a 20B n-gram embedding table and a 2B MTP (multi-token-prediction) head. BF16 safetensors total about 56.8B parameters.
- Layout: 40 layers, repeated 10 times as (3 x (Gated DeltaNet linear attention -> MoE) then 1 x (Qwen Sparse Attention -> MoE)). 256 routed experts, 8 active plus 1 shared, expert intermediate dim 512. Hidden dim 2048. Qwen Sparse Attention: 16 Q heads, 2 KV heads, head dim 256, with an indexer, budget 512 blocks or 2048 tokens. 4-branch gated residual (hyper-connections). N-gram embeddings (10,000,000 bigram/trigram entries) at layer 2.
- Context: 1,048,576 tokens natively. The linear-attention hybrid is meant to keep the cache small at long context.
- Reasoning: `reasoning_effort` is `off`, `low`, `high` (default) or `xhigh`. Recommended sampling, thinking mode: temp 1.0, top_p 0.95, top_k 20. Non-thinking: temp 0.7, top_p 0.80, top_k 20, presence_penalty 1.5.
- Official serving suggestions: SGLang, vLLM, TokenSpeed; llama.cpp support merged upstream as "model: qwen4 (#33626)".
- GGUF used here: ggml-org/Qwen4-35B-A3B-GGUF, file Qwen4-35B-A3B-Q4_K_M.gguf, 36.0 GB on disk, about 21.9 GB resident (the 14.1 GB per-layer n-gram embedding table stays on disk and is read on demand under llama.cpp's default lazy mode). imatrix-calibrated 4-bit; some tensors kept BF16. KL divergence against BF16 for Q4_K_M is 0.1252 (87.9% same top token); Q6_K 0.0479; Q8_0 0.0359 (card numbers). Optional MTP head: mtp-Qwen4-35B-A3B-Q4_K_M.gguf, 1.3 GB, used with `--spec-type draft-mtp --spec-draft-n-max 3`.
- Local files: model at ~/models/qwen4-35b-a3b/. llama.cpp upstream built separately at /ai/github/llama.cpp-qwen4 (Vulkan, worktree of the existing llama.cpp checkout; the older build the Q4 fallback uses is untouched).
- Hardware: two AMD Radeon AI PRO R9700 (32 GB each, RDNA 4, gfx1201) on Vulkan/RADV; about 120 GB system RAM.
- Comparison target: Inkling 2 Mini 3D Coder on the Loom runtime, about 27 GiB resident on a 32 GB card at 128K context, decode about 108 tok/s median, first token 0.42 s, cached 32K prefix 0.40 s versus 7.7 s cold, cold 120K prefill about 40 s. Both fit on one R9700.
- Why Qwen is NOT on Loom: loom-serve has no models built in; each model is a Loom program written for its architecture (.loom/.loombc). No program exists for Qwen4, and the architecture (Gated DeltaNet, sparse-attention indexer, n-gram embeddings, hyper-connection residuals) would need new work. A Loom port is a separate decision for the owner.
- Caveats for any comparison: Inkling runs on a hand-tuned runtime (Loom) in its own quantisation; Qwen runs through llama.cpp Vulkan in a standard Q4_K_M GGUF. Speed differences mix runtime and model; quality differences mix model and quantisation.
