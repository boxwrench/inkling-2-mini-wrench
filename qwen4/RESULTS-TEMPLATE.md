# Results (to fill)

Fill tables as runs finish. Every number needs a named file. Read values from qwen4/FACTS.md are marked with the source. Empty Qwen columns stay empty until measured.

## Speed

| Measure | Qwen4-35B-A3B (llama.cpp Vulkan, Q4_K_M) | Inkling 2 Mini 3D Coder (Loom) | Source / note |
| --- | --- | --- | --- |
| Decode tok/s at depth 0 |  | not measured | Inkling overall median about 108 tok/s is in qwen4/FACTS.md; per-depth decode is not in FACTS.md |
| Decode tok/s at depth 8K |  | not measured | See note above |
| Decode tok/s at depth 32K |  | not measured | See note above |
| Decode tok/s at depth 64K |  | not measured | See note above |
| Decode tok/s at depth 128K |  | not measured | See note above |
| Cold prefill |  | about 40 s at 120K | qwen4/FACTS.md |
| Time to first token |  | 0.42 s | qwen4/FACTS.md |
| Memory used |  | about 27 GiB resident at 128K | qwen4/FACTS.md |

Notes on cached prefix (read values, not a table row): Inkling cached 32K prefix 0.40 s versus 7.7 s cold. Source: qwen4/FACTS.md. Add Qwen cached-prefix numbers only from saved llama-bench or server output.

## Tasks

One row per task per harness per effort. The first planned cell for each task is pi at low. Add high rows only where a second look was run.

| Task | Harness | Effort | Wall time | Stopped at | Checker | Screenshots viewed | By-eye note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Lighthouse | pi | low |  |  |  |  |  |
| Lighthouse | DSH | low |  |  |  |  |  |
| Shader cottage | pi | low |  |  |  |  |  |
| Shader cottage | DSH | low |  |  |  |  |  |
| Shader space | pi | low |  |  |  |  |  |
| Shader space | DSH | low |  |  |  |  |  |
| Voxel pagoda | pi | low |  |  |  |  |  |
| Voxel pagoda | DSH | low |  |  |  |  |  |
| Dusk-pagoda showpiece | pi | low |  |  |  |  |  |
| Dusk-pagoda showpiece | DSH | low |  |  |  |  |  |

Checker means the local checker pass count (for example 8/8) with the checker output file named in the run folder. By-eye note is a short sentence from a named reviewer who viewed the screenshots. Never merge the two.

## Faults

| Fault | Seen (yes/no) | Detail (which run, what happened) |
| --- | --- | --- |
| Empty replies (no text and no tool call) |  |  |
| Hangs (no progress, server or tool side) |  |  |
| Tool-call problems (bad arguments, dropped calls, transport retries) |  |  |

Record each fault with the run label and the log file. See PRODUCTION-INSIGHTS.md for Inkling examples (empty replies, hung shell command, transport retries).
