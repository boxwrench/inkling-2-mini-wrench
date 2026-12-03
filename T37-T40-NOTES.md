# T37–T40 notes (Godot pagoda + Blender shot, low, pi 1.7.0 + merged adapter)

All runs n=1 per arm, `low`, `maxTokens` 32768, temperature 1.0, card `128k-sampler-pi`.
Metrics from `bench-suite-local/verify_t39d.py` + `collect.py` (sessions/*.jsonl + metrics pair).
Time split: model side = sum gaps toolResult→next assistant; tool wait = assistant→toolResult.

| Run | Arm / setup | Exit / cap | Grade (file) | Steps / tools / out tok | Cache / dec | Model → tool |
|---|---|---|---|---|---|---|
| T37 low (E052) | `gd_t3`, no vision, `guidance_v3`, unfixed env | 124 / 7200 s | 6/7 (`t37-gd-t3-low/gd_t3/grade.log`) | 147 / 146 / 101,525 | 97.5% / 67.8 tok/s | 1.7 m → 118.3 m |
| T37 vision (E053) | `gd_t3`, vision, `guidance_v3`, unfixed env | 124 / 7200 s | 3/5 (`t37-gd-t3-low-vision/gd_t3/grade.log`) | 95 / 94 / 50,882 | 88.3% / 65.8 tok/s | 0.0 m → 120.0 m |
| T38 gd (E054) | `gd_t3`, kit, `guidance_v4`, vision | 124 / 7200 s | 7/7, 0 script errors (`t38-gd-t3-kit-low-vision/gd_t3/grade.log`) | 474 / 473 / 206,548 | 79.8% / 42.2 tok/s | 3.6 m → 115.7 m |
| T38 bl (E055) | `bl_t3`, kit, `guidance_v4`, vision | 124 / 5400 s | no auto grade; eye: night five-tier pagoda (`_previews/t38-bl-t3-kit-render3.png`) | 310 / 310 / 164,139 | 56.5% / 34.3 tok/s | 1.3 m → 88.6 m |
| T40 gd (E056) | `gd_t3`, NO kit, `guidance_v3`, fixed tools, vision | 124 / 7200 s | 1/1 = NOT a pass (see below) | 449 / 449 / 238,652 | 80.5% / 47.4 tok/s | 3.3 m → 116.7 m |

T37 numbers are unfixed environment: `| tail` hid script errors, no guard, no `godot-shot` discipline.
Both hit the 7200 s cap; games were broken/blank (`t37-*-game.mp4/png`; kit control `kit-control-scene.png` renders).
Kit control (`kit/template` via `preview.py`) proves 3D works; T37 grades are harness failures, not model ceilings.

## Harness fixes (T37 → T38/T40)

`bench-suite-local/run_pi.sh` `gd_*` note: `--quit-after N` always, `godot-shot <folder> <out.png>` (854x480 2x2 sheet) to look,
read trailing `SCRIPT ERRORS FOUND` block, `--headless` never for looking. Guard at `tools/godot/` + `tools/bin/godot-shot`.
`bash -n bench-suite-local/run_pi.sh` passes now. T38 bl log `run_pi.sh line 239 unexpected EOF` came from the script
being edited while the run was in progress; not a bug.

Counts in session (substring lines): T38 gd `godot-shot` 7, `SCRIPT ERRORS FOUND` 28; T40 gd `godot-shot` 8, `SCRIPT ERRORS FOUND` 35.
T38 gd final `grade.log` 7/7 with 0 script errors shows the guard loop works when the model fixes errors.

## Kit vs no-kit confound

T38 uses `KIT=godot`/`blender` (`bench-suite-local/kits/`) — the kit gives libraries, CC0 assets, a working template and tools
in `./kit` plus `kit/README.md`/`kit/AGENTS.md`. T40 is `guidance_v3` with NO kit, fixed tools only. Kit vs no-kit therefore
confounds harness fixes with assets + template. Do not read E054 7/7 vs E056 1/1 as a kit effect alone.

## T40 no-main-scene result

T40 `game/project.godot` has `run/main_scene=""`; `godot --path game` prints `Error: Can't run project: no main scene defined`
(`t40-gd-t3-low-vision-fixed-now.log`). `grade.log` shows only `PASS autoload Game exists / 1/1 passed` and stops at its first check.
This is a deliverable failure (game never bootable), not a grader or harness failure. `godot_checks.json` has only that one check.

## What is not known

- T38 bl eye grade only: no automated `bl_t3` grader, no score file; render3 is one still, not a rubric.
- T38 bl EPIPE at 848 s (`t38-bl-t3-kit-low-vision-failed-epipe-0912`, exit 1): set aside, cause not confirmed (client write EPIPE, server healthy).
- T40: whether the model would pass with a main scene set — not measured (would need a re-run).
- Kit effect size, vision cost net of cache-loss, and `high` levels — not measured.
- `t40-gd-t3-low-vision-fixed-now.log` has no PNG (game cannot run); `_previews/t38-gd-t3-kit-low-vision-now.png` is T38 gd.

## Files

Runs: `bench-runs/capability/t37-gd-t3-low/`, `t37-gd-t3-low-vision/`, `t38-gd-t3-kit-low-vision/gd_t3/`,
`t38-bl-t3-kit-low-vision/bl_t3/`, `t40-gd-t3-low-vision-fixed/gd_t3/`; logs under `benchmarks/results/loom-rt/T37|T38|T40/`.
Metrics script: `bench-suite-local/verify_t39d.py`; collector: `bench-suite-local/collect.py`.
Previews: `bench-runs/capability/_previews/` (`t37-*`, `t38-*`, `kit-control-scene.png`, `t38-gd-t3-kit-low-vision-now.png`, `t38-bl-t3-kit-render3.png`).
