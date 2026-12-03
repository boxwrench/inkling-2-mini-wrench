# T9 — Add the `lighthouse` arm and the Stage 0 model patches

Done 2026-12-01 (resume). CPU only; no GPU, no service restart, no `sudo`. `inkling-loom-coder.service`
stayed active on GPU 0 throughout and was only sent the three short smoke requests below. Nothing
outside this project folder was opened; no `*/hidden/*` file was read. `none` is not a level (Claude's
decision): levels are `low`, `medium`, `high` only, and `bench-suite/models/inkling-coder-none.cordis.yml`
is deleted.

## Step 1 — brief and arm wiring

`bench-suite/capability/lighthouse/tasks/lh_t1.md` holds the localized `ENV_NOTE`, the vendor line
(`The three.js r160 core module is at ./vendor/three.module.min.js, copied into the work dir.`), then
the owner's prompt from `BENCH-PLAN.md` verbatim (string-compared: the brief ends with the exact
444-character prompt). An identical copy is in `bench-suite-local/capability/lighthouse/tasks/` so the
localized runner (`CAP_DIR=bench-suite-local/capability`) finds it; `diff` reports the two identical.

`bench-suite-local/capability/run_capability.sh` changes, all recorded in `bench-suite-local.patch`:

- `lighthouse) t=lh_t1; cap=2700;;` — arm name `lighthouse`, 45-minute cap (run_capability.sh:30).
- the brief is the whole prompt (it carries its own `ENV_NOTE`), and the vendor module is copied into
  the isolated work dir: `mkdir -p "$d/vendor"; cp "$ROOT/benchmarks/quality/vendor/three.module.min.js" "$d/vendor/";`
  (run_capability.sh:40-42).
- no grader: `grade` stays empty for `lighthouse`, so the hidden-grader branch is skipped.
- after the arm, the local checker runs and writes `lighthouse_checks.json` (run_capability.sh:95-98).
- `lighthouse` is not added to the default `ALL` list; Stage 0 passes `ARMS="bl_t1 bl_fix cad_sc_t1 lighthouse"`.

## Step 2 — `bench-suite-local/lighthouse/check_lighthouse.py`

Stdlib-only Python. It finds exactly one `.html` (ignoring `vendor/`), serves its directory on a local
HTTP port, launches headless Chrome (`--headless=new`, ANGLE/SwiftShader, 1280x800) and drives it over
the DevTools protocol — the same rendering path as `benchmarks/check-scene.mjs` (which is what
`benchmarks/quality.py` uses to render previews). It writes `lighthouse_checks.json` and screenshots
next to the result. Checks: `one_html`, `no_console_errors`, `canvas_fills_window`, `frames_change`
(pixel diff 1 s apart), `sky_darkens` (frame at ~5 s vs the late frames; default late window 60 s/120 s),
`drag_orbits`, `wheel_zooms`, `frame_time` (10 s average; software rendering, so compare models only
against each other).

Re-run just now with `LIGHTHOUSE_SKY_LATE_S=8,10` to keep the test short:

| Page | Result | Failing check | frame_diff_1s | drag_diff | zoom_diff | frame time |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| rotating cube (`T9/cube/index.html`, hand-written three.js) | 7/8 | `sky_darkens` | 3.50 | 3.77 | 8.62 | 16.7 ms |
| `benchmarks/results/loom-coder-dspark-final-quality/cargo-pad.html` | 7/8 | `sky_darkens` | 1.03 | 5.69 | 4.63 | 39.2 ms |

Both pages have no sunset-to-night sky, so `sky_darkens` is expected to fail on them; the other seven
checks pass and there are no console errors or exceptions. Screenshots:
`benchmarks/results/loom-rt/T9/verify/{cube,cargo-pad}/lighthouse_*.png`.

## Step 3 — Stage 0 model patches and the 96-token smoke test

`bench-suite/models/inkling-coder-{low,medium,high}.cordis.yml` were made from
`TEMPLATE-openai-compatible.cordis.yml` (baseURL `http://127.0.0.1:8094/v1`, model id
`inkling-2-mini-3d-coder-loom`, `contextWindow` 65536, `maxTokens` 24576, `input: [text]`,
`apiKeyEnv: INKLING_DSH_API_KEY`, `compat.supportsReasoningEffort: true`, and
`reasoningEfforts: {low: low, medium: medium, high: high}`). All three pass
`dsh --profile headless --patch FILE --dump-config` (exit 0; the composed config shows
`reasoningEffort` and `reasoning:` at the chosen level).

96-token DSH smoke test against the production endpoint (GPU 0, port 8094), `maxTokens: 96`, one
request at a time, same prompt per level:

| Level | "Reply with exactly: OK" thinking chars / output tokens | "What is 17 * 23? Think it through, then answer." thinking chars / output tokens |
| --- | --- | --- |
| low | 50 / 21 (completed) | 148 / 87 (completed) |
| medium | 50 / 21 (completed) | 227 / 96 (max-tokens) |
| high | 109 / 33 (completed) | 222 / 96 (max-tokens) |

The level was actually sent. Request path: a stub OpenAI server on 18099 logged DSH's POST bodies, and
each level's `/v1/chat/completions` request carries `"reasoning_effort": "low" | "medium" | "high"`
(7 requests per level: one session-title call plus six agent calls; `stub-requests.jsonl`). Response
path: on the math prompt the reasoning text length and completion tokens differ across all three
levels (148/227/222 chars; 87/96/96 tokens), so the level is not being left at Loom's own `high`
default. Raw: `benchmarks/results/loom-rt/T9/smoke2/`.

## Patch

`bench-suite-local.patch` has 6 diffs: `capability/novision.cordis.yml`, `capability/run_capability.sh`,
`capability/solidcraft-local.cordis.yml`, `capability/sync_solidcraft-local.sh`, `collect.py`,
`lighthouse/check_lighthouse.py`. `patch -p1 --dry-run` inside a fresh copy of `bench-suite/` exits 0;
a real apply then `diff -rq` against `bench-suite-local/` is clean (excluding `__pycache__`, `pi`,
`run_pi.sh`, and the `inkling-coder-*.cordis.yml` model patches, which live in `bench-suite/models/`
per the plan). The `lighthouse` brief is identical in both trees, so it produces no diff.

Stopping here, after the notes.
