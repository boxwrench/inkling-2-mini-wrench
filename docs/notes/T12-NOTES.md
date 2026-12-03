# T12 — pi runner (CPU only)

Done 2026-12-01. Build-only, dry-run. No GPU, no service touched, nothing under `~/.pi` read or
written, no `*/hidden/*` file opened (the `bl_t1` grader was executed once, on an empty dir).
pi is 1.3.0 (`pi --version`); the docs read were the pi.dev latest pages `--help` points at.

## Files

- `bench-suite-local/run_pi.sh` — localized copy of `capability/run_capability.sh`: same arms, caps,
  isolated dirs, graders and `run.json`, with the dsh call swapped for pi.
- `bench-suite-local/pi/models.json` — template for `~/.pi/agent/models.json`.
- `bench-suite-local.patch` — carries both new files as diffs; round-trip verified (below).

## How pi takes a model

- `pi --help`: `--provider <name>` restricts `--model` lookup (and requires `--model`);
  `--model <pattern>` takes an id, `provider/id`, or an optional `:<thinking>` suffix;
  `--list-models` lists what is configured.
- Docs: `models.md` ("Select a model"), `cli.md` ("Models"), `models-configuration.md`.
- `models.json` provider fields: `baseUrl`, `api`, `apiKey`, and a `models[]` list with `id`.
  The adapter card's own example is provider `local`, `"api": "openai-completions"`, a dummy
  `apiKey`, and `{ "id": "inkling-pi" }`; it states that `"api": "openai-completions"` matters.
- `run_pi.sh:53-58` builds the call as
  `pi --provider local --model <id> [--thinking <level>] [--tools <list>] --session-dir <work>/sessions --session-id pi-<arm> --print "<prompt>"`.
  The extra flags only pin the session and pass the thinking/tool selection through.

## Tool limits

- Defaults are `read`, `bash`, `edit`, `write` (`settings.md`, `cli.md`). `grep`, `find`, `ls` are
  built-in but off by default; `codemode` and `tool_search` are off.
- `--tools <list>` replaces the selection (plain names) or modifies it (`+name`/`-name`)
  and `--exclude-tools`, `--no-tools`, `--no-builtin-tools` narrow it (`cli.md`, "Tools").
- `run_pi.sh:16,56`: `PI_TOOLS` env, empty by default (pi's defaults). Example:
  `PI_TOOLS=read,bash,edit,write,grep,find,ls`.
- Harness difference to keep in mind for Stage 2: dsh's tool surface is much larger (bash, fs,
  fs-search, jobs, skill, goal, todo, web, present, subagent, ...). pi's built-in surface is the
  seven tools above; MCP tools can be added through pi's MCP config.

## Output limits

- `maxTokens` in `models.json` (default 16384; `models-configuration.md`).
  There is no CLI flag for it. The template sets `maxTokens: 32768`, matching the adapter card's
  "up to 32k output tokens per turn".
- A turn that hits the limit ends with assistant `stopReason: "length"` (`message-types.md`).
  `run_pi.sh:60,73-78` greps the session JSONL for that and resumes with `Continue.` up to
  `MAX_CONTINUES` (default 5), the pi equivalent of dsh's max-tokens continuation.

## Sessions; where token counts and tool calls come from

- Default location `~/.pi/agent/sessions/--<path>--/<timestamp>_<session-id>.jsonl`, JSONL entries
  (`sessions.md`, `session-format.md`). Assistant messages carry `usage`
  (`input`, `output`, `cacheRead`, `cacheWrite`, `totalTokens`, `cost`); tool calls are `toolCall`
  content blocks, and JSON mode emits `tool_execution_start/update/end` events (`json.md`).
- `run_pi.sh:57` pins `--session-dir <work>/sessions` and `--session-id pi-<arm>`, so the session
  lives inside the arm directory under `bench-runs/` and is kept with the run. `run.json` records
  `session: pi-<arm>`.
- Token counts: sum `usage.output` over assistant `message` entries (or `message_update.usage` in
  `--mode json`). Tool calls: count `toolCall` blocks / `tool_execution_*` events. The runner uses
  `--print` (final text to `pi.out`), so the session JSONL is the authoritative log.
- T11's `collect.py` reads DSH sessions, not pi sessions yet; extending it is a later change.

## models.json template

`bench-suite-local/pi/models.json`:

- provider `local`, `baseUrl http://127.0.0.1:8196/v1`, `api "openai-completions"`, `apiKey "dummy"`.
  The port is a placeholder: BENCH-PLAN Stage 2 does not fix the llama.cpp port (8000 is the ERNIE
  server here, 8195 is Paiton in Stage 1).
- model id `inkling-pi`, `contextWindow 65536` (Stage 2's `ctx`), `maxTokens 32768`,
  `input ["text"]`, `reasoning true`, `thinkingLevelMap` for low/medium/high.
- One-line copy, after backing up any existing file:

  ```
  cp bench-suite-local/pi/models.json ~/.pi/agent/models.json
  ```

  Not executed; `~/.pi/agent/models.json` was not read or overwritten.

## Dry run

Stub `pi` at `benchmarks/results/loom-rt/T12/stub/pi` logs argv and writes a session file with
`stopReason: "length"` on the first call and `"stop"` on the second, so the continuation path is
exercised. The model guard was satisfied with `MODEL_URL=file://$SCRATCH/stub/www` (a `models`
file), so no real endpoint was contacted. Command:

```
SCRATCH=$PWD/benchmarks/results/loom-rt/T12
PATH="$SCRATCH/stub:$PATH" PI_STUB_LOG="$SCRATCH/pi-args.log" PI_STUB_COUNT="$SCRATCH/pi-count" \
  MODEL_ID=inkling-pi LABEL=dry ARMS=bl_t1 OUT="$SCRATCH/dry-run" ISO_BASE="$SCRATCH/iso" \
  MODEL_URL="file://$SCRATCH/stub/www" bash bench-suite-local/run_pi.sh
```

Result (raw: `benchmarks/results/loom-rt/T12/dry-run.log`, `pi-args.log`,
`dry-run/bl_t1/run.json`):

- First call argv: `--provider local --model inkling-pi --thinking high --session-dir
  <work>/sessions --session-id pi-bl_t1 --print <ENV_NOTE + bl_t1 brief>`.
- Continuation fired: `bl_t1: max-tokens stop; continuation 1`; second call `--print Continue.`
- `run.json`: `exit 0`, `continues 1`, `effort "high"`, `model_id "inkling-pi"`,
  `session "pi-bl_t1"`; the session JSONL is in the arm dir.
- The hidden `bl_t1` grader ran on the empty dir and reported `0/1 passed`, as expected; no
  hidden file was opened.
- `bash -n` clean; `python3 -m json.tool` accepts the template; `patch -p1` from a fresh
  `bench-suite/` copy reproduces both new files byte-for-byte.

## Gaps

- `cad_sc_*`: the dsh runner wires SolidCraft over MCP with a cordis patch; `run_pi.sh` does not
  write a pi MCP config, so those arms would rely on `solidcraft-cli` over bash. Stage 2 must add
  a pi MCP config (for example a project `.pi/mcp.json` plus `--approve`) if MCP parity is wanted.
- The `lighthouse` arm and its checker are not wired (T9 did not complete); `run_pi.sh` mirrors
  `run_capability.sh`'s arm list and graders.
- No ledger entry: T12 has none in `ORDERS.md`.

Stopping here.
