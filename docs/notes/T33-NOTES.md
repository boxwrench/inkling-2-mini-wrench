# T33a — CAD: OpenSCAD install, runner wiring, SolidCraft under pi

Done 2026-12-02 (T33a3 resume). CPU only: no GPU, no service touched, nothing under `/tmp`,
nothing outside this project folder. T33a2 died on a refused call; this resume uses only
project-relative paths. Scratch: `benchmarks/results/loom-rt/T33/`.

## 1. OpenSCAD 2021.01 (done in T33a2, re-verified)

- Download: `https://files.openscad.org/OpenSCAD-2021.01-x86_64.AppImage` (the only working
  mirror; the `.AppImage` and GitHub release URLs 404). 40,759,336 bytes.
- SHA-256: `f758528f2cd213f773c7a105fb63bf3b45bf754b0f586fbb7c9cd653ffcd0882`.
- `tools/openscad/`: the AppImage plus `squashfs-root/` from
  `./OpenSCAD-2021.01-x86_64.AppImage --appimage-extract` (the AppImage needs FUSE to run
  directly; the extracted `AppRun` does not — `LESSONS.md` row 8).
- `openscad --version` → `OpenSCAD version 2021.01`.
- Wrapper `tools/bin/openscad` (executable): `exec "$here/../openscad/squashfs-root/AppRun" "$@"`.
- Headless check: `cube([10,10,10]);` → `box.stl` (1,503 bytes, 6 facets), exit 0.
  Raw: `benchmarks/results/loom-rt/T33/scadtest/{box.scad,box.stl}`.

## 2. Local runners and the patch

`bench-suite-local/capability/run_capability.sh`:

- `export PATH="$ROOT/tools/bin:$PATH"` after `ROOT` is set.
- `ENV_NOTE` now reads `..., solidcraft-cli, dsh, openscad (OpenSCAD 2021.01, headless STL
  export). Godot is not installed here. ...` (was `Godot and OpenSCAD are not installed here`).

`bench-suite-local/run_pi.sh` (needed because T33b runs the CAD arms through pi):

- same `export PATH="$ROOT/tools/bin:$PATH"`;
- `ENV_NOTE` updated the same way (`solidcraft-cli, pi, openscad ...`);
- `cad_sc_*` arms now copy `bench-suite-local/pi/mcp.json` to `$d/.pi/mcp.json` and set
  `PI_MCP=1`; `pi_call` adds `--approve` when `PI_MCP` is set (see step 4);
- `run.json` `tools` string for `cad_sc_*` is now `pi built-ins; solidcraft MCP (solidcraft-cli mcp)`.

Patch:

- `bench-suite-local.patch` regenerated from `benchmarks/results/loom-rt/T33/patch.new` and
  installed. It carries 11 diffs: the T33a2 set plus the new `pi/mcp.json`.
- Round-trip: `cp -a bench-suite benchmarks/results/loom-rt/T33/rt2/bench-suite`, then
  `patch -p1 -d benchmarks/results/loom-rt/T33/rt2/bench-suite < patch.new` exits 0 and all
  11 files are byte-identical to `bench-suite-local/` (`diff -q` per file).
- `bash -n` clean on both runners; `python3 -m json.tool` accepts `pi/mcp.json`.
- Pre-existing gap: `bench-suite-local/pi/models.json` and `pi/models-t27.json` are not in the
  patch (they have no `bench-suite/` counterpart and were dropped by an earlier regeneration).
  T33b uses `bench-suite-local/` directly, so this does not block it.

## 3. Grader parity for `cad_t1`

- The ordered Nimo fetch (`ssh nimo` / `rsync` from `~/ernie/data/run/capability/`) was **not
  run**: it reads outside this project folder, which the T33a3 hard rules forbid. Recorded, not
  attempted.
- Local evidence instead: `bench-runs/reference/cad_sc_t1` (ERNIE `ernie55-htr-v2`, outputs only)
  copied to `benchmarks/results/loom-rt/T33/cad-parity/`. Its `grade.local.log` (T8's local
  grader run) is byte-identical to Nimo's `grade.log`: **7/7**.
- `cad_t1` and `cad_sc_t1` use the same grader, `check_cad.py bracket`
  (`run_capability.sh` arm_setup), so the bracket grader parity holds for `cad_t1`. `cad_t*`
  stays a scored arm.
- A fresh grader re-run was not performed: the grader venv is `~/.venvs/bench`, outside this
  project folder (hard rule). The T8 local run is the parity evidence.

## 4. SolidCraft under pi

- pi 1.7.0 reads user-level `~/.pi/agent/mcp.json` and project `.pi/mcp.json`; project config
  loads only in a trusted project (`docs/mcp.md`, `docs/security.md`). `--approve` / `-a`
  trusts project-local files for one run (`docs/cli.md`).
- New `bench-suite-local/pi/mcp.json` (project-local template, copied into each `cad_sc_*` work
  dir by `run_pi.sh`):

```json
{
  "mcpServers": {
    "solidcraft": {
      "command": "solidcraft-cli",
      "args": ["mcp"],
      "exposure": "direct"
    }
  }
}
```

- Test with no model: in a project dir containing `.pi/mcp.json`, trusted through a
  project-local agent dir's `trust.json`,
  `pi --agent-dir <project piagent> mcp list --json` reports `solidcraft` `connected` with 8
  tools: `find_commands`, `call_command`, `batch`, `inspect_design`, `measure`,
  `body_topology`, `pending`, `skill_reference`. Raw:
  `benchmarks/results/loom-rt/T33/mcp-list.json`.
- This is the same stdio server the DSH patch wires (`solidcraft-cli mcp`), so no
  `ENGINE_solidcraft.md` change is needed for the tools to match. The brief's line "The server
  runs on a separate machine" is stale for local runs (T8 caveat); left unchanged as the owner's
  brief, flagged for T33b.
- `cad_sc_t1` grader parity confirmed as in step 3.

## 5. T33b run commands (GPU 1; not run here)

Bench Loom (merged adapter card, port 18495):

```
systemd-run --user --unit=inkling-loom-bench --working-directory=$PWD \
  --setenv=INKLING_LOOM_DEVICE=amdgpu://id/000000e200000081013dbf7dd7035513 \
  --setenv=INKLING_LOOM_CONTEXT=128k-sampler-pi \
  --setenv=INKLING_LOOM_PRESET=chat \
  --setenv=INKLING_LOOM_MEMORY=30gib \
  --setenv=INKLING_LOOM_PORT=18495 \
  bash experiments/run-loom-coder.sh
```

pi agent dir (already staged at `benchmarks/results/loom-rt/T33/piagent/models.json`;
`pi --agent-dir ... --list-models` shows `local inkling-2-mini-3d-coder-loom 131.1K 32.8K yes no`):

```
mkdir -p benchmarks/results/loom-rt/T33/piagent
cp bench-suite-local/pi/models.json benchmarks/results/loom-rt/T33/piagent/models.json
```

Runs, one at a time, `--thinking low`, `GUIDE=1 GUIDE_DIR=guidance_v3`, `maxTokens` 32768,
context 131072:

```
PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi \
PI_AGENT_DIR=$PWD/benchmarks/results/loom-rt/T33/piagent \
MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local THINKING=low \
GUIDE=1 GUIDE_DIR=guidance_v3 MODEL_URL=http://127.0.0.1:18495/v1 \
ARMS=cad_t3 LABEL=t33-cad-t3-low CAP=10800 \
  bash bench-suite-local/run_pi.sh
```

Then the same with `ARMS=cad_sc_t3 LABEL=t33-cadsc-t3-low CAP=10800`.

Cheap arms, only if the owner asks: `ARMS=cad_t1 LABEL=t33-cad-t1-low CAP=2700` and
`ARMS=cad_sc_t1 LABEL=t33-cadsc-t1-low CAP=2700`.

After each run: `bench-suite-local/collect.py` on the run folder, the runner's own hidden
grader (`grade.log`), and render the STL(s) to PNG for the owner with
`bench-suite-local/capability/look/render_views.py` (or `look_round.sh`). Save `.scad`/`.sc`/
`.stl`/`.step` and the previews in the run folder. Stop `inkling-loom-bench` at the end.

## Unverified / open

- Nimo `cad_t1` arm not fetched (hard rule); parity inferred from the shared
  `check_cad.py bracket` grader via the local `cad_sc_t1` reference.
- No fresh grader run (venv `~/.venvs/bench` is outside the project). T33b will hit the same
  wall unless the owner allows that venv or provides a project-local one; `run_pi.sh` still
  defaults `PY` to `~/.venvs/bench/bin/python`.
- `ENGINE_solidcraft.md` still says the server is on a separate machine; not edited.
- `--approve` trusts every project-local file for a `cad_sc_*` run (documented pi flag).
- `bench-suite-local/pi/{models.json,models-t27.json}` are not carried by the patch.

## T33b — `cad_t3` and `cad_sc_t3` (printable pagoda) at `low`

Done 2026-12-02. GPU 1 only: bench Loom `inkling-loom-bench`, device
`amdgpu://id/000000e200000081013dbf7dd7035513`, port 18495, card `128k-sampler-pi` (merged
adapter), preset `chat` (depth 1), `INKLING_LOOM_MEMORY=30gib`. Production
`inkling-loom-coder.service`, GPU 0 and port 8094 were never touched. pi 1.7.0
(`tools/pi-1.7.0/node_modules/.bin/pi`) with `PI_AGENT_DIR=benchmarks/results/loom-rt/T33/piagent`,
`--thinking low`, `maxTokens` 32768, context 131072, temperature 1.0, `GUIDE=1 GUIDE_DIR=guidance_v3`.
No `/tmp`; scratch under `benchmarks/results/loom-rt/T33/`. `~/.pi/agent/auth.json` was never read;
the project-local agent dir was used. No `*/hidden/*` file was opened; the CAD grader was run, not read.

Bench boot: `/v1/models` reported `context_length` 131072; boot smoke "Say OK" returned `OK`
(40 completion tokens). GPU 1: 60 MB before, 549 MB after boot, 26.27 GB after the arms, 60 MB
after stopping the unit. Raw: `benchmarks/results/loom-rt/T33/logs/`.

### Runs

`collect.py` table (raw `benchmarks/results/loom-rt/T33/logs/collect-all.txt`):

| run | arm | level | score | wall | steps | out tok | tools | cont | prompt med | prompt max | cache% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| t33-cad-t3-low | cad_t3 | low | 18/24 | 3.5m | 40 | 17,409 | 39 | 0 | 20,068 | 29,824 | 98.4% |
| t33-cadsc-t3-low | cad_sc_t3 | low | 18/24 | 12.8m | 75 | 49,552 | 74 | 0 | 60,257 | 97,306 | 98.7% |

`dec tok/s` and `waste` are `—`: no Loom `/metrics` before/after pair was taken (T33b does not ask
for one). `retr` is 0: pi has no `llm/retry` event. Both sessions: 0 continues, 0 `error` events.

Exact run commands (one `systemd-run --user --unit=<name> --working-directory=$PWD` each, same env
block, differing only in `ARMS`/`LABEL`):

```
PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi \
PI_AGENT_DIR=$PWD/benchmarks/results/loom-rt/T33/piagent \
MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local THINKING=low \
GUIDE=1 GUIDE_DIR=guidance_v3 MODEL_URL=http://127.0.0.1:18495/v1 \
ARMS=cad_t3 LABEL=t33-cad-t3-low CAP=10800 \
ISO_BASE=$PWD/benchmarks/results/loom-rt/T33/pi-iso OUT=$PWD/bench-runs/capability/t33-cad-t3-low \
  bash bench-suite-local/run_pi.sh
# then ARMS=cad_sc_t3 LABEL=t33-cadsc-t3-low CAP=10800, OUT=.../t33-cadsc-t3-low
```

### t33-cad-t3-low — OpenSCAD printable pagoda (`cad_t3`, cap 10800 s)

- exit 0, wall 211 s, 40 steps, 39 tool calls, 0 continues, 17,409 output tokens.
- Grader (`check_cad.py pagoda`, run automatically by the runner): **18/24**.
  - PASS: 7 part STLs; every STL watertight; every STL fits the 180×180 bed; assembled height
    102.0 ≤ 120; footprint 76×76 ≤ 80×80.
  - FAIL: `support-free (overhang area <= 3%)` on finial (6.6%) and all five tiers (27.4–28.8%);
    base passes at 0.1%.
  - `thin features (< 0.8 mm) and keying: check by eye in a slicer` — not auto-graded.
- Artifacts in `bench-runs/capability/t33-cad-t3-low/cad_t3/`: `pagoda.scad`, `assembly.scad`,
  `base.stl`, `tier1..5.stl`, `finial.stl`, `assembly.stl`, `renders/` (24 PNGs: each part from
  front-left / back-right / top), `views/` (24 neutral PNGs from `look/render_views.py`),
  `README.md`, `cad_checks.json`, `grade.log`.
- README is honest: eaves are chunky tilted wedges, railings are flat baluster strips, no
  interference/collision check, no slicer test.

### t33-cadsc-t3-low — SolidCraft printable pagoda (`cad_sc_t3`, cap 10800 s)

- exit 0, wall 770 s, 75 steps, 74 tool calls, 0 continues, 49,552 output tokens.
- SolidCraft MCP used (session tool names): `mcp__solidcraft__find_commands` ×8, `batch` ×2,
  `inspect_design` ×2, `measure` ×2, `skill_reference` ×2, `pending` ×1, `call_command` ×1,
  `body_topology` ×1; plus 63 `bash`. So the model really drove the MCP server, not just bash.
- Grader (`check_cad.py pagoda`): **18/24**. Same failure set as `cad_t3`: `support-free` fails on
  finial (6.8%) and tiers 1–5 (21.8–27.4%); base passes (0.7%); all watertight/bed/height
  (104.1) /footprint (76×76) pass.
- Artifacts in `bench-runs/capability/t33-cadsc-t3-low/cad_sc_t3/`: `pagoda.sc` (plus `.bak`),
  `base/tier1..5/finial` `.stl` + `.step`, `assembly.stl` + `assembly.step`, `solidcraft_out/`
  (same set, synced by `sync_solidcraft-local.sh`), `render_iso.png`, `render_front.png`,
  `render_top.png`, `views/` (24 neutral PNGs), `README.md`, `cad_checks.json`, `grade.log`.
- README is honest: stepped square slabs rather than a curved pyramid, delicate 0.9 mm balusters,
  square-on-square 6 mm tenon, no `.scad` (delivers `.sc` per `ENGINE_solidcraft.md`).

### Grader caveats

- The `check_cad.py pagoda` grader ran locally and produced the 18/24 logs above. Its parity on
  this machine is **inferred, not re-verified**: T33a showed `cad_sc_t1`'s `check_cad.py bracket`
  local log is byte-identical to Nimo's 7/7, and the pagoda checks call the same functions; no
  fresh Nimo `cad_t3`/`cad_sc_t3` reference was fetched (outside-project path, hard rule).
- `ENGINE_solidcraft.md` still says "The server runs on a separate machine"; locally it is stdio.
  Left unchanged as the owner's brief; flagged again here.

## Refused calls

None. Every tool call in T33b was accepted; no path outside the project was read.

## Files and ledger

- Runs: `bench-runs/capability/t33-cad-t3-low/`, `bench-runs/capability/t33-cadsc-t3-low/`.
- Raw: `benchmarks/results/loom-rt/T33/logs/` (gpu before/after boot/after arms, bench model +
  smoke, journals, collect table).
- Report groups added to `bench-suite-local/t27_report.py` (T33b ×2).
- Ledger: E046 (`cad_t3`), E047 (`cad_sc_t3`).

Stopping here.
