# T28 — pi with the card's advised setup (pi 1.7.0, 32K output, `high`)

Done 2026-12-02. GPU 1 only (`amdgpu://id/000000e200000081013dbf7dd7035513`, port 18495, transient
unit `inkling-loom-bench`). Production `inkling-loom-coder.service`, GPU 0 and port 8094 were never
touched. No `/tmp`; all scratch is under `benchmarks/results/loom-rt/T28/`. `~/.pi/agent/auth.json`
was never read or printed. `~/.pi/agent/models.json` and `settings.json` were backed up to
`benchmarks/results/loom-rt/T28/pi-backup/` and left byte-identical (md5 `0c305c0f…` and
`f37346f6…`, verified after the runs). The global pi is 1.3.0 and was not modified; pi 1.7.0 lives
under `tools/pi-1.7.0/` (`tools/pi-1.7.0/node_modules/.bin/pi --version` → `1.7.0`, Node 24.19.0).
The bench Loom is stopped and GPU 1 is back to ~60 MB.

## 1. Checker fix

`bench-suite-local/lighthouse/check_lighthouse.py`:

- new `IGNORED_HTML_DIRS = {"tmp", "node_modules", "sessions", "toolkit", "vendor"}`
  (`check_lighthouse.py:41`);
- `find_html` now skips any path with one of those components, in both lighthouse and `--generic`
  modes (`check_lighthouse.py:469-475`); hidden dirs are still skipped.

`bench-suite-local.patch` regenerated (8 diffs, same set as before) and round-trip verified:
`patch -p1` on a fresh `bench-suite/` copy reproduces all 8 files byte-for-byte. The regeneration
also picked up the pi-aware `collect.py` that was on disk but missing from the old patch.

Re-run on copies (originals untouched), with `TMPDIR` a short project-root dir because Chrome's
singleton socket path limit is ~108 chars and the T28 path is longer:

| copy | result | frame diff 1 s | frame time |
| --- | --- | ---: | ---: |
| `t27c-pi-high` | `lighthouse-check: PASS 8/8` | 14.61 | 25.0 ms |
| `t27d-pi-high-2700` | `lighthouse-check: PASS 8/8` | 12.50 | 42.2 ms |

Raw: `benchmarks/results/loom-rt/T28/checks/t27c-checker.log`, `t27d-checker.log`.

## 2. pi 1.7.0, isolated

- Install: `npm install --prefix tools/pi-1.7.0 @earendil-works/pi-coding-agent@1.7.0 --ignore-scripts`
  (123 packages, 3 s). Global pi untouched.
- pi 1.7.0 supports an isolated config dir: `--agent-dir <dir>` (docs `cli.md:100-101`,
  `configuration.md:9-24`). `run_pi.sh` now has `PI_BIN` (default `pi`, `run_pi.sh:15`) and
  `PI_AGENT_DIR` (optional, `run_pi.sh:15,64`). The runs use
  `PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi` and
  `PI_AGENT_DIR=$PWD/benchmarks/results/loom-rt/T28/pi-agent`, so `~/.pi/agent` is not read or
  written at all.
- Backups: `benchmarks/results/loom-rt/T28/pi-backup/{models.json,settings.json}` (md5 above).

## 3. Config per the card; what pi sends; Loom defaults

Agent config `benchmarks/results/loom-rt/T28/pi-agent/models.json` (also copied to
`bench-suite-local/pi/models.json`):

- provider `local`, `baseUrl http://127.0.0.1:18495/v1`, `api "openai-completions"`, `apiKey "dummy"`;
- `compat.supportsDeveloperRole: false` (Loom rejects `developer`, T27b);
- model id `inkling-2-mini-3d-coder-loom` (Loom rejects anything else);
- `contextWindow: 131072`, **`maxTokens: 32768`** (the card's "up to 32k output tokens per turn");
- `reasoning: true`, `thinkingLevelMap {low,medium,high}`, run at `--thinking high`;
- `samplingParams: { "temperature": 1.0 }` — the supported way to send temperature on
  `openai-completions` (`docs/models-configuration.md`, "samplingParams ... merged into every
  request body"). pi 1.3.0 sent no temperature at all.

Stub capture (stub on 18495, `benchmarks/results/loom-rt/T28/stub/stub_server.py`, raw
`benchmarks/results/loom-rt/T28/stub-capture/requests.jsonl`): pi 1.7.0 POSTs
`/v1/chat/completions` with

- `model: inkling-2-mini-3d-coder-loom`
- `max_completion_tokens: 32768`
- `temperature: 1`
- `reasoning_effort: "high"`
- no `top_p`, no `top_k`
- `stream: true`, `store: false`, `stream_options: {include_usage: true}`
- `tools`: `read`, `bash`, `edit`, `write`; messages `[system, user]`.

Loom's `chat` preset defaults when a field is absent
(`runtime/loom-r9700/program/control/chat.loom:961-972`, `text_request_defaults_v1`):
**temperature 1.0, top_p 1.0, top_k 0**. So pi's missing `top_p`/`top_k` resolve to 1.0/0, and the
explicit `temperature: 1` matches the card. The card preset's `max_tokens: 16384`
(`experiments/build/loom-coder/model-rdna4-markers-128k-sampler{,-pi}.json`) is the default when the
request omits the field; pi sends `max_completion_tokens: 32768` and Loom accepts it (boot smoke
below). `temperature 0` is the only greedy path; 1.0 is plain sampling.

## 4. Runs

Bench Loom on GPU 1, port 18495, `INKLING_LOOM_MEMORY=30gib`, preset `chat` (depth 1). Boot smoke
before the first run: `/v1/models` reports `context_length` 131072; a `max_completion_tokens: 32768`
request returns `finish_reason: stop` (no 400), so the 32K cap is accepted.

`collect.py` table (`benchmarks/results/loom-rt/T28/logs/collect.txt`):

| run | arm | model | level | score | wall | steps | out tok | tools | cont | dec tok/s | retr | waste | prompt med | prompt max | cache% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| t28-pi17-adapter-high | lighthouse | t28-pi17-adapter-high | high | 8/8 | 12.9m | 66 | 50,093 | 65 | 0 | — | 0 | — | 35,098 | 94,504 | 98.4% |
| t28-pi17-coder-high | lighthouse | t28-pi17-coder-high | high | 8/8 | 45.0m | 151 | 137,384 | 148 | 0 | — | 0 | — | 65,495 | 113,346 | 97.9% |

`dec tok/s` and `waste` are `—`: no Loom `/metrics` before/after pair was taken for these arms
(the T28 orders do not ask for one). `retr` is 0: pi has no `llm/retry` event and the runner does
not retry provider errors.

### t28-pi17-adapter-high (stacked Coder + adapter, card `128k-sampler-pi`)

- exit 0, wall 776 s (12.9 m), 66 steps, 65 tool calls, 0 continues, 50,093 output tokens.
- Checker `PASS 8/8` (`lighthouse_checker.log`); final HTML
  `bench-runs/capability/t28-pi17-adapter-high/lighthouse/index.html` (693 KB).
- Session: `bench-runs/capability/t28-pi17-adapter-high/lighthouse/sessions/2026-12-02T16-37-15-753Z_pi-lighthouse.jsonl`;
  all assistant stops `toolUse` except the final `stop`; `thinkingLevel: high` throughout.
- Largest prompt 94,504 tokens; 94,504 + 32,768 = 127,272 < 131,072, so it stayed under the
  context limit.

### t28-pi17-coder-high (plain Coder, card `128k-sampler`; control)

- exit 124 (timed out at the 2700 s cap), wall 2700 s, 151 steps, 148 tool calls, 0 continues,
  137,384 output tokens.
- Checker `PASS 8/8`; final HTML
  `bench-runs/capability/t28-pi17-coder-high/lighthouse/lighthouse.html` (708 KB).
- Session stops: 148 `toolUse`, **2 `error`**, 1 `aborted` (the cap). The two errors are Loom
  `400 OUT_OF_RANGE`:
  - `99108 input tokens and max_tokens=32768 require 131875 stored tokens`;
  - `112342 input tokens and max_tokens=21420 require 133761 stored tokens`.
  pi recovers by lowering `max_tokens` and continues; the runner does not rerun. Per the T28
  orders this is recorded, not rerun.
- Largest prompt 113,346 tokens. With `maxTokens` 32768 the card's advised output cap is tight at
  a 131,072 context: a long lighthouse session can push input + 32768 over the context and produce
  these 400s. The adapter run stayed under it; the plain Coder run did not.

## 5. Files

- `bench-suite-local/lighthouse/check_lighthouse.py` (checker fix), `bench-suite-local/run_pi.sh`
  (`PI_BIN`, `PI_AGENT_DIR`), `bench-suite-local/pi/models.json` (card config),
  `bench-suite-local.patch` (regenerated).
- `tools/pi-1.7.0/` (pi 1.7.0 install; not in the patch).
- `benchmarks/results/loom-rt/T28/`: `pi-agent/`, `pi-backup/`, `stub/`, `stub-capture/`,
  `checks/`, `logs/` (collector, checker logs, systemd-run logs, boot smoke, GPU before/after).
- `bench-runs/capability/t28-pi17-adapter-high/`, `bench-runs/capability/t28-pi17-coder-high/`.

Ledger: E037 (adapter run), E038 (control run).

Stopping here.
