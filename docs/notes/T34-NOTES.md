# T34 — Python 2D pagoda movie at `high` (derived task, pi 1.7.0 + merged adapter)

Done 2026-12-02. GPU 1 only: bench Loom `inkling-loom-bench`, device
`amdgpu://id/000000e200000081013dbf7dd7035513`, port 18495, card `128k-sampler-pi`, preset `chat`
(depth 1), `INKLING_LOOM_MEMORY=30gib`. Production `inkling-loom-coder.service`, GPU 0 and port
8094 were never touched. No `/tmp`; all scratch is under `benchmarks/results/loom-rt/T34/`.
`~/.pi/agent` was not read: pi 1.7.0 ran with `PI_AGENT_DIR=benchmarks/results/loom-rt/T32/pi-agent`
(the same dir T32 used). No `*/hidden/*` file was opened. One run, no repeat.

Stack (same as T32/T28/T29): pi 1.7.0 (`tools/pi-1.7.0/node_modules/.bin/pi`), merged adapter model
(`128k-sampler-pi`), `maxTokens` 32768, context 131072, temperature 1.0, `MODEL_URL=http://127.0.0.1:18495/v1`,
`GUIDE=1 GUIDE_DIR=guidance_3d`, `--thinking high`. The task is T32's derived
`bench-suite-local/tasks/pymovie/prompt.txt`, unchanged.

Bench boot: `/v1/models` reported `context_length` 131072; boot smoke "Say OK" returned `OK`
(40 completion tokens). GPU 1: 60 MB before, 549 MB after boot, 25.28 GB after the run, 60 MB after
stopping the unit.

## Exact run commands (for the record)

Bench Loom:

```
systemd-run --user --unit=inkling-loom-bench --working-directory=$PWD \
  --setenv=INKLING_LOOM_DEVICE=amdgpu://id/000000e200000081013dbf7dd7035513 \
  --setenv=INKLING_LOOM_CONTEXT=128k-sampler-pi --setenv=INKLING_LOOM_PRESET=chat \
  --setenv=INKLING_LOOM_MEMORY=30gib --setenv=INKLING_LOOM_PORT=18495 \
  bash experiments/run-loom-coder.sh
```

Arm (T32's launch command with only `LABEL` and `THINKING` changed; `ISO_BASE` moved to the T34
scratch dir):

```
PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi \
PI_AGENT_DIR=$PWD/benchmarks/results/loom-rt/T32/pi-agent \
MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local THINKING=high \
GUIDE=1 GUIDE_DIR=guidance_3d MODEL_URL=http://127.0.0.1:18495/v1 \
ARMS=pymovie LABEL=t34-pymovie-high CAP=5400 \
ISO_BASE=$PWD/benchmarks/results/loom-rt/T34/pi-iso OUT=$PWD/bench-runs/capability/t34-pymovie-high \
  bash bench-suite-local/run_pi.sh
```

Stop: `systemctl --user stop inkling-loom-bench` (GPU 1 back to 60 MB).

## `low` vs `high` pair

`collect.py` table (raw `benchmarks/results/loom-rt/T34/logs/collect-pymovie-high.txt`; the `low`
row is `benchmarks/results/loom-rt/T32/logs/collect-pymovie.txt`):

| run | level | score | wall | steps | out tok | tools | cont | prompt med | prompt max | cache% |
|---|---|---|---|---|---|---|---|---|---|---|
| t32-pymovie-low | low | 6/6 | 2.2m (134 s) | 14 | 11,092 | 15 | 0 | 17,516 | 19,885 | 95.8% |
| t34-pymovie-high | high | 6/6 | 16.5m (988 s) | 77 | 53,665 | 76 | 0 | 49,231 | 73,495 | 99.4% |

Media checks (`pymovie_checks.json`):

| run | mp4 | video | frames | duration | audio mean/max | contact sheet |
|---|---|---|---|---|---|---|
| t32-pymovie-low | `pagoda_movie.mp4` | h264 1280×720 24 fps | 528 | 22.0 s | AAC −26.4 / −0.4 dB | 8 frames, 4×2 |
| t34-pymovie-high | `pagoda_movie.mp4` | h264 1280×720 30 fps | 1,800 | 60.0 s | AAC −23.1 / −2.4 dB | 8 frames, 4×2 |

Both runs: exit 0, 0 continues, 0 retries (pi has no `llm/retry` event), all six checks pass
(`mp4_exists`, `video_stream`, `audio_stream`, `duration_ok`, `audio_not_silent`, `contact_sheet`).

Reading of the pair: `high` spent 7.4× the wall time and 4.8× the output tokens of `low`, and made a
longer, denser film (60 s at 30 fps versus 22 s at 24 fps) with a fuller soundtrack. The step count
went from 14 to 77 and the median prompt from 17.5K to 49.2K tokens, so most of the extra time is
reasoning and re-checking rather than media encoding. Both are 6/6 on the same checks; the automated
checks cannot judge the visuals, which is for the owner's eyes.

## Artifacts

Run folder: `bench-runs/capability/t34-pymovie-high/pymovie/`

- `pagoda_movie.mp4` — the deliverable, 8,395,125 bytes. Served by the existing file server on port
  8098 at `http://127.0.0.1:8098/t34-pymovie-high/pymovie/pagoda_movie.mp4` (verified `200`,
  `Content-type: video/mp4`).
- `make_video.py` (Pillow frame renderer), `make_audio.py` (`wave`-module soundtrack),
  `build_movie.sh`, `Makefile`, `audio.wav`, `README.md`.
- `pymovie_checks.json`, `pymovie_checker.log`, `pymovie_contact_sheet.png`, `run.json`,
  `sessions/`, `AGENTS.md` (guidance_3d copy), `toolkit/`, `tmp/` (scratch the model left behind).
- `pi.out`, `pi.err` (empty).

The high run's README describes a night-to-dawn story with a bell and fireworks at the climax; it
states plainly that the model could not see the pixels and verified composition with per-frame
statistics.

## Deviations and refusals

- Only the label, `THINKING` and `ISO_BASE` differ from T32's command, as the orders require.
- The arm folder contains a `tmp/` directory. The `tmp/`-ignore rule (T28.1) is implemented in the
  lighthouse checkers only, not in `check_pymovie.py`; it did not affect the result (6/6).
- No refused calls. Every tool call was accepted; no path outside the project was read.

## Files and ledger

- Raw: `benchmarks/results/loom-rt/T34/logs/` (`bench-model.json`, `boot-smoke.json`,
  `collect-pymovie-high.txt`, `gpu-after-run.txt`, `gpu-after-stop.txt`, `systemd-run-bench.txt`,
  `t34-pymovie-high.systemd.txt`).
- Report page: `t34-pymovie-high` added to the `GROUPS` in `bench-suite-local/t27_report.py`.
- Ledger: E048. `EXPERIMENTS.md` updated.

Stopping here.
