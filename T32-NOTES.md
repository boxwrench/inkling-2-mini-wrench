# T32 — Owner's other arms with pi + merged adapter + guidance, at `low`

Done 2026-12-02. GPU 1 only: bench Loom `inkling-loom-bench`, device
`amdgpu://id/000000e200000081013dbf7dd7035513`, port 18495, card `128k-sampler-pi`, preset `chat`
(depth 1), `INKLING_LOOM_MEMORY=30gib`. Production `inkling-loom-coder.service`, GPU 0 and port
8094 were never touched. No `/tmp`; all scratch is under `benchmarks/results/loom-rt/T32/`.
`~/.pi/agent/auth.json` was never read or written; pi 1.7.0 ran with
`PI_AGENT_DIR=benchmarks/results/loom-rt/T32/pi-agent`, so `~/.pi/agent` was not read at all.
No `*/hidden/*` file was opened; the Blender grader was run, not read.

Stack (same as T28/T29): pi 1.7.0 (`tools/pi-1.7.0/node_modules/.bin/pi`), merged adapter model
(`128k-sampler-pi`), `maxTokens` 32768, context 131072, `--thinking low`, temperature 1.0,
`MODEL_URL=http://127.0.0.1:18495/v1`. One `low`, guided run per arm (Owner method decision): no
`medium`/`high`, no two-pass, no comparators. `GUIDE_DIR=guidance_v3` for the Blender arms (the
owner's Blender/CAD guidance), `GUIDE_DIR=guidance_3d` for the movie.

Bench boot: `/v1/models` reported `context_length` 131072; boot smoke "Say OK" returned `OK`
(40 completion tokens). GPU 1: 60 MB before, 549 MB after boot, 24.9 GB after the arms, 60 MB
after stopping the unit.

## Runs

`collect.py` table (raw `benchmarks/results/loom-rt/T32/logs/collect-all.txt`):

| run | arm | level | score | wall | steps | out tok | tools | cont | prompt med | prompt max | cache% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| t32-bl-t3-low | bl_t3 | low | — (no auto grader) | 12.8m | 92 | 33,659 | 91 | 0 | 40,408 | 63,817 | 99.1% |
| t32-bl-t2-low | bl_t2 | low | 19/27 (unverified on 5.3) | 7.0m | 74 | 24,044 | 73 | 0 | 29,027 | 40,562 | 99.2% |
| t32-pymovie-low | pymovie | low | 6/6 | 2.2m | 14 | 11,092 | 15 | 0 | 17,516 | 19,885 | 95.8% |

`dec tok/s` and `waste` are `—`: no Loom `/metrics` before/after pair was taken (the T32 orders
do not ask for one). `retr` is 0: pi has no `llm/retry` event. All three sessions are clean: every
assistant stop is `toolUse` except the final `stop`; 0 `error` events, 0 `length` stops, 0
continues. Largest single-step output: 8,198 (bl_t2), 6,395 (pymovie), 5,689 (bl_t3).

### t32-bl-t3-low — Blender cinematic dawn shot (`bl_t3`, cap 10800 s)

- exit 0, wall 766 s, 92 steps, 91 tool calls, 0 continues, 33,659 output tokens.
- `shot.mp4`: h264, 1920×1080, 24 fps, 240 frames, 10.000 s (ffprobe). `poster.png` (4 s still).
- Artifacts in `bench-runs/capability/t32-bl-t3-low/bl_t3/`: `shot.blend` (322 KB),
  `build_shot.py`, `render_all.py`, `render.log`, `shot.mp4`, `poster.png`, `frame/` (240 PNGs),
  `README.md`.
- **No automated grader.** `capability/blender/TASKS.md` grades `bl_t3_shot` by `checks.py` video
  checks plus the `BENCH.md` rubric, and both `run_pi.sh` and `run_capability.sh` wire no `t3`
  grade (only `t1`, `t2`, `fix`). So `score` is `—`; the owner reviews the renders. The order's
  "bl_t3 grader not verified" is recorded as "there is no wired bl_t3 grader".
- README is honest: no display/vision, composition verified numerically; no true volumetrics, no
  planar reflection. The poster frame is a close-up of the eaves rather than a wide establishing
  shot.

### t32-bl-t2-low — Blender pagoda generator (`bl_t2`, cap 7200 s)

- exit 0, wall 417 s, 74 steps, 73 tool calls, 0 continues, 24,044 output tokens.
- `grade.log`: **19/27 passed** (grader run automatically by the runner). The grader is
  **unverified on Blender 5.3** (local Blender is 5.3.0, the brief targets 5.2 LTS); the T8
  reference parity was done on `bl_t1`/`bl_fix`/`cad_sc_t1`, not `bl_t2`.
- Failing checks (from `grade.log`): `Pagoda collection has meshes, on z=0, centred` fails at
  N=3/5/7/9 (zmin −36.3 to −40.8, centre x ≈ −1.5); final stage `surface relief
  (bump/normal/displacement) used` 0; final stage `an emissive material (lanterns)` 0.
- Passing: `TurntableCam` 360° over frames 1–240; 24 fps; build < 60 s at every N; 9,254
  triangles at N=9 (≤ 300k); height grows with tiers; same seed deterministic; seed changes
  details within 10%; `pagoda5.glb` re-imports; `turntable.mp4` exists; `--textured` runs; ≥3
  textured materials; baked image textures in the glTF; `pagoda5_textured.blend` delivered.
- Artifacts in `bench-runs/capability/t32-bl-t2-low/bl_t2/`: `pagoda_gen.py`, `pagoda5.blend`,
  `pagoda5.glb`, `turntable.mp4`, `render_n3.png`, `render_n5.png`, `render_n7.png`,
  `pagoda5_textured.blend`, `pagoda5_textured.glb`, `turntable_textured.mp4`, `README.md`,
  `blender_checks.json`, `grade.log`.

### t32-pymovie-low — Python 2D animated pagoda movie with sound (derived task, cap 5400 s)

- exit 0, wall 134 s, 14 steps, 15 tool calls, 0 continues, 11,092 output tokens.
- Checker `PASS 6/6` (`pymovie_checker.log`, `pymovie_checks.json`):
  - `pagoda_movie.mp4`: h264 1280×720, 24 fps, 528 frames, 22.0 s.
  - audio: AAC, mean −26.4 dB, max −0.4 dB (not silent).
  - contact sheet: `pymovie_contact_sheet.png` (8 frames at even intervals, 4×2).
- MP4 path: `bench-runs/capability/t32-pymovie-low/pymovie/pagoda_movie.mp4`.
  Served by the existing file server on port 8098 at
  `http://127.0.0.1:8098/t32-pymovie-low/pymovie/pagoda_movie.mp4` (verified `200`,
  `Content-type: video/mp4`, 2,933,589 bytes).
- Other artifacts: `make_frames.py`, `gen_audio.py`, `README.md`. The README also lists `frames/`
  and `pagoda_audio.wav`, but those are **not** in the final run folder (the model removed them);
  only the MP4 and the two scripts remain.
- Task derivation: `bench-suite-local/tasks/pymovie/prompt.txt` (labelled derived) and
  `DERIVATION.md`. Wording is from `bench-suite/tasks/video/BRIEF_free.md` stage 5 and `TOOLS.md`
  with the MOSS/H3 generator stages removed. Tools stated and verified present: ffmpeg/ffprobe
  6.1.1, Python 3.12 with Pillow 10.2.0 and pycairo 1.25.1 (no NumPy), ImageMagick, Blender.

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
differing only in `ARMS`/`LABEL`/`CAP`/`GUIDE_DIR`):

```
PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi \
PI_AGENT_DIR=$PWD/benchmarks/results/loom-rt/T32/pi-agent \
MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local THINKING=low \
GUIDE=1 GUIDE_DIR=guidance_v3 MODEL_URL=http://127.0.0.1:18495/v1 \
ARMS=bl_t3 LABEL=t32-bl-t3-low CAP=10800 \
ISO_BASE=$PWD/benchmarks/results/loom-rt/T32/pi-iso OUT=$PWD/bench-runs/capability/t32-bl-t3-low \
  bash bench-suite-local/run_pi.sh
# bl_t2: ARMS=bl_t2 LABEL=t32-bl-t2-low CAP=7200 GUIDE_DIR=guidance_v3
# pymovie: ARMS=pymovie LABEL=t32-pymovie-low CAP=5400 GUIDE_DIR=guidance_3d
```

Stop: `systemctl --user stop inkling-loom-bench` (GPU 1 back to 60 MB).

## CAD (T32 item 4 — prepare only; nothing installed by T32)

The T32 orders predate T33a. T33a has since installed OpenSCAD and wired SolidCraft under pi, so
both options are now ready; T32 itself installed nothing.

**Option A — OpenSCAD (`cad_t3`, printable pagoda).** Installed by T33a:
`tools/openscad/OpenSCAD-2021.01-x86_64.AppImage` (SHA-256
`f758528f2cd213f773c7a105fb63bf3b45bf754b0f586fbb7c9cd653ffcd0882`), extracted to
`tools/openscad/squashfs-root` (the AppImage needs FUSE), wrapper `tools/bin/openscad`; both
runners add `$ROOT/tools/bin` to `PATH`. `openscad --version` → `OpenSCAD version 2021.01`.
Run command:

```
PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi \
PI_AGENT_DIR=$PWD/benchmarks/results/loom-rt/T32/pi-agent \
MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local THINKING=low \
GUIDE=1 GUIDE_DIR=guidance_v3 MODEL_URL=http://127.0.0.1:18495/v1 \
ARMS=cad_t3 LABEL=t32-cad-t3-low CAP=10800 \
ISO_BASE=$PWD/benchmarks/results/loom-rt/T32/pi-iso \
OUT=$PWD/bench-runs/capability/t32-cad-t3-low \
  bash bench-suite-local/run_pi.sh
```

Grader (automatic): `~/.venvs/bench/bin/python bench-suite-local/capability/cad/hidden/check_cad.py
pagoda`. Parity: T33a inferred `cad_t1` parity from the local `cad_sc_t1` reference (same
`check_cad.py bracket`); the pagoda checks reuse the same functions. The grader venv is outside
the project (`~/.venvs/bench`), which T33a flagged as a hard-rule wall for a fresh run.

**Option B — SolidCraft (`cad_sc_t3`).** Wired by T33a:
`bench-suite-local/pi/mcp.json` (`solidcraft-cli mcp`, `exposure: direct`), copied into each
`cad_sc_*` work dir by `run_pi.sh`, which sets `PI_MCP=1` and passes `--approve` (project-local
config trust). `pi --agent-dir <dir> mcp list --json` reports `solidcraft` connected with 8 tools.
Run command: identical to option A with `ARMS=cad_sc_t3 LABEL=t32-cadsc-t3-low`. The brief
`ENGINE_solidcraft.md` still says the server is on a separate machine; locally it is stdio, and no
brief change is needed for the tool names to match. Grader: the same `check_cad.py pagoda`.

Both options are one-line choices now: `ARMS=cad_t3` or `ARMS=cad_sc_t3` with the command above.

## Deviations recorded in `bench-suite-local.patch`

Regenerated (14 diffs, was 11) and round-trip verified (`patch -p1` on a fresh `bench-suite/` copy
reproduces all 14 byte-for-byte). Changes:

- `run_pi.sh`: new `pymovie` arm (`cap=5400`, prompt from
  `bench-suite-local/tasks/pymovie/prompt.txt`) and the `pymovie` case in `run_scene_check`
  (runs `bench-suite-local/pymovie/check_pymovie.py`).
- New files: `tasks/pymovie/prompt.txt`, `tasks/pymovie/DERIVATION.md`,
  `pymovie/check_pymovie.py`.
- `t27_report.py` (not carried by the patch, like `pi/models.json`): three T32 groups added and the
  card handles `pymovie_checks.json` / `pagoda_movie.mp4`.

`benchmarks/results/loom-rt/T32/patch.before`, `patch.new`, `patch-files.txt`, `rt/` (round-trip).

## Refused calls

None. Every tool call in T32 was accepted; no path outside the project was read.

## Files and ledger

- Runs: `bench-runs/capability/t32-bl-t3-low/`, `t32-bl-t2-low/`, `t32-pymovie-low/`.
- Raw: `benchmarks/results/loom-rt/T32/logs/` (gpu before/after, bench model, boot smoke,
  systemd-run logs, collect tables), `benchmarks/results/loom-rt/T32/checks/pymovie-fixture/`
  (checker test), `benchmarks/results/loom-rt/T32/dry-pymovie/` (stub dry run).
- Ledger: E043 (bl_t3), E044 (bl_t2), E045 (pymovie).

Stopping here.
