# T35 — Blender arms at `high` (pi 1.7.0 + merged adapter + guidance)

Done 2026-12-02. GPU 1 only: bench Loom `inkling-loom-bench`, device
`amdgpu://id/000000e200000081013dbf7dd7035513`, port 18495, card `128k-sampler-pi`, preset `chat`
(depth 1), `INKLING_LOOM_MEMORY=30gib`. Production `inkling-loom-coder.service`, GPU 0 and port
8094 were never touched. No `/tmp`; all scratch is under `benchmarks/results/loom-rt/T35/`.
`~/.pi/agent` was not read: pi 1.7.0 ran with
`PI_AGENT_DIR=benchmarks/results/loom-rt/T32/pi-agent` (the same dir T32/T34 used), so
`auth.json` was not touched. No `*/hidden/*` file was opened; the Blender grader was run, not
read. One run per arm, no repeat.

Stack (same as T32/T34): pi 1.7.0 (`tools/pi-1.7.0/node_modules/.bin/pi`), merged adapter model
(`128k-sampler-pi`), `maxTokens` 32768, context 131072, temperature 1.0,
`MODEL_URL=http://127.0.0.1:18495/v1`, `GUIDE=1 GUIDE_DIR=guidance_v3`, `--thinking high`.
Only the labels, level and caps differ from T32's launch command; `ISO_BASE` moved to the T35
scratch dir (as T34 did).

Bench boot: `/v1/models` reported `context_length` 131072; boot smoke "Say OK" returned `OK`
(40 completion tokens). GPU 1: 60 MB before, 549 MB after boot, 26.14 GB after `bl_t3`, 60 MB
after stopping the unit.

## Exact run commands (for the record)

Bench Loom:

```
systemd-run --user --unit=inkling-loom-bench --working-directory=$PWD \
  --setenv=INKLING_LOOM_DEVICE=amdgpu://id/000000e200000081013dbf7dd7035513 \
  --setenv=INKLING_LOOM_CONTEXT=128k-sampler-pi --setenv=INKLING_LOOM_PRESET=chat \
  --setenv=INKLING_LOOM_MEMORY=30gib --setenv=INKLING_LOOM_PORT=18495 \
  bash experiments/run-loom-coder.sh
```

Arms (one `systemd-run --user --unit=<name> --working-directory=$PWD` each, same env block,
differing only in `ARMS`/`LABEL`/`CAP`):

```
PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi \
PI_AGENT_DIR=$PWD/benchmarks/results/loom-rt/T32/pi-agent \
MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local THINKING=high \
GUIDE=1 GUIDE_DIR=guidance_v3 MODEL_URL=http://127.0.0.1:18495/v1 \
ARMS=bl_t3 LABEL=t35-bl-t3-high CAP=5400 \
ISO_BASE=$PWD/benchmarks/results/loom-rt/T35/pi-iso OUT=$PWD/bench-runs/capability/t35-bl-t3-high \
  bash bench-suite-local/run_pi.sh
# bl_t2: ARMS=bl_t2 LABEL=t35-bl-t2-high CAP=3600 OUT=.../t35-bl-t2-high
```

Stop: `systemctl --user stop inkling-loom-bench` (GPU 1 back to 60 MB).

## Runs

`collect.py` table (raw `benchmarks/results/loom-rt/T35/logs/collect-all.txt`); the `low` rows are
`benchmarks/results/loom-rt/T32/logs/collect-all.txt`:

| run | arm | level | score | wall | steps | out tok | tools | cont | dec tok/s | waste | prompt med | prompt max | cache% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| t32-bl-t3-low | bl_t3 | low | — | 12.8m (766 s) | 92 | 33,659 | 91 | 0 | — | — | 40,408 | 63,817 | 99.1% |
| t35-bl-t3-high | bl_t3 | high | — | 90.0m (5400 s, cap) | 536 | 264,469 | 534 | 0 | — | — | 66,791 | 114,635 | 99.2% |
| t32-bl-t2-low | bl_t2 | low | 19/27 | 7.0m (417 s) | 74 | 24,044 | 73 | 0 | — | — | 29,027 | 40,562 | 99.2% |
| t35-bl-t2-high | bl_t2 | high | 26/27 | 52.3m (3140 s) | 270 | 160,275 | 269 | 0 | 63.7 | 2.80 | 81,534 | 114,905 | 99.2% |

`dec tok/s` and `waste` for `bl_t2` come from the Loom `/metrics` before/after pair that
`run_pi.sh` now saves on every call (an owner request, already on disk before T35; T35 did not
change the runner). `bl_t3` has no pair because the arm was killed at the cap before the final
snapshot. `retr` is 0: pi has no `llm/retry` event.

### t35-bl-t3-high — Blender cinematic dawn shot (`bl_t3`, cap 5400 s)

- **exit 124 (timed out at the cap)**, wall 5,400 s, 536 steps, 534 tool calls, 0 continues,
  264,469 output tokens. Session stops: 534 `toolUse`, 1 `error`, 1 `aborted` (the cap).
- **No `shot.mp4` and no `poster.png` were produced.** The run was still iterating when the cap
  killed it (the last event is a thinking block about replacing the camera keyframes with a
  `TRACK_TO` constraint). What exists in
  `bench-runs/capability/t35-bl-t3-high/bl_t3/`:
  - `shot.blend` (376 KB) and `shot.blend1`;
  - `frames/` — six preview PNGs at even intervals: `frame_001.png`, `frame_030.png`,
    `frame_060.png`, `frame_120.png`, `frame_180.png`, `frame_240.png` (served on port 8098, e.g.
    `http://127.0.0.1:8098/t35-bl-t3-high/bl_t3/frames/frame_001.png`, verified `200 image/png`);
  - `build_scene.py`, `render_shot.py`, `render_one.py`, `run240.py`, many small probe scripts,
    `pi.out`/`pi.err` (`pi.err`: `Request was aborted`).
- The frames are not a finished shot: `frame_001` is a top-down view of the pagoda and
  `frame_240` is an extreme close-up of orange geometry (the camera is inside/too close). The
  low run's `poster.png` was at least a composed close-up of the eaves.
- Reading: `high` spent 7.0× the wall time and 7.9× the output tokens of `low` and still did not
  reach the deliverable; most of the extra work was camera aim/tracking, lighting and bird
  placement probes (536 steps, 5 compactions).

### t35-bl-t2-high — Blender pagoda generator (`bl_t2`, cap 3600 s)

- exit 0, wall 3,140 s, 270 steps, 269 tool calls, 0 continues, 160,275 output tokens.
- `grade.log`: **26/27 passed** (grader run automatically by the runner). The grader is still
  **unverified on Blender 5.3** (local Blender is 5.3.0, the brief targets 5.2 LTS), the same
  caveat as T32.
- The single failure is `final stage: surface relief (bump/normal/displacement) used` (0).
  Everything else passes: pagoda on z=0 and centred at N=3/5/7/9 (zmin 0.000, centre 0.00),
  turntable 358.5° over frames 1–240 at 24 fps, build < 60 s at every N, 55,584 triangles at N=9,
  height grows with tiers, deterministic seed, seed changes details within 10%, `pagoda5.glb`
  re-imports (7 meshes, 7 materials), `--textured` runs, 6 of 7 materials with texture nodes,
  **emissive lanterns present**, baked image textures in the glTF, `pagoda5_textured.blend`
  delivered.
- `low` (T32) was 19/27: it failed the z=0/centred checks at N=3/5/7/9 (zmin −36 to −41), had
  no emissive material and no surface relief. `high` fixed the grounding/centring and the
  lanterns; surface relief is still missing.
- Artifacts in `bench-runs/capability/t35-bl-t2-high/bl_t2/`: `pagoda_gen.py`, `pagoda5.blend`,
  `pagoda5.glb`, `pagoda5_textured.blend`, `pagoda5_textured.glb`, `turntable.mp4`,
  `turntable_textured.mp4`, `renders/` (8 PNGs: `c3/c5/c7` a+b and `t5` a+b), `pagoda_textures/`
  (7 generated PNGs), `README.md`, `blender_checks.json`, `grade.log`, `metrics_before.prom`,
  `metrics_after.prom`.
- MP4 paths (served on port 8098):
  `http://127.0.0.1:8098/t35-bl-t2-high/bl_t2/turntable.mp4` (verified `200 video/mp4`) and
  `.../turntable_textured.mp4`.

## `low` (T32) vs `high` (T35), side by side

| arm | low | high | what visibly changed |
|---|---|---|---|
| bl_t3 | 766 s, 92 steps, 33,659 out tok; `shot.mp4` 10 s 1920×1080 24 fps + `poster.png` + 240 frames | 5400 s (cap), 536 steps, 264,469 out tok; no MP4/poster, only `shot.blend` + 6 preview frames | `high` never finished the shot: it spent the whole cap re-aiming the camera and tuning lights/birds, and its preview frames are a top-down frame 1 and an in-geometry close-up frame 240. |
| bl_t2 | 417 s, 74 steps, 24,044 out tok, 19/27; dark muted render, pagoda below z=0 | 3140 s, 270 steps, 160,275 out tok, 26/27; brighter render (red lacquer railings, blue tiled roofs, white lanterns) | `high` is visibly brighter and more colourful, grounds and centres the pagoda and adds emissive lanterns; the vertical gaps between tiers and the missing surface relief remain. |

## Deviations and refusals

- Only the labels, `THINKING` and caps differ from T32's launch command, plus `ISO_BASE` moved to
  the T35 scratch dir (as T34 did). `run_pi.sh` was not modified by T35; it already carried the
  `/metrics` snapshot lines (owner request 2026-12-02).
- `bl_t3` hit its cap; per the orders it was not rerun.
- No refused calls. Every tool call was accepted; no path outside the project was read.

## Files and ledger

- Runs: `bench-runs/capability/t35-bl-t3-high/`, `bench-runs/capability/t35-bl-t2-high/`.
- Raw: `benchmarks/results/loom-rt/T35/logs/` (`bench-model.json`, `boot-smoke.json`,
  `collect-all.txt`, `gpu-after-bl-t3.txt`, `gpu-after-stop.txt`, `systemd-run-bench.txt`,
  `t35-bl-t3-high.systemd.txt`, `t35-bl-t2-high.systemd.txt`).
- Report page: `t35-bl-t3-high` and `t35-bl-t2-high` added to the `GROUPS` in
  `bench-suite-local/t27_report.py`.
- Ledger: E049 (bl_t3 high), E050 (bl_t2 high). `EXPERIMENTS.md` updated.

Stopping here.
