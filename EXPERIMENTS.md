# Experiments tracker

One-page index of everything run or queued. Detail per run is in `LOOM-LEDGER.md` (E-numbers, raw paths); task write-ups are `T*-NOTES.md`; task orders are in `ORDERS.md`; plans in `BENCH-PLAN.md`; open items in `TODO.md`. **Update this file whenever a task finishes or a decision changes** (Claude does it on review).

## Decisions in effect (2026-12-01)
- Runtime: Loom only. LoopCD, Radiance and the Paiton port are dropped (a LoopCD-Logits claim by another author is unverified: see `TODO.md`).
- Production: `inkling-loom-coder.service`, GPU 0, port 8094, card `model-rdna4-markers-128k-sampler.json`, 131,072 context, DSpark depth 1, `INKLING_LOOM_MEMORY=30gib`, chunk pre-selection sampler patch (E026).
- DSH Web uses Loom (`dsh-inkling.yml`; Q4 fallback `dsh-inkling-q4-fallback.yml`, port 8093, stopped). Headless tool-call check passed (`benchmarks/results/loom-rt/dsh-cutover-check.jsonl`); image upload in the web UI is untested.
- Reasoning level default: `low` (Stage 0 evidence: E021-E023; not yet compared against `high` or Paiton).
- Rig: GPU 0 production and DSH; GPU 1 bench (bench Loom on 18495, Paiton on 8195 when run).

## Done
| ID | Question | Result | Verdict | Notes |
|---|---|---|---|---|
| E001-E003 | One-card comparison; Q4 baseline on scene cases | Q4_K_M baseline captured (71 tok/s earlier with DSpark) | BASELINE | ledger |
| E004 | Loom passes the scene gate (G1)? | 7/7 checks incl. vision gantry and tool call | PASS | ledger |
| E006-E010 | DSpark depth (S1) | depth 1 kept: 108.9 tok/s; depths 2 and 3 slower and change greedy output | KEEP depth 1 | ledger |
| E011-E012 | Restore 64K endpoint | works (a 4-token cap expires inside reasoning; use at least 96) | PASS | ledger |
| E013-E014 | 128K context | 120K needle correct, 110 tok/s shallow, 54 at 120K, cold 120K prefill 40 s, 4.4 GiB free; now production | PASS | ledger |
| E015 / T3 | Prefix reuse and the 503 | one retained checkpoint; 0.4 s TTFT at 32K, 0.7 s at 120K when retained; 503 at 120K | PASS | `docs/notes/T3-NOTES.md` |
| T2 | Why verify cost grows with depth | experts merged across rows; cost is bytes (expert union); nothing to change | NO LEAD | `docs/notes/T2-NOTES.md` |
| E016 / T5 | Depth 1 under production sampling | 1.16-1.22x; sampled decode 13-15% slower than greedy | KEEP | `docs/notes/T5-NOTES.md` |
| E017 / T6 | 120K 503 fix | 30 GiB budget removes it, speed unchanged; applied to production | ADOPTED | `docs/notes/T6-NOTES.md` |
| T7b | Sampling cost source | 20 full-vocabulary passes per sampled row, latency-bound | EXPLAINED | `docs/notes/T7b-NOTES.md` |
| E026 / T14 | Sampler patch A/B | +12.6-15.7% sampled decode, greedy and sampled output identical; applied to production | ADOPTED | `docs/notes/T14-NOTES.md` |
| E018 | Sampling controls (T7) | not run; superseded by T7b and E026 | NOT RUN | ledger |
| ROOFLINE | Decode ceilings | short context about 70% of bandwidth wall; long context 50-55% | REFERENCE | `ROOFLINE.md` |
| E019 / T8 | Bench suite runs locally, graders match Nimo | 24/24, 10/10, 7/7 reproduced | PASS | `docs/notes/T8-NOTES.md` |
| E020 / T9 | Lighthouse arm, level patches | arm and checker work; DSH sends the level | PASS | `docs/notes/T9-NOTES.md` |
| E021 | Stage 0 low, `bl_t1` | 23/24 in 96 s | PASS | ledger |
| E022 | Stage 0 low, `lighthouse` | strong scene in 304 s (checker 8/8 after rerun) | PASS | ledger |
| E023 | Stage 0 low, `bl_fix` | failed 1/2 after retries, 142K tokens wasted | FAIL | ledger |
| E024 / T11 | Results collector | works on arms and raw DSH sessions | PASS | `docs/notes/T11-NOTES.md` |
| E025 / T13 | Stacked pi adapter export | 96/96 attention tensors merged, 744-tensor check passes; never loaded | PASS (export) | `docs/notes/T13-NOTES.md` |
| E027 / T17 | `bl_fix` runaway cause | sampler patch excluded; not reproducible in 20 replays; retries ended at about 303 s | NOT REPRODUCED | `docs/notes/T17-NOTES.md` |
| T12 | pi runner | built, dry-run against stub only | READY | `docs/notes/T12-NOTES.md` |
| T20 | LastLoop KV feasibility | capacity lever (halves global KV, about 2 GB at 120K), not a speed lever; 3-6 h, medium-high risk | PARKED | `docs/notes/T20-NOTES.md` |
| E028 / T22 | Long generation cut at about 300 s? | not reproduced via curl or DSH (488 s and 325 s streams uncut); production `maxTokens` 16,384 keeps steps near 150 s | NOT REPRODUCED | `LOOM-LEDGER.md`, `benchmarks/results/loom-rt/T22/` |
| T23 | Lighthouse inline check | checker socket-timeout bug fixed, 8/8 under systemd-run | FIXED | `docs/notes/T23-NOTES.md` |
| (docs) | README refresh, cleanup proposal, Paiton launcher prep | done; nothing deleted | DONE | `README.md`, `CLEANUP-PROPOSAL.md`, `PAITON-PREP.md` |
| T28.1 | Lighthouse checker ignores `tmp/`, `node_modules/`, `sessions/`, `toolkit/`, `vendor/` | copies of `t27c-pi-high` and `t27d-pi-high-2700` now grade 8/8 instead of 0/8 | FIXED | `docs/notes/T28-NOTES.md` |
| E037 / T28 | pi 1.7.0, 32K output, `high`, stacked Coder + adapter on `lighthouse` | 8/8 in 776 s; 66 steps, 65 tools, 50,093 out tok, prompt med/max 35,098 / 94,504 | PASS | `docs/notes/T28-NOTES.md` |
| E038 / T28 | same pi 1.7.0 setup, plain Coder (control) | 8/8 but exit 124 at the 2700 s cap; 151 steps, 148 tools, 137,384 out tok; two Loom context 400s | PASS (truncated at cap) | `docs/notes/T28-NOTES.md` |
| E039 / T29 | voxel pagoda (`voxel_novision`) at `high`, pi 1.7.0 + merged adapter | 7/7 in 1,424 s; 60 steps, 59 tools, 49,382 out tok, prompt med/max 35,950 / 76,658 | PASS | `docs/notes/T29-NOTES.md` |
| E040 / T29b | lighthouse at `low`, same stack | 8/8 in 403 s; 50 steps, 49 tools, 28,115 out tok, prompt med/max 44,996 / 62,330 | PASS | `docs/notes/T29-NOTES.md` |
| E041 / T29b | voxel pagoda at `low`, same stack | 6/7 in 58 s (finished in one turn, not rerun); only `frames_change` fails (1 s diff 0.0179) | 6/7 | `docs/notes/T29-NOTES.md` |
| E042 / T33a | OpenSCAD install, runner wiring, SolidCraft MCP under pi | OpenSCAD 2021.01 headless works; `pi mcp list` connects solidcraft (8 tools); patch 11 diffs round-trip; `cad_sc_t1` parity 7/7 | PASS (prep) | `docs/notes/T33-NOTES.md` |
| E043 / T32 | Blender dawn shot (`bl_t3`) at `low`, pi + merged adapter | 10 s 1920×1080 24 fps `shot.mp4`, `shot.blend`, scripts, poster in 766 s; no wired auto grader (rubric/eye) | PASS (deliverables) | `docs/notes/T32-NOTES.md` |
| E044 / T32 | Blender pagoda generator (`bl_t2`) at `low` | 19/27 (grader unverified on 5.3); pagoda below z=0, no surface relief/emissive; all budgets and glTF checks pass | 19/27 | `docs/notes/T32-NOTES.md` |
| E045 / T32 | Derived Python 2D pagoda movie with sound (`pymovie`) at `low` | 22 s 1280×720 24 fps MP4 with AAC (mean −26.4 dB), contact sheet; checker 6/6 in 134 s | PASS (6/6) | `docs/notes/T32-NOTES.md` |
| E046 / T33b | OpenSCAD printable pagoda (`cad_t3`) at `low`, pi 1.7.0 + merged adapter | 18/24 in 211 s; watertight/bed/height/footprint pass, `support-free` fails on finial + tiers; 7 STLs + `.scad` + renders | 18/24 | `docs/notes/T33-NOTES.md` |
| E047 / T33b | SolidCraft printable pagoda (`cad_sc_t3`) at `low`, same stack | 18/24 in 770 s; SolidCraft MCP driven (18 tool calls); same `support-free` fails; 7 STLs + STEPs + `.sc` + renders | 18/24 | `docs/notes/T33-NOTES.md` |
| E048 / T34 | Derived Python 2D pagoda movie (`pymovie`) at `high`, pi 1.7.0 + merged adapter | 6/6 in 988 s; 77 steps, 53,665 out tok; 60 s 720p30 MP4 with AAC (mean −23.1 dB); `low` pair (E045) 134 s, 22 s 24 fps | PASS (6/6) | `docs/notes/T34-NOTES.md` |
| E049 / T35 | Blender dawn shot (`bl_t3`) at `high`, pi 1.7.0 + merged adapter | exit 124 at the 5400 s cap; 536 steps, 264,469 out tok; no MP4/poster, only `shot.blend` + 6 preview frames; `low` pair (E043) 766 s, 10 s 1080p24 MP4 | TIMED OUT (no deliverable) | `docs/notes/T35-NOTES.md` |
| E050 / T35 | Blender pagoda generator (`bl_t2`) at `high`, same stack | 26/27 in 3140 s (only `surface relief` fails); 270 steps, 160,275 out tok, dec 63.7 tok/s, waste 2.80; `low` pair (E044) 19/27 in 417 s | 26/27 (up from 19/27) | `docs/notes/T35-NOTES.md` |
| E051 / T36 | `low` runs with vision, pi 1.7.0 + merged adapter, keep-last-images (v1→v2→v3 show-once) | wiring PASS (smoke, 6-image no-400); Loom limits: 4 images/request (400) + any image kills prefix cache (bl_t3 5.85M prefill/54.7K decode); voxel 187 s 4/7, lighthouse 767 s 0/8→8/8, bl_t3 3,344 s delivered, g0 voxel high 3,217 s 7/7; speed 108.15 tok/s = baseline; early walls inflated (owner est. ~30/7.5/2.4 min = no file, not vision cost); 480p note + v3 inseparable | PASS (wiring); scores mixed | `T36-NOTES.md` |
| E052 / T37 | Godot pagoda (`gd_t3`) at `low`, no vision, unfixed environment | exit 124 at 7200 s cap; 147 steps, 146 tools, 101,525 out tok, cache 97.5%, dec 67.8 tok/s, model 1.7 m → tool 118.3 m (n=1) | 6/7 (unfixed environment) | `T37-T40-NOTES.md` |
| E053 / T37 | Godot pagoda (`gd_t3`) at `low` with vision, unfixed environment | exit 124 at 7200 s cap; 95 steps, 94 tools, 50,882 out tok, cache 88.3%, dec 65.8 tok/s, model 0.0 m → tool 120.0 m (n=1) | 3/5 (unfixed environment) | `T37-T40-NOTES.md` |
| E054 / T38 | Godot pagoda (`gd_t3`) at `low` with kit, `guidance_v4`, vision | exit 124 at 7200 s cap; 474 steps, 473 tools, 206,548 out tok, cache 79.8%, dec 42.2 tok/s, model 3.6 m → tool 115.7 m (n=1); grade 7/7, 0 script errors; `godot-shot` 7 lines, guard 28; kit confounded (assets + template) | 7/7 (kit; confounded) | `T37-T40-NOTES.md` |
| E055 / T38 | Blender dawn shot (`bl_t3`) at `low` with kit, vision | exit 124 at 5400 s cap; 310 steps, 310 tools, 164,139 out tok, cache 56.5%, dec 34.3 tok/s, model 1.3 m → tool 88.6 m (n=1); no auto grade, eye-judged five-tier night render (`t38-bl-t3-kit-render3.png`); earlier EPIPE at 848 s set aside, cause not confirmed | TIMED OUT (delivered; eye) | `T37-T40-NOTES.md` |
| E056 / T40 | Godot pagoda (`gd_t3`) at `low` with vision, fixed tools, NO kit | exit 124 at 7200 s cap; 449 steps, 449 tools, 238,652 out tok, cache 80.5%, dec 47.4 tok/s, model 3.3 m → tool 116.7 m (n=1); `grade.log` 1/1 NOT a pass (`run/main_scene=""`, grader stops at first check); `godot-shot` 8 lines, guard 35 | 1/1 (NOT a pass) | `T37-T40-NOTES.md` |
| E057 / T41-T42 | Budget clock + stopping policy, lighthouse `low`, cap 1200 s, `chrome-shot` for all | T41 v1 stopped at 104 s (7/8); T42: no clock 1,200 s (cap, 8/8), status-only 1,010 s (8/8), floor 793 s (8/8), verify phase 1,009 s (7/8) | n=1 each; screenshot tool mattered most, clocks finished 16-34% sooner; repeat and try `bl_t3` next |
| E058 / T43 | Repeats of clock arms on lighthouse (S1, S2 x4 incl. T42, S0 x2) and `bl_t3` S0 vs S2, `low`, cap 5400 s on Blender | S2 delivered the Blender video (4,523 s); S0 ended on one empty reply at 417 s | See `LOOM-LEDGER.md` E058 |
| E059 / T44-T45 | `bl_t3` floor clock at `high`; `bl_t3` no clock at `low` rerun; cap 5400 s | High delivered (4,561 s) but not better by eye; no-clock hit the cap with no video | See `LOOM-LEDGER.md` E059 |
| E060 / T46 | Dusk-pagoda showpiece, floor clock, `low` vs `high`, cap 3600 s | High better by eye and sooner (2,386 s vs cap) | See `LOOM-LEDGER.md` E060 |
| E061 / T47 | Dusk-pagoda `low` with new stop wording (floor2 + v2) | Stopped itself at 1,902 s (52% of budget) | See `LOOM-LEDGER.md` E061 |
| E062 / T48 | Shader cottage at caps 600/1200 s, with and without clock, plus Ember reference | Clock runs stopped themselves; no-clock hit the cap; checker blind to content | See `LOOM-LEDGER.md` E062 |
| E063 / T49 | Budget-ratio sweep on shader_space (RA/RB/RC/no clock) plus correction of the T47-T48 wording label | Only RC (40/85/95, floor 55) produced the scene; RB stopped at 31%; RA passed 7/7 with a broken picture; no-clock failed to start twice | See `LOOM-LEDGER.md` E063 |
| E064 / Qwen setup | Qwen4 upstream Vulkan build, smoke test, same-method depth curve vs Inkling | Qwen decode 75.5 to 63.8 tok/s (150 to 120-124K), Inkling 115.0 to 46.5 tok/s; Inkling cold prefill 1.6 to 2.1 times faster | See `LOOM-LEDGER.md` E064, `qwen4/results/setup-log.md`, `qwen4/results/speed.md` (Evidence and later runs now live in https://github.com/boxwrench/qwen4-35b-a3b-wrench, results/.) |
| E065 / Qwen low | Qwen4 low-effort pi runs with S4r (lighthouse, shader cottage, shader space, voxel pagoda, showpiece), one run each | All five stopped by themselves; checker 8/8 lighthouse, 7/7 others; by-eye closer to briefs than Inkling same-brief runs | See `LOOM-LEDGER.md` E065, `qwen4/results/runs-low.md`, `qwen4/results/byeye.md` (Evidence and later runs now live in https://github.com/boxwrench/qwen4-35b-a3b-wrench, results/.) |

## In flight
T32 done (E043-E045: `bl_t3`, `bl_t2`, derived `pymovie`, all at `low` with pi 1.7.0 + merged
adapter). T33a done (E042: OpenSCAD installed, SolidCraft MCP wired under pi, patch 14 diffs). T33b
done (E046-E047: `cad_t3`, `cad_sc_t3`, both 18/24 at `low`). T34 done (E048: derived `pymovie` at
`high`, 6/6 in 988 s). T35 done (E049-E050: `bl_t3` at `high` timed out at the 5400 s cap with no
MP4/poster; `bl_t2` at `high` 26/27 in 3140 s, up from 19/27 at `low`). GPU 1 is free; the bench
Loom is stopped.

## Queued
1. **CAD cheap arms (only if the owner asks):** `cad_t1` / `cad_sc_t1` at `low` (cap 2700 s each).
   The pagoda grader's parity on this machine is inferred from the shared `check_cad.py` functions
   (`cad_sc_t1` bracket 7/7); no fresh Nimo reference was fetched.
2. **CAD choice is moot for the run:** T33a installed OpenSCAD and wired SolidCraft, so both
   `cad_t*` and `cad_sc_t*` are runnable; the owner only picks which arm to run.
(T21 attribution and T18 prefill chunk size are parked.)

## Parked (new evidence needed)
Long-context attention and KV tuning, LastLoop KV (capacity), fp8 KV, lower-bit attention weights, drafter work, Q8, stacked-adapter load test, pi Stage 2, the `high` reasoning run, further Loom schedule work.
