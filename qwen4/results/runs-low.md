# Qwen4-35B-A3B task runs, low effort (data file for the docs; numbers copied from run.json, the checker logs and run-profile.py output)

All: pi 1.7.0, llama.cpp Vulkan server, Q4_K_M, context 131072, maxTokens 32768, temperature 1.0, vision on, `BUDGET_MODE=floor2` phases 30/70/90 floor 40 with the v1 AGENTS.md text (variant S4r, same as what the Inkling T47-T49 clock runs effectively got). One run per cell. "Stopped at" is the last budget-clock percentage; every run ended by itself (no cap hit). Raw: bench-runs/capability/<label>/, logs qwen4/results/logs/<label>.log.

| Task (label) | Cap | Wall | Stopped at | Checker | Turns | Output tokens | Screenshots viewed | Checker frame time (software Chrome) |
|---|---|---|---|---|---|---|---|---|
| Lighthouse (q4-lighthouse-S4r-low) | 1200 s | 585 s | 47% | 8/8 | 23 | 22,575 | 10 | 106 ms |
| Shader cottage (q4-shader-cottage-S4r-low) | 1200 s | 736 s | 60% | 7/7 | 37 | 42,773 | 12 | 1,138 ms |
| Shader space (q4-shader-space-S4r-low) | 1200 s | 496 s | 41% | 7/7 | 34 | 26,136 | 10 | 896 ms |
| Voxel pagoda (q4-voxel-vision-S4r-low) | 1800 s | 833 s | 46% | 7/7 | 59 | 39,369 | 20 | 1,201 ms |
| Dusk showpiece (q4-showpiece-S4r-low) | 3600 s | 2,266 s | 62% | 7/7 | 80 | 128,854 | 25 | 293 ms |

Inkling 2 Mini 3D Coder on the same briefs (ledger rows; pi, one run each, different model, runtime and quantisation):
- Lighthouse: floor/status clock arms at low, 459 to 1,131 s, 7/8 or 8/8 (E057, E058).
- Shader cottage: clock runs 555 s (7/7, no cottage in frame) and 1,113 s (6/7, cottage a plain box); no-clock 1,200 s cap (6/7) (E062).
- Shader space: 30/70/90 floor 40: 1,067 s 7/7 but a washed-out pink pattern; 40/85/95 floor 55: 1,156 s 7/7, ringed planet with ball-like islands; 20/50/75 floor 25: 382 s, 4/7, black screen (E063).
- Voxel pagoda: an earlier pair, low 187 s 4/7 (before the screenshot tool and clock) and high 3,217 s 7/7 (E-rows for T36).
- Dusk showpiece: low 3,601 s cap 7/7 (old wording), high 2,386 s 6/7, low with end-of-run lines 1,902 s 6/7 (E060, E061).

Speed (same script, one R9700 each): see qwen4/results/speed.md. Runs still in progress when this file was written: Qwen showpiece at high (GPU 0), and shader space, lighthouse, voxel pagoda, shader cottage at high with more generous caps (GPU 1). Do not invent their results; mark them "running" or leave them out.
