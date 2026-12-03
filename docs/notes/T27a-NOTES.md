# T27a — Preparation (CPU only)

Done 2026-12-01. CPU only: no GPU, no model, no service started, stopped or reconfigured
(`inkling-loom-coder.service`, `paiton-bench-run`, `inkling-loom-bench` and dsh-web were untouched;
no `systemctl`, no `sudo`). Nothing under `~/.pi` was read or written. No `*/hidden/*` file was
opened; the stub `dsh`/`pi` used below never reached a grader. Scratch stayed in the project
(`benchmarks/results/loom-rt/T27a/`, `bench-runs/t27a/`); no command used a `/tmp` path and the
recorded checker runs set `TMPDIR` to a project-local dir so Chrome's profile temp dir stayed in
the project. `pi` is 1.3.0 (`pi --version`).

## 1. `guidance_3d`

- `bench-suite-local/capability/guidance_3d/AGENTS.md` is a byte-identical copy of
  `harness-workspace/AGENTS.md` (md5 `bbe5e40e746ad09c8334c8265dedff57`, 1,751 bytes).
- `bench-suite-local/capability/guidance_3d/toolkit/` is an empty directory (the 3D guidance
  references no toolkit). An empty directory cannot appear in a unified diff, so the patch carries
  `AGENTS.md` only; the runner's `cp -r "$GD/toolkit" "$d/"` works because the directory exists on
  disk. If the patch is replayed onto a fresh tree, create the empty `toolkit/` (or ignore the
  `cp` failure — `AGENTS.md` is copied first and is the part pi reads).

Verification (runner copy): `run_capability.sh` with `GUIDE=1 GUIDE_DIR=guidance_3d`,
`ARMS=lighthouse`, a stub `dsh` on `PATH`, `MODEL_URL=file://…/models`, `CAP=10`. The arm work dir
contained `AGENTS.md` (`diff` clean against `harness-workspace/AGENTS.md`), `toolkit/`, and
`vendor/three.module.min.js`. Raw: `benchmarks/results/loom-rt/T27a/guide-run/`.

## 2. `voxel_novision` wiring

`bench-suite-local/capability/run_capability.sh`:

- `voxel_novision) t=voxel_novision; cap=2700;;`
- prompt = the runner's `ENV_NOTE` + the same vendor line as the lighthouse brief
  (`The three.js r160 core module is at ./vendor/three.module.min.js, copied into the work dir.`)
  + `$(cat "$SUITE/tasks/voxel/prompt_novision.txt")`; `vendor/three.module.min.js` copied into the
  work dir.
- no grader (`grade` stays empty); after the arm the generic checker runs and writes
  `lighthouse_checks.json` + `scene_checker.log`.

`bench-suite-local/run_pi.sh`: the same arm (and, because T27b's B arm needs it, `lighthouse` too —
T12 left `lighthouse` unwired), same prompt/vendor, no grader, same post-arm checker.

Prompt source: `$SUITE/tasks/voxel/prompt_novision.txt` (`bench-suite-local/tasks/voxel/`) is
byte-identical to the owner's `bench-suite/tasks/voxel/prompt_novision.txt` (md5
`56236faa1e08447707f6252b4c6550b0`, 100 bytes). The prompt received by the stub `dsh` ended with
exactly that 100-byte file (`match: True`; `benchmarks/results/loom-rt/T27a/dsh-voxel-args.log`).

Patch: `bench-suite-local.patch` regenerated. It now carries 8 diffs — the previous 6
(`capability/novision.cordis.yml`, `capability/run_capability.sh`,
`capability/solidcraft-local.cordis.yml`, `capability/sync_solidcraft-local.sh`, `collect.py`,
`lighthouse/check_lighthouse.py`) plus `capability/guidance_3d/AGENTS.md` and `run_pi.sh`. The
regeneration also restored the missing `diff -ruN` header on the `collect.py` hunk. Round-trip:
`patch -p1` on a fresh `bench-suite/` copy exits 0 and reproduces all 8 files byte-for-byte
(`benchmarks/results/loom-rt/T27a/patch.before`, `patch.new`).

## 3. Generic scene check

`bench-suite-local/lighthouse/check_lighthouse.py --generic <arm-dir>`:

- 7 checks: `one_html`, `no_console_errors`, `canvas_fills_window`, `frames_change`,
  `drag_orbits`, `wheel_zooms`, `frame_time` (no `sky_darkens`, no beam/content judgement).
- Screenshots at about 5 s, 30 s and 60 s (`scene_frame_5s/30s/60s.png`), plus the 6 s frame used
  for the 1 s frame-difference; drag/zoom frames are `scene_before_drag.png`,
  `scene_after_drag.png`, `scene_before_zoom.png`, `scene_after_zoom.png`.
- Writes the same `lighthouse_checks.json` with `"mode": "generic"`; prints `scene-check: PASS n/7`.
- Default mode is unchanged (8 checks, `lighthouse_*` names, `lighthouse-check:` label).

Tests (copies under `bench-runs/t27a/`; the two originals were not modified — their HTML mtimes are
unchanged and no `scene_*` file was written into them):

| page | result | frame diff 1 s | drag diff | zoom diff | frame time |
| --- | --- | ---: | ---: | ---: | ---: |
| Stage 0 Coder low (`inkling-coder-low-20261201-1240/lighthouse/index.html`) copy | 7/7 | 9.07 | 19.04 | 11.00 | 36.4 ms |
| Stage 1 Paiton (`paiton-w3-low-20261201-2121/lighthouse/lighthouse.html`) copy | 7/7 | 31.97 | 51.62 | 52.07 | 35.3 ms |
| Paiton original, same path, `--out bench-runs/t27a/checks/paiton-original` | 7/7 | 31.34 | 47.85 | 48.95 | 30.0 ms |

Regression: the Stage 0 copy with no flag still gives `lighthouse-check: PASS 8/8` with the same
screenshot names. Raw: `bench-runs/t27a/checks/*.out`, `bench-runs/t27a/stage*-lighthouse-copy/`.

## 4. pi facts and dry run

From `pi --help` and `T12-NOTES.md`:

- **Workspace instructions.** `pi --help` lists `--no-context-files, -nc  Disable AGENTS.md and
  CLAUDE.md discovery and loading`, so pi discovers and loads `AGENTS.md`/`CLAUDE.md` from the
  project by default. `--append-system-prompt <text>` appends text or file contents to the system
  prompt; `--system-prompt` replaces it; `--skill`/`--prompt-template` load other project files.
  For T27b, copying the guidance `AGENTS.md` into the pi work dir (what `GUIDE=1` does) is enough;
  the stub dry run confirms the file lands in the work dir, but the stub does not exercise pi's
  loading.
- **Reasoning level.** `--thinking <level>` (`off, minimal, low, medium, high, xhigh, max`), or the
  `--model <pattern>:<thinking>` suffix, or `thinkingLevelMap` in `models.json`. `run_pi.sh` passes
  `--thinking "$THINKING"` (default `high`; T27b uses `low`). Dry-run argv:
  `--provider local --model inkling-pi --thinking low --session-dir … --session-id pi-voxel_novision --print …`.
- **Per-turn output limit.** `maxTokens` in `~/.pi/agent/models.json` (default 16384; no CLI flag).
  The project template `bench-suite-local/pi/models.json` sets `maxTokens: 32768` (T12, matching the
  adapter card's 32k). **T27's condition is 16384, so T27b must set it to 16384 before running B.**
  Not changed here (T27a only writes the fact down).
- **Retries.** `pi --help` exposes no retry flag. The runner supplies DSH's max-tokens behaviour:
  after a turn whose session JSONL has `"stopReason": "length"`, it resumes with `Continue.` up to
  `MAX_CONTINUES` (default 5) and records `continues`. A provider error is not retried by the
  runner; `pi` exits nonzero and `run.json` records `exit`/`timed_out`. DSH's `llm/retry` events
  have no pi equivalent flag.
- **Token counts and tool calls.** The session JSONL under `--session-dir <work>/sessions`
  (`--session-id pi-<arm>`). Assistant `message` entries carry `usage` (`input`, `output`,
  `cacheRead`, `cacheWrite`, `totalTokens`, `cost`); tool calls are `toolCall` content blocks
  (JSON mode: `tool_execution_start/update/end`). `run.json` records `session: pi-<arm>`,
  `continues`, `effort`, `model_id`, `provider`. `bench-suite-local/collect.py` still parses DSH
  sessions only (T12 gap); extending it for pi is a T27b prerequisite if the collect columns are
  wanted for B.

Dry run (stub `pi` from T12, `MODEL_URL=file://…/models`, `THINKING=low`, `GUIDE=1`, `TMPDIR`
project-local):

```
PI=benchmarks/results/loom-rt/T12/stub/pi PI_STUB_LOG=…/pi-args.log PI_STUB_COUNT=…/pi-count \
  MODEL_ID=inkling-pi LABEL=t27a-pi-dry ARMS=voxel_novision THINKING=low GUIDE=1 GUIDE_DIR=guidance_3d \
  MODEL_URL=file://$PWD/benchmarks/results/loom-rt/T27a/stub/www \
  OUT=$PWD/benchmarks/results/loom-rt/T27a/pi-dry ISO_BASE=$PWD/benchmarks/results/loom-rt/T27a/pi-iso \
  bash bench-suite-local/run_pi.sh
```

Result: exit 0, `continues 1` (first call `stopReason: "length"`, resumed with `Continue.`), the
generic checker ran (`scene-check: FAIL 0/7`, expected on the stub's empty dir), `AGENTS.md` +
`toolkit/` + `vendor/` in the work dir, session JSONL written, `run.json` fields correct
(`session: pi-voxel_novision`, `effort: low`, `model_id: inkling-pi`). Raw:
`benchmarks/results/loom-rt/T27a/pi-dry/`, `pi-args.log`, `pi-count`. A second dry run with
`ARMS=lighthouse` exercised the pi lighthouse branch the same way (`pi-lighthouse/`).

## Files

- `bench-suite-local/capability/guidance_3d/AGENTS.md` (new), `…/guidance_3d/toolkit/` (new, empty)
- `bench-suite-local/capability/run_capability.sh`
- `bench-suite-local/run_pi.sh`
- `bench-suite-local/lighthouse/check_lighthouse.py`
- `bench-suite-local.patch`

Raw: `benchmarks/results/loom-rt/T27a/` (wiring smoke runs, patch before/after, pi dry runs) and
`bench-runs/t27a/` (page copies and checker outputs).

Stopping here, after these notes.
