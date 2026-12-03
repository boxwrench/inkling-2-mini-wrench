# T36 — `low` runs with vision (pi 1.7.0 + merged adapter)

Done 2026-12-02 (run times 17:32–19:10 in the logs, `benchmarks/results/loom-rt/T36/logs/`; the
bl_t3 follow-up and the GPU 0 `t36g0` run were added by the owner afterwards, see
`experiments/run-t36-bl-vision.sh` and `experiments/run-t36-gpu0.sh`). GPU 1: bench Loom
`inkling-loom-bench`, device `amdgpu://id/000000e200000081013dbf7dd7035513`, port 18495, card
`128k-sampler-pi`, preset `chat` (depth 1), `INKLING_LOOM_MEMORY=30gib`. GPU 0: second bench
instance `inkling-loom-bench2`, device `amdgpu://id/000000e20000008053af3edec80b7cca`, port 18496,
same card and memory (used only for `t36g0-voxel-vision-high-vision`; the production unit on GPU 0
was stopped by the owner, `experiments/run-t36-gpu0.sh` line 2). Production
`inkling-loom-coder.service`, GPU 0 and port 8094 were never touched. No `/tmp`; all scratch is
under `benchmarks/results/loom-rt/T36/`. `~/.pi/agent` was not read: pi 1.7.0 ran with
`PI_AGENT_DIR=benchmarks/results/loom-rt/T36/pi-agent` (the GPU 0 run used
`benchmarks/results/loom-rt/T36/pi-agent-gpu0`), per the three run scripts, so `auth.json` was not
touched. No `*/hidden/*` file was opened. One run per arm, no repeat, all n=1 (a single `run.json`
exit per arm directory).

Stack: pi 1.7.0 (`tools/pi-1.7.0/node_modules/.bin/pi`, all three run scripts), merged adapter
model `inkling-2-mini-3d-coder-loom` (`128k-sampler-pi`), `maxTokens` 32768, context 131072
(`benchmarks/results/loom-rt/T36/pi-agent/models.json`), temperature 1.0, `GUIDE=1
GUIDE_DIR=guidance_3d` for the first two arms
(`experiments/run-t36-vision.sh` line 10), `GUIDE_DIR=guidance_v3` for `bl_t3`
(`experiments/run-t36-bl-vision.sh` line 15), `--thinking low` except the `t36g0` run, which is
`high` (`bench-runs/capability/t36g0-voxel-vision-high-vision/voxel_vision/run.json`:
`"effort":"high"`). Vision wiring per `ORDERS.md` (T36 item 1): the model's `input` is
`["text","image"]` and `settings.json` holds `{"compaction": {"reserveTokens": 32768}}`
(`benchmarks/results/loom-rt/T36/pi-agent/models.json` and `settings.json`). The settings file
differs from the earlier `low` twins (which had none). Compaction: none — `grep -c compaction`
is 0 in all four session files (`bench-runs/capability/t36-voxel_vision-low-vision/voxel_vision/sessions/2026-12-03T01-32-12-497Z_pi-voxel_vision.jsonl`,
`bench-runs/capability/t36-lighthouse-low-vision/lighthouse/sessions/2026-12-03T01-36-22-205Z_pi-lighthouse.jsonl`,
`bench-runs/capability/t36-bl-t3-low-vision/bl_t3/sessions/2026-12-03T02-01-26-548Z_pi-bl_t3.jsonl`,
`bench-runs/capability/t36g0-voxel-vision-high-vision/voxel_vision/sessions/2026-12-03T02-15-30-090Z_pi-voxel_vision.jsonl`).

Wiring gate (pass): the smoke reply describes a "blocky, low-poly three-tiered pagoda" in a
"twilight gradient ... glowing sun" (`benchmarks/results/loom-rt/T36/smoke/reply.txt`), matching
the orders' red-pagoda/sunset test. The second smoke read 6 images with no 400
(`benchmarks/results/loom-rt/T36/smoke2/`, files `img1.png`–`img6.png` and `reply.txt`); its
`err.txt` shows only the new-session warning, so the extension was already working by then.

## Exact run commands (for the record)

Bench Loom (GPU 1, port 18495) — `experiments/run-t36-bl-vision.sh` lines 10–12; the first script
(`experiments/run-t36-vision.sh` line 3) required it already up:

```
systemd-run --user --unit=inkling-loom-bench --working-directory=$PWD \
  --setenv=INKLING_LOOM_DEVICE=amdgpu://id/000000e200000081013dbf7dd7035513 \
  --setenv=INKLING_LOOM_CONTEXT=128k-sampler-pi --setenv=INKLING_LOOM_PRESET=chat \
  --setenv=INKLING_LOOM_MEMORY=30gib --setenv=INKLING_LOOM_PORT=18495 \
  bash experiments/run-loom-coder.sh
```

Arms (one `bash experiments/run-t36-*.sh` each, `ISO_BASE` in the T36 scratch dir):

```
# voxel + lighthouse (GPU 1, low, guidance_3d, cap 1200 each)
bash experiments/run-t36-vision.sh
# bl_t3 (GPU 1, low, guidance_v3, cap 3600; boots the Loom itself)
bash experiments/run-t36-bl-vision.sh bl_t3 3600
# t36g0 (GPU 0, high, port 18496; boots bench2 if down)
bash experiments/run-t36-gpu0.sh voxel_vision high 3600 guidance_3d
```

Stops: each script stops its Loom unit (`systemctl --user stop inkling-loom-bench` /
`inkling-loom-bench2`) and writes `logs/<label>.done`.

## The two Loom server facts (measured on `bl_t3` + vision)

Both are stated in `bench-suite-local/pi/ext/keep-last-images.ts` lines 1–9; the raw evidence is
in the failed first attempts:

1. A chat request may contain at most 4 images (HTTP 400 otherwise). The two `t36a` attempts died
   on their 5th image: `exit 1 wall 206s` / `wall 191s`
   (`bench-runs/capability/t36a-voxel_vision-cut-at-5th-image/progress.log` and
   `.../t36a-lighthouse-cut-at-5th-image/progress.log`), with
   `400: {"message":"chat request supports at most 4 image occurrences","type":"loom_request_error","code":"INVALID_ARGUMENT"}`
   in `bench-runs/capability/t36a-voxel_vision-cut-at-5th-image/voxel_vision/pi.err` (same line in
   `.../t36a-lighthouse-cut-at-5th-image/lighthouse/pi.err`). Those runs still scored PASS 7/7 and
   8/8 in their `progress.log` — the deliverables existed, but the run exited 1.
2. Any request with an image gets no prefix-cache reuse: cached stayed at 2,048 tokens (the system
   prompt), uncached input was 35–80K per step, so every step after the first image re-read the
   whole prompt (`bench-suite-local/pi/ext/keep-last-images.ts` lines 3–5). On `bl_t3` that was
   5,846,089 prefill tokens for 54,658 decoded and 40 of 56 minutes of server time (same file,
   line 5; the token pair is `field="prefill_tokens"` / `field="decode_tokens"` in
   `bench-runs/capability/t36-bl-t3-low-vision/bl_t3/metrics_before.prom` /
   `metrics_after.prom`).

## Extension: v1 (keep last 3), v2 (batched), v3 (show-once)

- **v1** (`bench-suite-local/pi/ext/keep-last-images.v1.ts`, line 7): keep the last `KEEP`
  (`PI_KEEP_IMAGES`, default 3) images, replace older ones with
  `[an earlier image was omitted to stay under the server's 4-image limit]`. The session file is
  unchanged. This rounds the 5th-image 400 above.
- **v2 batched** (`bench-suite-local/pi/ext/keep-last-images.v2-batched.ts`): v1 replaced the oldest
  image on every new image, "which rewrote the start of the history each turn and defeated the
  server's prefix cache (bl_t3 + vision: 5.8M prefill tokens for 55K decoded, 107:1)" (lines 3–4).
  v2 keeps `keptCount(n) = n` for `n<=4`, else `2 + ((n-5) mod 3)` (line 13), so the prefix changes
  once per 3 new images, not once per image. It still sends images in every later call.
- **v3 show-once** (`bench-suite-local/pi/ext/keep-last-images.ts`, lines 6–9): an image is kept
  only in the first model call that has not seen it (its message comes after the last assistant
  message); in every later call it becomes `[image shown once and omitted afterwards; see the
  notes above]`. At most 4 fresh images per call. Why v3: v1/v2 keep images in every request, and
  any image kills prefix-cache reuse (fact 2), so later calls stay image-free, share the cached
  prefix, and the model's own description of the image remains in its text. Offline checks:
  `benchmarks/results/loom-rt/T36/ext-test.mjs` (v2 kept-count N=1..13) and
  `benchmarks/results/loom-rt/T36/ext-test-v3.mjs`, which replays the real `bl_t3` session through
  the v3 handler and reports `calls`, `callsWithAnyImage`, `maxImagesInOneCall`, `noOldImagesKept`.

Version attribution: no `run.json` or `pi.err` records which extension file a run loaded, and the
three run scripts as on disk point `PI_EXT` at `keep-last-images.ts` (v3). The `bl_t3` token pair
above (5,846,089 prefill) is the measurement both v2 and v3 cite as motivating them, so `bl_t3`
ran before v3.

## Speed (orders item 2)

`benchmarks/results/loom-rt/T36/speed-merged-pi-card.json`: 3 trials, 1,930 prompt / 256
completion tokens, median first token 0.416 s, median stream decode 108.15 tok/s; vision trial
answered `red, blue` in 0.431 s. Beside the T27 baseline (108.79 tok/s median, Coder, ~109 tok/s
production; `ORDERS.md` T36 item 2), the merged card is at parity.

## Runs

Calls, decode and prefill are deltas of `field="decode_tokens"` / `field="prefill_tokens"` and
`loom_serve_model_requests_total` in the `metrics_before.prom` / `metrics_after.prom` pair next to
each arm (`run_pi.sh` saves them every call); wall is `run.json` (`wall_s`); cache% is
`cacheRead / (input + cacheRead)` summed over the arm session's `usage` blocks (the formula in
`bench-suite-local/collect.py` lines 16–17); result is the checker/`run.json` outcome.

| run | wall | calls | decode tok | prefill tok | cache% | result |
|---|---|---|---|---|---|---|
| t36-voxel_vision-low-vision | 187 s | 19 | 10,682 | 251,351 | 15.9% | FAIL 4/7 |
| t36-lighthouse-low-vision | 767 s | 58 | 28,825 | 1,448,032 | 7.1% | 0/8 inline, 8/8 recheck |
| t36-bl-t3-low-vision | 3,344 s | 130 | 54,658 | 5,846,089 | 14.5% | delivered, no auto score |
| t36g0-voxel-vision-high-vision | 3,217 s | 81 | 47,293 | 3,046,438 | 13.3% | PASS 7/7 |

Sources per row: `bench-runs/capability/t36-voxel_vision-low-vision/voxel_vision/{run.json,metrics_before.prom,metrics_after.prom}`
and `.../sessions/2026-12-03T01-32-12-497Z_pi-voxel_vision.jsonl` for voxel; the matching four
files under `t36-lighthouse-low-vision/lighthouse/` (`sessions/2026-12-03T01-36-22-205Z_pi-lighthouse.jsonl`),
`t36-bl-t3-low-vision/bl_t3/` (`sessions/2026-12-03T02-01-26-548Z_pi-bl_t3.jsonl`) and
`t36g0-voxel-vision-high-vision/voxel_vision/` (`sessions/2026-12-03T02-15-30-090Z_pi-voxel_vision.jsonl`).
All four pairs show `rejected_total` 0 and `failed_total` 0; each `pi.err` holds only the
new-session warning. `collect.py` reproduces this table (same walls, steps and cache%).

### t36-voxel_vision-low-vision — voxel pagoda (`voxel_vision`, low, cap 1200 s)

- `exit 0 wall 187s`, `scene-check: FAIL 4/7` (`benchmarks/results/loom-rt/T36/logs/t36-voxel_vision-low-vision.log`).
  `lighthouse_checks.json` (runners' copy) is 4/7: passes `one_html`, `no_console_errors`,
  `canvas_fills_window`, `frame_time`; fails `frames_change`, `drag_orbits`, `wheel_zooms`. The
  model finished in one short arc: 19 steps, 10,701 output tokens, 18 tool calls (collector).
- The model did read images: 7 `read` tool calls producing 7 image blocks in the session file
  above. In its reply it notes the spire was close to the frame edge in an early crop and moved
  the camera/FOV 48° to fit the tower (`pi.out` tail). `index.html` and the `scene_frame_*.png`
  set were delivered in `bench-runs/capability/t36-voxel_vision-low-vision/voxel_vision/`.

### t36-lighthouse-low-vision — `lighthouse` (low, cap 1200 s)

- `exit 0 wall 767s`, `lighthouse-check: FAIL 0/8`
  (`benchmarks/results/loom-rt/T36/logs/t36-lighthouse-low-vision.log`). The run's own
  `lighthouse_checks.json` is 0/8 with all eight checks false, but the identical page re-checked
  cleanly passes 8/8: `benchmarks/results/loom-rt/T36/clean-lighthouse/index.html` is
  byte-identical to the run's (`index.html`), and
  `benchmarks/results/loom-rt/T36/clean-lighthouse/lighthouse_checks.json` reports `passed` 8 of
  `total` 8 with `console_errors` empty. Report 0/8 as the recorded inline result, not as a broken
  page. 58 steps, 28,883 output tokens, 63 tool calls (collector); 27 `read` tool calls / 27 image
  blocks in the session file.
- Delivered `index.html` plus `rev.html`/`rev2.html` in the run dir. In its reply the model says
  the scene was confirmed by headless Chrome screenshots at sunset and full night (`pi.out` tail).

### t36-bl-t3-low-vision — Blender cinematic dawn shot (`bl_t3`, low, cap 3600 s)

- `exit 0 wall 3344s` (`benchmarks/results/loom-rt/T36/logs/t36-bl-t3-low-vision.log`). 130 steps,
  54,788 output tokens, 134 tool calls, 0 continues (collector). No automated grader is wired for
  `bl_t3`, so score is `—` (same as E043/E049). 20 `read` tool calls / 20 image blocks in the
  session file.
- Delivered `shot.mp4`, `shot.blend`, `poster.jpg`, `build_scene.py`, `README.md` in
  `bench-runs/capability/t36-bl-t3-low-vision/bl_t3/`. In its reply: 240 frames rendered in
  ~5 min 23 s on the R9700 (`pi.out` tail).

### t36g0-voxel-vision-high-vision — voxel pagoda, GPU 0 (`voxel_vision`, high, cap 3600 s)

- `exit 0 wall 3217s`, `scene-check: PASS 7/7`
  (`benchmarks/results/loom-rt/T36/logs/t36g0-voxel-vision-high-vision.log`). 81 steps, 47,374
  output tokens, 80 tool calls (collector). 29 `read` tool calls / 27 image blocks in the session
  file. 7/7 is the suite's only full pass at `high` with vision in this task (n=1, inflated by no cache with images — any image kills prefix-cache reuse, so walls include cache-loss, not vision cost).
- Delivered `index.html`, `hero.png`, `hero-low.png`, `pagoda.mp4` in
  `bench-runs/capability/t36g0-voxel-vision-high-vision/voxel_vision/`. In its reply the model
  says it rendered headlessly and inspected every iteration visually (`pi.out` tail).

## The 480p note and v3 landed together — effects cannot be separated

`bench-suite-local/run_pi.sh` lines 130–138 appends `## Looking at renders (images)` to the arm's
`AGENTS.md` whenever the run is guided and `PI_EXT` is set (owner, 2026-12-02): Blender
`resolution_x/y` 854x480, Godot `--resolution 854x480`, Chrome `--window-size=854,480`, "Do not
render big and shrink afterwards. You see each image once, in the step after you read it" — i.e. it
is written for v3 semantics. None of the four T36 arm `AGENTS.md` copies contains the note
(`grep -c "Looking at renders"` is 0 in each), so T36 ran without it; v3 and the note shipped
together for later runs (the T38 header names them as one package: "extension v3 + 480p note").
No run isolates v3 alone, so their effects cannot be separated.

## Inflation caveat — do not quote these walls as vision cost

The early vision walls above include the cache-loss blowup of fact 2 (e.g. `bl_t3`: 5,846,089
prefill for 54,658 decode, waste 107.70 in `bench-suite-local/collect.py`'s
`(decode_tokens + prefill_tokens) / output` over the same metrics pair; voxel waste 24.49,
lighthouse 51.13, t36g0 65.30). The owner's estimated true times — `bl_t3` ~30 min, `lighthouse`
~7.5 min, `voxel` ~2.4 min — have no file in the project; they are owner-provided estimates
flagged at the end of this file's report. They must not be quoted as vision cost, and neither
must the inflated walls (187 s / 767 s / 3,344 s, `run.json` per run). No re-runs by owner
decision (likewise owner-provided; no file). All results are n=1.

## Deviations and refusals

- Scope: `ORDERS.md` T36 item 3 listed five vision arms (`voxel_vision`, `lighthouse`, `bl_t3`,
  `bl_t2`, `pymovie`); the trim order stopped after the first two
  (`ORDERS.md` "T36 trim"). The owner then added `bl_t3` at `low`
  (`experiments/run-t36-bl-vision.sh`) and one `voxel_vision` at `high` on GPU 0
  (`experiments/run-t36-gpu0.sh`). `bl_t2` and `pymovie` with vision were not run.
- The two `t36a` attempts (exit 1 at the 5th image, above) are retained as evidence, not counted
  as T36 runs. The four `logs/*.log` files each show exactly one `exit 0` run per label.
- `rejected_total` 0 in all four metrics pairs, and no `INVALID_ARGUMENT` lines in the promoted
  runs' `pi.err` files: no refused calls after the extension landed.

## Files and ledger

- Runs: `bench-runs/capability/t36-voxel_vision-low-vision/`,
  `bench-runs/capability/t36-lighthouse-low-vision/`,
  `bench-runs/capability/t36-bl-t3-low-vision/`,
  `bench-runs/capability/t36g0-voxel-vision-high-vision/` (each with `run.json` and the
  `metrics_before.prom` / `metrics_after.prom` pair).
- Raw: `benchmarks/results/loom-rt/T36/` (`logs/`, `smoke/`, `smoke2/`, `bl3v/` (f1/f5/f9, 960x540),
  `clean-lighthouse/`, `ext-test.mjs`, `ext-test-v3.mjs`, `speed-merged-pi-card.json`);
  extension: `bench-suite-local/pi/ext/keep-last-images*.ts`; launchers:
  `experiments/run-t36-*.sh`.
- Ledger: E051 (single row covering T36). `EXPERIMENTS.md` updated.

Stopping here.
