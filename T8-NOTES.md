# T8 — Local bench setup (CPU only)

Done 2026-12-01. Exactly BENCH-PLAN.md setup steps 1-4; nothing from Stage 0 onward.
`inkling-loom-coder.service` and GPU 0 were not touched. Nimo was only read (`ssh`/`rsync`);
nothing was written there. No `sudo`, no Godot/OpenSCAD install. No `*/hidden/*` file was
opened; the graders were only executed.

## Step 1 — suite copy

`rsync -a nimo:ernie/bench/suite/ bench-suite/` → 568K, matching the plan's ~570 KB.
`bench-suite/` is kept pristine (no file newer than the plan; `diff -rq` against the
localized copy shows only the intended patch files). All localizations are in
`bench-suite-local.patch`; the runnable localized copy is `bench-suite-local/`.

## Step 2 — tools

Present: `dsh` 0.2.0-rc.2, `blender` 5.3.0 (snap; briefs target 5.2 LTS), `google-chrome`
158.0.8127.88, `ffmpeg` 6.1.1, `solidcraft-cli` 0.52.0, `python3` 3.12.3, `rsync`, `ssh`.
Absent: `godot`, `openscad` → skip `gd_*` and `cad_t*` arms.

Grader venv created: `python3 -m venv ~/.venvs/bench` with `manifold3d==3.5.5`,
`numpy==2.5.5`, `rtree==1.4.1`, `scipy==1.18.1`, `trimesh==5.2.2` (all import cleanly).

## Step 3 — localized runner

`bench-suite-local.patch` (diff of `bench-suite/` → `bench-suite-local/`, applies with
`patch -p1` from inside a suite copy; round-trip verified). Changes to
`capability/run_capability.sh`:

- `ROOT` now `$SUITE/..` (this project) instead of `$SUITE/../..` (`$HOME/ernie`).
- `OUT` default now `$ROOT/bench-runs/capability/...`; iso dirs stay `~/bench-iso`.
- `DSH` default now `dsh` (on PATH); `PY` stays `~/.venvs/bench/bin/python`.
- SolidCraft: `$ROOT/tools/solidcraft_mcp/...` replaced by local
  `capability/solidcraft-local.cordis.yml` (`solidcraft-cli mcp`, no ssh hop) and
  `capability/sync_solidcraft-local.sh` (mirror exports into `./solidcraft_out/`).
- `NOVIS` now local `capability/novision.cordis.yml`.
- Model guard now `MODEL_URL` (default `http://127.0.0.1:8094/v1`), no port 8000.
- `ENV_NOTE` rewritten to the tools actually present (Blender 5.3.0, no Godot/OpenSCAD,
  ~120 GB RAM free, one R9700 for rendering).
- `run.json` `tools` string for `cad_sc_*` updated.

New files: `capability/solidcraft-local.cordis.yml`, `capability/sync_solidcraft-local.sh`,
`capability/novision.cordis.yml`.

Caveat for later stages: `capability/cad/tasks/ENGINE_solidcraft.md` still says the server
is on a separate machine and to run `./sync_solidcraft.sh`. Locally the MCP server runs in
the work dir, so the local sync script covers the pull; the note itself was left unchanged
to keep the owner's method.

## Step 4 — grader sanity gate

Reference arms copied read-only from Nimo run `ernie55-htr-v2-20261130-0959` into
`bench-runs/reference/` (outputs, not graders). Local graders run from the pristine
`bench-suite/`; local logs are `grade.local.log` beside Nimo's `grade.log`.

| Arm | Grader | Nimo score | Local score | Verdict |
| --- | --- | ---: | ---: | --- |
| `bl_t1` | `check_blender.py t1` | 24/24 | 24/24 | match |
| `bl_fix` | `check_blender.py fix` | 10/10 | 10/10 | match |
| `cad_sc_t1` | `check_cad.py bracket` | 7/7 | 7/7 | match |

Blender 5.3.0 (local) vs 5.2.0 LTS (Nimo) reproduced every score exactly; the version
difference did not matter on these arms. No arm dropped.

Raw: `bench-runs/reference/{bl_t1,bl_fix,cad_sc_t1}/grade.local.log`.

Stopping here, after the sanity gate.
