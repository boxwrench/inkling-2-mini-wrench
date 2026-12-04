# Notes (running)

Add one dated entry per run or finding. Keep entries short. Name the evidence file for each claim.

Entry format:

Date: YYYY-MM-DD
Run: (task, harness, effort, or speed check)
What was run: (command or script name; caps and budget-clock settings if a task)
Result: (checker count, wall time, stopped at)
Screenshots: (how many viewed, and by whom)
Faults: (any, or none)
File: (path under qwen4/results/ or other project-relative path)

## Entries

Date: 2026-12-03
Run: docs only, no server or bench runs
What was run: wrote README.md, PLAN.md, RESULTS-TEMPLATE.md and this file from qwen4/FACTS.md, PRODUCTION-INSIGHTS.md, HANDOFF.md, LOOM-LEDGER.md (last 15 rows) and experiments/run-t49-ratio.sh
Result: no Qwen speed or task numbers yet; Inkling reference numbers are read values from qwen4/FACTS.md
Screenshots: none viewed
Faults: none
File: qwen4/RESULTS-TEMPLATE.md

Date: 2026-12-03/04
Run: Qwen4 setup (upstream llama.cpp Vulkan build, model files, smoke test)
What was run: `qwen4/scripts/start-qwen4.sh`, `qwen4/scripts/smoke.py`; upstream worktree at `/ai/github/llama.cpp-qwen4` (detached HEAD `59b71652`, includes “model: qwen4 (#33626)”), built `-DGGML_VULKAN=ON` (Release); model files from `ggml-org/Qwen4-35B-A3B-GGUF`: `Qwen4-35B-A3B-Q4_K_M.gguf` (36,007,915,136 bytes), `mtp-Qwen4-35B-A3B-Q4_K_M.gguf` (1.29 GB), `mmproj-Qwen4-35B-A3B-BF16.gguf` (0.90 GB); server `-ngl 99 -c 131072 -fa on --jinja --reasoning-effort low`, temp 1.0 / top-p 0.95 / top-k 20, one slot, mmproj loaded, up in about 12 s, Vulkan1 (R9700) 26.9 GB during 100K request; pi `qwen4/configs/pi-models.json` port 18497 model `qwen4-35b-a3b`; DSH `qwen4/configs/qwen4-low.cordis.yml` composes
Result: text works; per-request `reasoning_effort` accepted (reasoning 0 / 3 / 14 chars for off / low / high on trivial question); image red square and blue circle correct; function-call `tool_calls` entry; needle at about 21K and 107K prompt tokens (107K: 57.8 s wall, 1,889 tok/s prefill, 63 tok/s decode, while another GPU busy); pi first lighthouse wrote a page and looked at it within two minutes, so tool calls and image reads work; `cache_reuse is not supported by multimodal, it will be disabled`
Screenshots: none viewed (image request described a red square and blue circle correctly, viewed by the model not the author)
Faults: `cache_reuse` disabled for multimodal (slot prefix reuse still applies); Loom not done (no program exists), HIP build Vulkan only, MTP `Q4_MTP=1` untested
File: qwen4/results/setup-log.md

Date: 2026-12-03/04
Run: speed same-method depth curve, Qwen4 (llama.cpp Vulkan, Q4_K_M) vs Inkling (Loom)
What was run: `qwen4/scripts/depth-curve.py` – streaming request, unique filler so no prefix cache, 128 generated tokens, greedy, reasoning off, one R9700 each, 128K context, one pass per depth
Result: at about 150 / 9.5K / 37-38K / 74-76K / 120-124K prompt tokens, Qwen decode 75.5 / 73.7 / 73.4 / 67.9 / 63.8 tok/s and cold TTFT 0.35 / 4.05 / 16.74 / 37.65 / 69.19 s; Inkling decode 115.0 / 102.1 / 72.8 / 61.6 / 46.5 tok/s and cold TTFT 0.15 / 2.11 / 9.26 / 21.73 / 42.27 s; lines cross near 38K, Qwen about 37% faster at 120K, Inkling cold prefill about 1.6 to 2.1 times faster (42 s vs 69 s at 120K); `llama-bench` cross-check on other R9700 decode 78.9 / 76.6 / 76.4 / 72.1 / 66.0 tok/s at 0 / 8K / 32K / 64K / 128K and prompt processing 2,336 / 2,149 / 1,852 / 1,572 / 1,313 tok/s. Raw `depth-curve-inkling.jsonl`, `depth-curve-qwen4.jsonl`
Screenshots: none viewed
Faults: one pass per depth, treat differences of a few percent as noise; different model, runtime and quantisation (Loom hand-tuned vs llama.cpp-Vulkan Q4_K_M)
File: qwen4/results/speed.md

Date: 2026-12-03/04
Run: low-effort task runs on pi with S4r (five runs, one run each)
What was run: pi 1.7.0, llama.cpp Vulkan server, Q4_K_M, context 131072, `maxTokens` 32768, temperature 1.0, vision on, `BUDGET_MODE=floor2` phases 30/70/90 floor 40 with v1 AGENTS.md text (variant S4r, same as Inkling T47-T49 clock runs effectively got); caps 1200 s (lighthouse, shader cottage, shader space), 1800 s (voxel pagoda), 3600 s (showpiece); raw `bench-runs/capability/<label>/`, logs `qwen4/results/logs/<label>.log`
Result: Lighthouse (`q4-lighthouse-S4r-low`): 585 s, stopped at 47%, checker 8/8, 23 turns, 22,575 output tokens. Shader cottage (`q4-shader-cottage-S4r-low`): 736 s, stopped at 60%, 7/7, 37 turns, 42,773 tokens. Shader space (`q4-shader-space-S4r-low`): 496 s, stopped at 41%, 7/7, 34 turns, 26,136 tokens. Voxel pagoda (`q4-voxel-vision-S4r-low`): 833 s, stopped at 46%, 7/7, 59 turns, 39,369 tokens. Showpiece (`q4-showpiece-S4r-low`): 2,266 s, stopped at 62%, 7/7, 80 turns, 128,854 tokens. Every run stopped by itself (no cap hit)
Screenshots: 10 / 12 / 10 / 20 / 25 viewed respectively (by the owner's assistant from screenshots; checker frames and `chrome-shot` stills – checker cannot see content, see `qwen4/results/byeye.md`)
Faults: none for stopping; by-eye notes: lighthouse beam not clearly visible, shader cottage and shader space heavy (about 1.1 s and 0.9 s per frame in software Chrome), voxel pagoda fairly dark, showpiece pond/koi hard to read and waterfall not visible in first frame
File: qwen4/results/runs-low.md

## Insights for production

Write entries here so they can be copied into PRODUCTION-INSIGHTS.md at the repo root. Each entry needs the evidence file name. The owner does the copying.

Entry format for copying:

- **(One plain line: what the result says.)** One or two sentences of evidence with file names. Note that each cell is one run unless stated otherwise.

Date: YYYY-MM-DD
Insight: (the one line above)
Evidence: (project-relative file names, for example qwen4/results/...)
Run: (task, harness, effort, caps)
