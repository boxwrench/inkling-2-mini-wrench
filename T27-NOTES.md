# T27 — DSH Coder vs enhanced pi (stacked Coder)

Done 2026-12-02. GPU 1 only (`amdgpu://id/000000e200000081013dbf7dd7035513`, port 18495,
unit `inkling-loom-bench`). Production `inkling-loom-coder.service`, GPU 0 and port 8094 were
never touched. The bench Loom is stopped and GPU 1 is free (~60 MB) at the end.
`~/.pi/agent/auth.json` was never read or written. Scratch is under
`benchmarks/results/loom-rt/T27b/`; arm outputs are under `bench-runs/capability/`.
The DSH runner hardcodes its isolation dirs to `$HOME/bench-iso` (`run_capability.sh:67`), so
its per-arm temp workdirs live there during a run; they are moved into `bench-runs/` afterwards.

## Decision

On both arms the enhanced-pi condition **B** (pi harness + stacked pi-adapted Coder) matches the
default DSH condition **A** on the automated checks and is much faster. Lighthouse: both 8/8,
B in 147 s against A in 830 s. Voxel pagoda: both 6/7 after cleaning one stray file out of A's
copy, B in 67 s against A in 108 s. B is the better default on time; quality is comparable, with
different artistic choices. No condition C control was run (not asked).

## Setup

- Bench card swaps: see `logs/bench-swaps.md`. Stacked = `INKLING_LOOM_CONTEXT=128k-sampler-pi`
  (`Inkling-2-Mini-3D-Coder-pi-NVFP4.gguf`); unstacked = `128k-sampler`. Both 128K, preset chat
  depth 1, 30gib. `/v1/models` reported `context_length` 131072 each boot.
- pi config: `~/.pi/agent/models.json` created from `bench-suite-local/pi/models-t27.json` and
  then adapted (below). Backups: `pi-backup/settings.json`, `pi-backup/models-store.json`
  (md5s recorded), plus `models.json.bench`/`models.json.final` copies of our own file.
  Final: provider `local`, `baseUrl http://127.0.0.1:18495/v1`, `api openai-completions`,
  `apiKey dummy`, model id `inkling-2-mini-3d-coder-loom`, `contextWindow 131072`,
  **`maxTokens 16384`** (T27a flagged the 32768 template), `reasoning true`,
  `thinkingLevelMap {low,medium,high}`, provider `compat.supportsDeveloperRole: false`.
  Two deviations from the T27a template were required by the bench endpoint:
  1. model id must be `inkling-2-mini-3d-coder-loom`; Loom rejects anything else
     (`{"error":{"message":"model is not registered","type":"loom_route_error"}}`).
  2. `supportsDeveloperRole: false`; pi sent the system prompt as role `developer`, which Loom
     rejects (`400: unsupported message: roles are system/user/assistant/tool`). With the compat
     flag pi sends `system`.
- Stub verification (`stub-verify/`, stub server on 18497): pi POSTs `/v1/chat/completions` with
  `model`, `max_completion_tokens: 16384`, `reasoning_effort: low`, `stream: true`,
  `stream_options.include_usage: true`, `store: false`, 4 built-in tools
  (read/bash/edit/write), messages `[system, user]`, `Authorization: Bearer dummy`. The copied
  `guidance_3d/AGENTS.md` is present verbatim in the system prompt. Raw:
  `stub-verify/logs/stub-requests.jsonl`, `pi2.out`, `pi2.err`.

## Gate (stacked model, already run 2026-12-01 22:16-22:17)

Verdict **PASS**; full record `gate/gate-verdict.md`. Say OK = `OK`; vision probe = `red, blue`;
code prompt coherent (`def fib`, `return`); median decode **108.79 tok/s** versus ~109 tok/s
unstacked (0.19% below; 1.19% below E013's 110.1) — inside the 5% rule; TTFT 0.408 s.

## Runs

| arm | condition | harness / model | wall | checker | steps | out tok | tools | cont | prompt med/max | cache |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | --- | --- |
| lighthouse | A (done before resume) | DSH, unstacked 128k-sampler | 13.8 m | 8/8 | 54 | 66,912 | 52 | 1 | 27,576 / 51,024 | 97.3% |
| lighthouse | B | pi, stacked 128k-sampler-pi | 2.5 m | 8/8 | 34 | 14,033 | 33 | 0 | 17,950 / 25,572 | 98.1% |
| voxel_novision | A | DSH, unstacked | 1.8 m | 0/7 raw, 6/7 cleaned copy | 17 | 9,792 | 16 | 0 | 18,350 / 21,054 | 96.1% |
| voxel_novision | B | pi, stacked | 1.1 m | 6/7 | 14 | 6,363 | 13 | 0 | 12,804 / 14,886 | 94.8% |

Collector output: `logs/collect-all.txt`. All runs `reasoning_effort`/thinking `low`, guidance
`GUIDE_DIR=guidance_3d` (the 3D `AGENTS.md`), `maxTokens` 16384, caps 900 s / 2700 s.

### A lighthouse (already done; not rerun)

`bench-runs/capability/t27b-dsh/lighthouse/`: HTML `index.html`, 8/8, wall 830 s, 54 steps,
52 tool calls, 1 max-tokens continuation, decode 86.7 tok/s, waste ratio 1.67
(`metrics.json`). Night-to-day sky, rotating beam, ocean; Claude reviewed frames earlier (E022
was the Stage 0 unguided run; this guided run is new).

### B lighthouse

`bench-runs/capability/t27b-pi/lighthouse/`: `index.html` (682 KB, three.js inlined), 8/8,
wall 147 s, 0 continues, 34 steps, 33 tool calls, 14,033 output tokens, cache share 98.1%.
Frames: orange dusk sky that darkens, bright rotating beam, moon, textured ocean with foam.
Both conditions pass every check including `sky_darkens`.

### A voxel_novision (unstacked Coder)

`bench-runs/capability/t27b-dsh-voxel/voxel_novision/`: `index.html` (11.4 KB), wall 108 s,
17 steps, 16 tools, 9,792 output tokens. The runner's inline generic check printed
`FAIL 0/7` because it requires exactly one HTML file recursively and the model left a
`tmp/gltest.html` probe next to `index.html`. On a copy with that scratch file renamed
(`benchmarks/results/loom-rt/T27b/a-voxel-check/`, original untouched) the checker gives
**6/7**: only `frames_change` fails (1 s frame diff 0.077; frame time 58.3 ms). Scene: night
garden with a 5-tier pagoda, lantern point lights, pond, trees, moon, stars, fireflies.

### B voxel_novision (stacked Coder, pi)

`bench-runs/capability/t27b-pi-voxel/voxel_novision/`: `index.html` (7.1 KB), wall 67 s,
14 steps, 13 tools, 6,363 output tokens. Generic check **6/7**, again only `frames_change`
(frame diff 1 s = 0.0; frame time 151 ms). Scene: a static voxel pagoda diorama with a slow
auto-orbiting camera, garden paths and trees; one HTML file, no scratch files.

### Notes and caveats

- `frames_change` fails on both voxel scenes because their motion is slow (fireflies / auto-orbit
  camera); both change clearly over 60 s. This is a scene-style result, not a crash.
- The voxel runs have no `metrics_before/after`, so collect.py reports no decode tok/s or waste
  for them (only the A lighthouse run has Loom metric snapshots). Their token/cache columns come
  from DSH events / pi session logs instead.
- Condition B changes two things at once (harness and adapter) by design; condition C (plain
  Coder under pi) was not run because it was not requested.
- The ledger planned these as E029-E032, but E029-E032 are already used by the T16 Paiton runs,
  so the four T27 runs are recorded as **E033-E036**.

## Files

- `benchmarks/results/loom-rt/T27b/` — gate verdict, stub verify, swap log, collector output,
  cleaned A-voxel checker copy, systemd-run logs.
- `bench-runs/capability/t27b-dsh/`, `t27b-pi/`, `t27b-dsh-voxel/`, `t27b-pi-voxel/`.
- `~/.pi/agent/models.json` (bench config; backups in `T27b/pi-backup/`).

Stopping here.
