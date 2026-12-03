# T29 / T29b / T29c — voxel pagoda and the `low` single-pass runs (pi 1.7.0, merged adapter)

Done 2026-12-02. T29c resumed T29b after the refused-call deaths. GPU 1 only: bench Loom
`inkling-loom-bench`, device `amdgpu://id/000000e200000081013dbf7dd7035513`, port 18495, card
`128k-sampler-pi` (stacked Coder + pi adapter), `INKLING_LOOM_MEMORY=30gib`, preset `chat`
(depth 1). Production `inkling-loom-coder.service`, GPU 0 and port 8094 were never touched.
No `/tmp`; all scratch is under `benchmarks/results/loom-rt/T29/`. pi 1.7.0 ran with
`PI_AGENT_DIR=benchmarks/results/loom-rt/T28/pi-agent`, so `~/.pi` was not read or written;
`auth.json` was never touched. Config: `maxTokens` 32768, context 131072, temperature 1.0,
`--thinking <level>`, `GUIDE=1 GUIDE_DIR=guidance_3d`.

The old T29 plan (single `high` voxel + two-pass `REVISE` runs) was reduced by the owner to
T29b: the `high` voxel run plus one `low` lighthouse and one `low` voxel run. The two-pass
`REVISE` machinery stays built but unused (see below).

## Runs

`collect.py` table (raw `benchmarks/results/loom-rt/T29/logs/collect-all.txt`); `dec tok/s` and
`waste` are `—` because no Loom `/metrics` before/after pair was taken for these arms (the T29
orders do not ask for one). `retr` is 0: pi has no `llm/retry` event.

| run | arm | level | score | wall | steps | out tok | tools | cont | prompt med | prompt max | cache% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| t29-voxel-high | voxel_novision | high | 7/7 | 23.7m | 60 | 49,382 | 59 | 0 | 35,950 | 76,658 | 98.9% |
| t29b-lighthouse-low | lighthouse | low | 8/8 | 6.7m | 50 | 28,115 | 49 | 0 | 44,996 | 62,330 | 98.3% |
| t29b-voxel-low | voxel_novision | low | 6/7 | 1.0m | 6 | 5,636 | 5 | 0 | 12,491 | 12,757 | 88.5% |

All three sessions are clean: every assistant stop is `toolUse` except the final `stop`; 0
`error` events, 0 max-tokens (`length`) stops, 0 continues. Largest single-step output: 8,346
(voxel high), 6,793 (lighthouse low), 4,809 (voxel low).

### t29-voxel-high (voxel_novision, `high`, cap 2700 s)

- exit 0, wall 1,424 s, 60 steps, 59 tool calls, 49,382 output tokens.
- Generic scene checker `PASS 7/7` (`scene_checker.log`); 92 frames in 10,146 ms (110.3 ms/frame).
- Final HTML `bench-runs/capability/t29-voxel-high/voxel_novision/index.html` (16.7 KB);
  frames `scene_frame_5s.png`, `scene_frame_6s.png`, `scene_frame_30s.png`, `scene_frame_60s.png`.
- Run: `bench-runs/capability/t29-voxel-high/voxel_novision/run.json`; session
  `sessions/2026-12-02T18-22-51-021Z_pi-voxel_novision.jsonl`.

### t29b-lighthouse-low (lighthouse, `low`, cap 900 s)

- exit 0, wall 403 s, 50 steps, 49 tool calls, 28,115 output tokens.
- Lighthouse checker `PASS 8/8` (`lighthouse_checker.log`); 428 frames in 10,024 ms (23.4 ms/frame).
- Final HTML `bench-runs/capability/t29b-lighthouse-low/lighthouse/index.html` (683 KB);
  frames `lighthouse_frame_5s.png`, `lighthouse_frame_6s.png`, `lighthouse_frame_60s.png`,
  `lighthouse_frame_120s.png`, plus before/after drag and zoom shots.
- Run: `bench-runs/capability/t29b-lighthouse-low/lighthouse/run.json`; session
  `sessions/2026-12-02T18-48-42-427Z_pi-lighthouse.jsonl`.

### t29b-voxel-low (voxel_novision, `low`, cap 900 s)

- exit 0, wall 58 s, 6 steps, 5 tool calls, 5,636 output tokens. The run finished in one turn
  (the model wrote the whole page, then stopped); the cap was not reached and the run was not
  rerun.
- Generic scene checker `FAIL 6/7` (`scene_checker.log`): only `frames_change` fails
  (`frame_diff_1s` 0.0179 against the 0.5 threshold). The scene animates only the lantern
  intensity (`gates.intensity = 21 + sin(t*2.1)*2.2`), so the 1 s frame difference is small;
  the `high` run's scene animated enough to pass. All other checks pass (one HTML file, no
  console errors, canvas fills the window, drag orbits, wheel zooms, 185 frames in 10,016 ms =
  54.1 ms/frame).
- Final HTML `bench-runs/capability/t29b-voxel-low/voxel_novision/index.html` (8.4 KB);
  frames `scene_frame_5s.png`, `scene_frame_6s.png`, `scene_frame_30s.png`, `scene_frame_60s.png`.
- Run: `bench-runs/capability/t29b-voxel-low/voxel_novision/run.json`; session
  `sessions/2026-12-02T19-34-35-717Z_pi-voxel_novision.jsonl`.

## REVISE (two-pass) mode — built, not run on a real arm

`bench-suite-local/run_pi.sh` supports `REVISE=1`:

```
REVISE=1 THINKING=low CAP=900 REVISE_THINKING=high REVISE_CAP=1800 \
REVISE_PROMPT_FILE=bench-suite-local/pi/revise_prompt.txt \
  <the same MODEL_ID/LABEL/ARMS/OUT/... env as a normal run> bash bench-suite-local/run_pi.sh
```

Pass 1 runs at `THINKING` with `CAP`; the work dir is snapshotted to `<OUT>/<arm>/pass1`
(run.json + checker) before pass 2. Pass 2 continues the **same** pi session (same
`--session-dir`, same `--session-id pi-<arm>`) with `REVISE_THINKING` and the fixed revision
prompt in `bench-suite-local/pi/revise_prompt.txt`, under `REVISE_CAP`. `<arm>/run.json` holds
the summed wall/continues/stats plus a `pass1`/`pass2` breakdown; the report generator shows
the pass-1 and final folders. The prompt file is the owner's T29 revision text verbatim.

Status: the mode was added and dry-run against a stub model (`MODEL_ID=stub`, voxel_novision,
both passes reached the pi call); it has **not** been run on a real model, because the owner
cancelled the two-pass runs and T29b ran single-pass only. `pi_pass_stats.py --skip-steps` splits
the continued session into passes; it is likewise untested on a real two-pass session.

## Report page

`bench-suite-local/t27_report.py` groups now list `t29-voxel-high`, `t29b-lighthouse-low` and
`t29b-voxel-low` (the cancelled two-pass groups were removed). The long-running refresh loop
started at 08:19 was still waiting on `benchmarks/results/loom-rt/T27b/logs/t28.done`; T28 is
finished, so that marker was created and the loop exited. The page
`bench-runs/capability/t27-report.html` was rebuilt once with `--once` and now shows the three
T29 runs. It no longer auto-refreshes; run `python3 bench-suite-local/t27_report.py` to start
the loop again.

## Files and ledger

- Runs: `bench-runs/capability/t29-voxel-high/`, `t29b-lighthouse-low/`, `t29b-voxel-low/`.
- Raw: `benchmarks/results/loom-rt/T29/logs/` (`collect-all.txt`, `gpu-before.txt`,
  `gpu-after-boot.txt`, `gpu-after-voxel-low.txt`, `bench-model.json`, `boot-smoke.json`,
  `systemd-run-*.txt`, `t29*.systemd.txt`), `benchmarks/results/loom-rt/T29/checks/`.
- Ledger: E039 (voxel high), E040 (lighthouse low), E041 (voxel low).

GPU 1 after the final stop: ~60 MB used (free). Stopping here.
