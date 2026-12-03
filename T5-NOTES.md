# T5 — Acceptance under production sampling (measured by LongCat, written up by Claude)

Raw: `benchmarks/results/loom-rt/T5/depth0.json`, `depth1.json`. 32K card, GPU 0, temp 1.0, top-p 0.95, top-k 20, seeds 1-3, 256 output tokens, median of 3. LongCat's run ended before writing notes and before restoring production; Claude restored it (persistent unit `inkling-loom-coder.service`, 128K, port 8094) and computed the table from the raw files.

| Prompt | Depth 0 tok/s | Depth 1 tok/s | Ratio | Acceptance (accepted/proposed, seed 1) | Greedy ratio (S1) |
|---|---:|---:|---:|---:|---:|
| Code | 86.1 | 99.7 | 1.16x | 95/159 = 60% | 1.18x (117.1/98.9), 67% |
| Prose | 86.7 | 106.1 | 1.22x | 103/151 = 68% | 1.26x (126.3/100.1), 80% |

Findings:
- Sampling lowers acceptance by about 7-12 points but the depth 1 gain survives (1.16-1.22x against 1.18-1.26x greedy). Drafter work is not urgent.
- **Sampling itself costs decode speed.** Depth 0 falls from 98.9/100.1 tok/s (greedy, S1) to 86.1/86.7 (sampled): about -13%. Depth 1 falls from 117.1/126.3 to 99.7/106.1: about -15%. Same card, context and prompts. Open: confirm with a temperature-0 rerun of `T5-measurement.py` (control), then read the head/sampling path.
