# Comparison plan: Qwen4-35B-A3B versus Inkling 2 Mini 3D Coder

Rule: one run per cell, no sweeps, stop when a decision is clear.

Sources: model facts and Inkling reference numbers are from qwen4/FACTS.md. Task caps and budget-clock settings are from LOOM-LEDGER.md (last 15 rows, E049 to E063) and HANDOFF.md status section (2026-12-03). Launcher and budget-clock pattern is from experiments/run-t49-ratio.sh. Production lessons are from PRODUCTION-INSIGHTS.md at the repo root.

## 1. Setup and smoke test of llama-server

The owner's assistant does this step. The list below is left as a checklist. Each item is marked TODO verify until it has been run once on the bench machine and the output saved under qwen4/results/.

1. Build or open the separate upstream llama.cpp Vulkan build for Qwen4. TODO verify: record the build commit and date in qwen4/results/setup-log.md.
2. Confirm the Q4_K_M GGUF file named in qwen4/FACTS.md is present and readable. Do not copy the file into this folder. TODO verify: record file size and date in qwen4/results/setup-log.md.
3. Start llama-server on one R9700 with Vulkan, 128K context, and the Q4_K_M file. TODO verify: save the start command and the boot log.
4. Send a short text request and a short image request. Check that both return without error. TODO verify: save both replies.
5. Send one long-context request near 128K. Check that it returns without out-of-memory errors. TODO verify: save the reply and the memory figure.
6. Confirm the server exposes the same API shape the harnesses expect (OpenAI-compatible chat endpoint). TODO verify: record the endpoint URL in qwen4/results/setup-log.md.
7. Only after 1 to 6 pass, point pi and DSH at the server. Do not run tasks before the smoke test passes.

## 2. Speed

Run speed checks before tasks. Use llama-bench for decode and prefill.

- Decode tokens per second at context depths 0, 8K, 32K, 64K and 128K. Run each depth once. Record the full llama-bench output under qwen4/results/.
- Cold prefill time at each depth. Cold means a fresh prefix with no cache reuse.
- Time to first token at each depth.
- Memory used (resident) at each depth.
- Compare with Inkling numbers in qwen4/FACTS.md: decode about 108 tok/s median, first token 0.42 s, cached 32K prefix 0.40 s versus 7.7 s cold, cold 120K prefill about 40 s, about 27 GiB resident at 128K. Record the Inkling source next to each number in qwen4/RESULTS-TEMPLATE.md.
- Fill the speed table while the commands run. Do not put a number in the table unless the command output file is named in the notes column.

## 3. Tasks

Run in order, cheap first. One run each at reasoning low. Then run reasoning high only where a task needs a second look.

1. Lighthouse. Cap 1200 s. Source: LOOM-LEDGER.md E057 and E058 (T42/T43 clock arms). Same brief, same checker, same guidance as the Inkling pi runs.
2. Shader cottage. Cap 1200 s (the 1200 s with-clock run). Source: LOOM-LEDGER.md E062. Note the 600 s variant in that row; use the 1200 s cap for the comparison so the runs match.
3. Shader space. Cap 1200 s. Source: LOOM-LEDGER.md E063 and experiments/run-t49-ratio.sh.
4. Voxel pagoda. Cap 1800 s (the suite default is 2700 s; Inkling's voxel runs predate the clock, so this is a new matched pair, run on Inkling too if we want a comparison). This is the `voxel_vision` arm (vision tools on).
5. Dusk-pagoda showpiece. Cap 3600 s. Source: LOOM-LEDGER.md E060. This is the pagoda_showpiece arm. Run it last.

Rules for every task:

- Same caps as the Inkling runs listed above. No longer caps for Qwen.
- Same budget-clock settings as the Inkling runs T47 to T49: `BUDGET_MODE=floor2`, phases 30/70/90, floor 40. Note the effective text those runs received was the older v1 AGENTS.md text, not the intended new paragraph (LOOM-LEDGER.md E063, a launcher naming slip). For a like-for-like comparison the Qwen runs use variant `S4r` (floor2 plus v1 text) in `qwen4/scripts/run-qwen4-bench.sh`. `S4v2` is the intended new wording; run it on both models later if we want to test it.
- Same brief text and same guidance directory as the Inkling run for that task. Do not add new instructions for Qwen.
- Use the reasoning effort levels Qwen supports: off, low, high, xhigh (source: qwen4/FACTS.md). The plan asks for low first, then high only where needed. Do not test off or xhigh unless the owner asks.
- One run per task per harness per effort. No repeats to chase a better score. If a run hits its cap, record the cap and stop. Do not re-run on your own.

## 4. Two harnesses: pi and DSH

Run each task under both harnesses when the budget allows.

- pi: same pi version (1.7.0), same maxTokens 32768, same context window 131072, same temperature 1.0 as HANDOFF.md states for the Inkling pi runs. Point it at the llama-server endpoint from step 1. Use the same keep-last-images setup as the Inkling runs.
- DSH: model patch `qwen4/configs/qwen4-low.cordis.yml` composes (checked with `dsh --dump-config`). DSH has its own suite launchers (`bench-suite-local/run_suite.sh` for the voxel arms, `capability/run_capability.sh` for CAD, Blender and Godot); they do not cover our lighthouse and shader briefs. So the first pass is pi (all five tasks), and the DSH leg is run on the arms DSH can drive (voxel first). To be settled with the owner after the pi results.
- Keep the two harnesses separate. Do not mix pi results with DSH results.

## 5. How results are scored

Two scores. Never merge them into one number.

- Local checker pass count (for example 8/8 or 7/7). Record the exact checker name and output file. Note that the checker cannot see content. Source: PRODUCTION-INSIGHTS.md (checker passed 7/7 with no cottage; a pink pattern passed 7/7 with no scene).
- By-eye rating from screenshots. The owner or a named reviewer looks at real screenshots (not placeholders) and records a short note: what the picture shows, what is missing, and whether the subject is present. Record how many screenshots were viewed.

Report both scores for every run in qwen4/RESULTS-TEMPLATE.md.

## 6. What would change the plan

- If llama-server will not start, will not hold 128K context, or will not accept image input, pause the plan and ask the owner. Do not switch to a different server or a different quantisation without asking.
- If Qwen fails at low on a task but the failure looks like a harness or chat-template fault, fix the harness and run that task once more. If the failure looks like a model limit, run high once and record it.
- If a task hits its cap with no deliverable, record the cap and stop. Do not extend the cap.
- If speed at 128K is far below Inkling (for example it cannot finish a normal agent session inside the cap), say so plainly and ask the owner whether to keep going.
- If a second look at high changes the picture for one task, do not add high for other tasks unless the owner asks.
