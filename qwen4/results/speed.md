# Speed: Qwen4-35B-A3B (llama.cpp Vulkan, Q4_K_M) against Inkling 2 Mini 3D Coder (Loom)

One R9700 each, 128K context, same script (`qwen4/scripts/depth-curve.py`: streaming request, unique filler so no prefix cache, 128 generated tokens, greedy, reasoning off). TTFT is time to first token for a cold prompt of that length. One pass per depth, so treat differences of a few percent as noise. Raw: `depth-curve-inkling.jsonl`, `depth-curve-qwen4.jsonl`.

| Prompt tokens (about) | Inkling decode tok/s | Qwen4 decode tok/s | Inkling cold TTFT | Qwen4 cold TTFT |
|---|---|---|---|---|
| near 0 (150) | 115.0 | 75.5 | 0.15 s | 0.35 s |
| 9.5K | 102.1 | 73.7 | 2.11 s | 4.05 s |
| 37-38K | 72.8 | 73.4 | 9.26 s | 16.74 s |
| 74-76K | 61.6 | 67.9 | 21.73 s | 37.65 s |
| 120-124K | 46.5 | 63.8 | 42.27 s | 69.19 s |

Cross-check with `llama-bench` on the other R9700 (`llama-bench-vulkan0.md`): decode 78.9 / 76.6 / 76.4 / 72.1 / 66.0 tok/s at depth 0 / 8K / 32K / 64K / 128K, prompt processing 2,336 / 2,149 / 1,852 / 1,572 / 1,313 tok/s.

Reading it:
- Qwen's decode barely falls with context (about 75 to 64 tok/s across the whole window), as expected from a hybrid with linear attention. Inkling starts far faster and falls to 46.5 tok/s at 124K; the lines cross near 38K tokens, and at 120K Qwen decodes about 37% faster.
- Inkling's cold prefill is about 1.6 to 2.1 times faster at every depth (for example 42 s against 69 s at 120K).
- These are runtime plus model together: Loom is a hand-tuned runtime, llama.cpp-Vulkan is general. A HIP build might narrow the gap; not tried.
- For an agent session that mostly sits between 50K and 100K context, decode is roughly even to slightly in Qwen's favour and prefill favours Inkling; prompt caching reduces how often prefill matters. The task runs say more than this table.
