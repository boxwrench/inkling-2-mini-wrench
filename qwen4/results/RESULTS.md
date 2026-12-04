# Results (filled from measured runs)

Measured 2026-12-03/04. Every number below is copied from a named file: speed from
[speed.md](speed.md), task walls and checker counts from [runs-low.md](runs-low.md),
by-eye notes from [byeye.md](byeye.md), setup and model facts from
[setup-log.md](setup-log.md) and [FACTS.md](../FACTS.md), Inkling faults from
[LOOM-LEDGER.md](../../LOOM-LEDGER.md). Read values from FACTS.md are marked with the
source. The checker cannot see content; checker and by-eye are kept in separate columns
and never merged.

Caveats for the whole file: one run per cell, so treat differences of a few percent as
noise (speed.md). Inkling runs on a hand-tuned runtime (Loom) in its own quantisation;
Qwen runs through llama.cpp Vulkan in a standard Q4_K_M GGUF. Speed differences mix
runtime and model; quality differences mix model and quantisation (FACTS.md, speed.md).
Rows marked running were still in progress when runs-low.md was written; their results
are not invented here.

## Speed

One R9700 each, 128K context, same script (`depth-curve.py`: streaming request, unique
filler so no prefix cache, 128 generated tokens, greedy, reasoning off). TTFT is time to
first token for a cold prompt of that length. One pass per depth. Raw:
`depth-curve-qwen4.jsonl`, `depth-curve-inkling.jsonl`. Source for every measured number
in the table below: speed.md.

| Prompt tokens (about) | Qwen4 decode tok/s (llama.cpp Vulkan, Q4_K_M) | Inkling decode tok/s (Loom) | Qwen4 cold first token | Inkling cold first token |
|---|---|---|---|---|
| near 0 (150) | 75.5 | 115.0 | 0.35 s | 0.15 s |
| 9.5K | 73.7 | 102.1 | 4.05 s | 2.11 s |
| 37-38K | 73.4 | 72.8 | 16.74 s | 9.26 s |
| 74-76K | 67.9 | 61.6 | 37.65 s | 21.73 s |
| 120-124K | 63.8 | 46.5 | 69.19 s | 42.27 s |

Notes:

- Decode: Qwen barely falls with context (about 75 to 64 tok/s); the lines cross near
  38K tokens; at 120K Qwen decodes about 37% faster (speed.md).
- Cold prefill favours Inkling by about 1.6 to 2.1 times at every depth (speed.md).
  For the FACTS.md Inkling single numbers (read values, 1,930 prompt vs different
  shapes): first token 0.42 s and cold 120K prefill about 40 s; cached 32K prefix
  0.40 s versus 7.7 s cold. Do not compare those directly to the depth-curve TTFTs
  above.
- Memory: Inkling about 27 GiB resident at 128K (FACTS.md). Qwen about 21.9 GB resident
  in the card sense, with the 14.1 GB per-layer n-gram table on disk under lazy mode
  (FACTS.md); Vulkan1 used 26.9 GB during a 100K-token request (setup-log.md).
- Cross-check by `llama-bench` on the other R9700 (Qwen only, speed.md): decode 78.9 /
  76.6 / 76.4 / 72.1 / 66.0 tok/s at depth 0 / 8K / 32K / 64K / 128K, prompt
  processing 2,336 / 2,149 / 1,852 / 1,572 / 1,313 tok/s. Raw: `llama-bench-vulkan0.md`.

## Tasks

All five low runs: pi 1.7.0, llama.cpp Vulkan server, Q4_K_M, context 131072,
`maxTokens` 32768, temperature 1.0, vision on, `BUDGET_MODE=floor2` phases 30/70/90
floor 40 with v1 AGENTS.md text (variant S4r, same as the Inkling T47-T49 clock runs
effectively got). One run per cell; every run ended by itself (no cap hit).
Raw: `bench-runs/capability/<label>/`, logs `qwen4/results/logs/<label>.log`
(runs-low.md). High runs are still running (runs-low.md); DSH patch composes but no
DSH task run yet (setup-log.md).

| Task | Harness | Effort | Wall time (cap) | Stopped at | Checker | Screenshots viewed | By-eye note | Inkling comparison (same brief, n=1) |
|---|---|---|---|---|---|---|---|---|
| Lighthouse | pi | low | 585 s (cap 1200 s) | 47% | 8/8 | 10 | Red-and-white striped lighthouse with lit lamp on low-poly rocky island, sun glow to stars and moon; beam not clearly visible in saved frames. | floor/status clock arms at low, 459 to 1,131 s, 7/8 or 8/8 (E057, E058) |
| Shader cottage | pi | low | 736 s (cap 1200 s) | 60% | 7/7 | 12 | Proper cottage (roof, chimney, door, glowing windows) on rocky islet, ocean, sun glow, clouds, foam; heavy shader in software Chrome. | 555 s 7/7 with no cottage in frame, and 1,113 s 6/7 with a plain box; no-clock 1,200 s cap 6/7 (E062) |
| Shader space | pi | low | 496 s (cap 1200 s) | 41% | 7/7 | 10 | Swirling ringed planet, purple nebula, floating rocks with crystals, small ship, stars: all five items in the brief; heavy shader in software Chrome. | 1,067 s 7/7 washed-out pink pattern; 1,156 s 7/7 ringed planet with ball-like islands; 382 s 4/7 black screen (E063) |
| Voxel pagoda | pi | low | 833 s (cap 1800 s) | 46% | 7/7 | 20 | Five-tier voxel pagoda with teal roofs and red bands, lanterns, pines, glowing moon, green island; fairly dark overall. | earlier pair: low 187 s 4/7 and high 3,217 s 7/7 (E-rows for T36) |
| Dusk-pagoda showpiece | pi | low | 2,266 s (cap 3600 s) | 62% | 7/7 | 25 | Four rounded white slabs with perforation grid, thin upturned eaves, ringed spire, huge moon, blue ridges, cloud sea, torii, lanterns, bridge, trees, petals; pond and koi hard to read, waterfall not visible in first frame. | low at cap 3,601 s 7/7, high 2,386 s 6/7, low with end-of-run lines 1,902 s 6/7 (E060, E061) |
| Lighthouse | pi | high | running | running | running | running | running | running |
| Shader cottage | pi | high | running | running | running | running | running | running |
| Shader space | pi | high | running | running | running | running | running | running |
| Voxel pagoda | pi | high | running | running | running | running | running | running |
| Dusk-pagoda showpiece | pi | high | running | running | running | running | running | running |
| Lighthouse | DSH | low | not run yet | not run yet | not run yet | not run yet | not run yet | floor/status clock arms at low, 459 to 1,131 s, 7/8 or 8/8 (E057, E058) |
| Shader cottage | DSH | low | not run yet | not run yet | not run yet | not run yet | not run yet | 555 s 7/7 with no cottage in frame, and 1,113 s 6/7 with a plain box; no-clock 1,200 s cap 6/7 (E062) |
| Shader space | DSH | low | not run yet | not run yet | not run yet | not run yet | not run yet | 1,067 s 7/7 washed-out pink pattern; 1,156 s 7/7 ringed planet with ball-like islands; 382 s 4/7 black screen (E063) |
| Voxel pagoda | DSH | low | not run yet | not run yet | not run yet | not run yet | not run yet | earlier pair: low 187 s 4/7 and high 3,217 s 7/7 (E-rows for T36) |
| Dusk-pagoda showpiece | DSH | low | not run yet | not run yet | not run yet | not run yet | not run yet | low at cap 3,601 s 7/7, high 2,386 s 6/7, low with end-of-run lines 1,902 s 6/7 (E060, E061) |

Checker means the local checker pass count with the checker output file named in the
run folder. The Inkling column is the ledger row for that brief (LOOM-LEDGER.md E057,
E058, E060, E061, E062, E063, and the T36 E-rows), each one run, different model,
runtime and quantisation. It is a signal, not a ranking.

## Faults

| Fault | Qwen4 (five low runs) | Detail (which run, what happened) |
|---|---|---|
| Empty replies (no text and no tool call) | none seen so far | No empty-stop recorded in the five low runs; every run ended by itself (runs-low.md). |
| Hangs (no progress, server or tool side) | none seen so far | No hang recorded in the five low runs; every run ended by itself (runs-low.md). Setup smoke, image and tool-call probes all returned without error (setup-log.md). |
| Tool-call problems (bad arguments, dropped calls, transport retries) | none reported | No dropped-call or retry record in the five low runs; a first pi lighthouse run wrote a page and looked at it within two minutes, so tool calls and image reads work through pi (setup-log.md). |

Inkling faults, for comparison (LOOM-LEDGER.md; not Qwen4 faults):

| Fault | Seen (yes/no) | Detail (which run, what happened) |
|---|---|---|
| Empty replies (no text and no tool call) | yes | T49 R0: two attempts (3 s, 45 s), each ended on the FIRST turn with a reasoning-only reply and no tool call, so no result; reply-with-no-tool-call stops now seen 3 times in about 3,000 turns (T43 bl S0, T49 R0, R0b) (E063). |
| Hangs (no progress, server or tool side) | yes | First high `bl_t3` attempt stalled 33 min on a hung `blender -V` (snap Blender) and was restarted from scratch (E059). |
| Tool-call problems (bad arguments, dropped calls, transport retries) | not reported in E059/E063 | No tool-call problem recorded in these two rows. |
