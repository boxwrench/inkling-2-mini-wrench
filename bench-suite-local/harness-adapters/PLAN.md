# H1 — Plan for testing the Hermes and Codex adapters on Inkling 2 Mini (document only)

Status: planning note only. No server, benchmark, GPU job, build or background job was started,
stopped or touched. No Blender, Chrome, Unity or build was run. Claims below come from files read
in this project or from help output run in this session. Anything else is marked UNVERIFIED.

Sources read for this note:

- `bench-suite-local/harness-adapters/ref/pi/README.md`
- `bench-suite-local/harness-adapters/ref/hermes/README.md`
- `bench-suite-local/harness-adapters/ref/codex/README.md`
- `bench-suite-local/harness-adapters/ref/pi/adapter_config.json`
- `bench-suite-local/harness-adapters/ref/hermes/adapter_config.json`
- `bench-suite-local/harness-adapters/ref/codex/adapter_config.json`
- `docs/notes/T13-NOTES.md`, `docs/notes/T12-NOTES.md`, `docs/notes/T28-NOTES.md`
- `HANDOFF.md`, `LOOM-LEDGER.md` (rows E025, E037, E038 and the pi adapter rows)
- `experiments/convert-loom-bf16-pi.py`, `experiments/run-loom-coder.sh`
- `experiments/build/loom-coder/model-rdna4-markers-128k-sampler-pi.json`
- `bench-suite-local/pi/models.json`, `bench-suite-local/run_pi.sh`
- `bench-suite-local/lighthouse/check_lighthouse.py`
- `bench-suite-local/pi/ext/budget-clock.ts`
- Help output run in this session: `codex --help`, `codex exec --help`, `codex --version`,
  `hermes --help`, `hermes chat --help`, `hermes config --help`, `hermes model --help`,
  `hermes --version`. Installed versions seen: codex-cli 0.172.0, Hermes Agent v0.20.1.

The local adapter READMEs and configs listed above sit under
`bench-suite-local/harness-adapters/ref/` with one folder per harness. The same three adapters
are described by the task as published by harness-hub for Inkling 2 Mini, one per harness, with
GGUF versions and the UltraTerminal dataset. The collection URL and the exact repo ids were not
fetched in this session; the repo ids used below are the ids printed in the local READMEs.

## 1. What each adapter is and claims

All three are LoRA adapters for the base model `thinkingmachines/Inkling-2-Mini`
(Apache-2.0 in the local README front matter). All three were trained with RL in TRL
(AsyncGRPO) inside one coding harness, and all three are stated to be for the default reasoning
effort `high`. The local `adapter_config.json` files for the three adapters were read and are
identical in the fields that matter: `r=32`, `lora_alpha=64` (scale 2.0), `lora_dropout=0.0`,
`use_dora=false`, `peft_type=LORA`, base model name `thinkingmachines/Inkling-2-Mini`, and
target modules `.*language_model.*self_attn\.(q_proj|k_proj|v_proj|o_proj)\.linear`, i.e. the
language model attention projections q, k, v and o on all layers. The pi notes spell out the
shape: 192 tensors (24 layers times 4 projections times A and B), sized q A(32,2304) B(3072,32),
k/v A(32,2304) B(1024,32), o A(32,3072) B(2304,32). The file size on disk for the pi adapter
is 53,507,400 bytes (about 51 MiB) per `docs/notes/T13-NOTES.md`.

Training data and reward, per the local READMEs:

- pi: from the UltraTerminal dataset. 531 agentic coding tasks (SWE-smith Python 363,
  SWE-smith Go 159, Tasksmith 9) and 900 cybersecurity tasks (Cedar and OpenFGA authorization),
  interleaved. Reward is the task verifier result (0 or 1), plus a tool-efficiency bonus
  0.1 times clip(1 minus tool calls divided by 30, 0, 1) and a length penalty written as
  0.2 times min(1, generated tokens divided by 65,536). Steps 100. Learning rate 2e-5, 8
  rollouts per task at temperature 1.0, gradient accumulation 16, rollouts up to 16 policy
  versions stale. Hardware 4 times NVIDIA B300 (vLLM on 2, trainer on 2), about 30 minutes
  per step late in training. The pi README notes a follow-up run with a DSpark drafter frozen;
  the checkpoint itself was trained without a drafter.
- Hermes: from the UltraTerminal dataset (coding tasks plus Cedar and OpenFGA authorization tasks;
  the task count and split are not confirmed in the Hermes README — it carries a TODO asking the
  owner to confirm the task split — so the exact count is UNVERIFIED). Reward is the verifier
  result plus a tool-efficiency bonus 0.1 times clip(1 minus tool calls divided by 15, 0, 1);
  no length penalty is listed. Steps 180. Learning rate 2e-5, 8 rollouts per task at temperature
  1.0, gradient accumulation 16. Same hardware (4 times B300, vLLM on 2, trainer on 2), about
  7 minutes per step.
- Codex: 989 tasks from the UltraTerminals dataset (agentic coding from SWE-smith Python and Go
  and Tasksmith, plus cybersecurity from Cedar and OpenFGA authorization), without the tasks an
  earlier Inkling 2 Mini run always solved. Reward is the verifier result, plus a tool-efficiency
  bonus 0.1 times clip(1 minus tool calls divided by 30, 0, 1) and a length penalty
  minus 0.2 times min(1, output tokens divided by 65,536). Steps 200 (steps 121-200 resumed
  from the step-120 checkpoint, with Codex context compaction handled in the rollouts from then
  on). Learning rate 2e-5, 8 rollouts per task at temperature 1.0, gradient accumulation 16.
  Same hardware, about 7 minutes per step.

All three cards state the same evaluation shape: HF Sandboxes, vLLM nightly commit
`b976fff86af82c559b19aa676f52ea193eb0c188` with the adapter loaded as a runtime LoRA,
temperature 1.0, 131k-token context, up to 32k output tokens per turn, base model and adapter
run under the same settings and paired per task. The per-harness differences are the harness
version, the step/budget limits and the benchmarks:

- pi evaluation: pi 1.7.0, 100 agent steps per attempt. Terminal-Bench 2.1 (all 89 tasks,
  3 attempts each), SWE-bench Pro hard 51 (1 attempt each, 2 h per task), and a 10-task
  Terminal-Bench 4.1 subset (3 attempts each, 2 h per task).
- Hermes evaluation: Hermes Agent v0.22.6, 100 agent steps per attempt. Terminal-Bench 2.1
  (all 89 tasks, 3 attempts each, 1 h per task) and SWE-bench Pro hard 51 (3 attempts each,
  2 h per task). Terminal-Bench 2.1 lets the agent keep web tools and run without a host deny
  list; 4 of the adapter solved attempts there (and 1 base solved attempt) came after online
  lookups of task material, so the Terminal-Bench pass@3 gain is flagged by the Hermes card
  itself as not robust and should be read as efficiency only.
- Codex evaluation: Codex CLI 0.172.0 `codex exec`, through a custom provider on the Responses
  API without WebSockets. Per-task budgets 2 h on SWE-bench Pro hard 51 (3 attempts each) and
  1 h on Terminal-Bench 2.1 (all 89 tasks, 3 attempts each). Web search, image tools, subagents,
  goals, plugins and update checks are off. Tool set is `exec_command`, `write_stdin` and
  `request_user_input`, with file edits through `apply_patch` inside `exec_command`.

Reported gains (base model compared only within each card):

- pi: Terminal-Bench 2.1 at 1 h per task avg@3 44.2 percent to 56.9 percent (+12.7, 95 percent
  interval 6.4) and pass@3 56.2 to 70.8 (+14.6); at 4 h per task avg@3 58.1 to 61.0 (+3.0,
  not significant), pass@3 69.7 to 73.0 (+3.4). At 256k context, 64k output per turn and 4 h,
  about equal (avg@3 56.2 vs 57.3 for the base). SWE-bench Pro hard 51, 1 attempt, 2 h: 66.7 to
  70.6 (+3.9, not significant). Work per solved task: 22 percent fewer tool calls and 38 percent
  fewer output tokens on Terminal-Bench 2.1 (tasks both solve, 4 h evals); 33 percent fewer
  tool calls and 40 percent fewer output tokens on SWE-bench Pro. Time to solve on Terminal-Bench
  2.1 at 1 h: 17 to 10 minutes on average (minus 40 percent). The card headline is that with a
  generous budget accuracy is about equal: the adapter reaches the base final pass@3 in a fraction
  of the time and does not add capability when time is unlimited. Fewer timeouts (124 down to 67
  of 267 attempts at 1 h). The pi card also warns that it is for reasoning effort `high`; for
  effort `none` use the separate preview adapter. The pi card's base scores under pi 1.7.0 are
  lower than older pi versions, so only the within-card comparison counts.
- Hermes: SWE-bench Pro hard 51 pass@3 72.0 to 84.0 (+12.0, interval 10.7 points; the card says
  only this gain is significant), avg@3 59.5 to 64.1, 7 tasks solved only by the adapter and 1
  only by the base. Terminal-Bench 2.1 pass@3 69.8 to 73.3 (+3.5, interval 7.6, not significant),
  avg@3 60.9 both. Work per solved task: 22 percent fewer tool calls and 40 percent fewer output
  tokens on Terminal-Bench 2.1; 25 percent fewer tool calls and 37 percent fewer output tokens on
  SWE-bench Pro. Time to solve: 42 to 31 minutes on SWE-bench Pro (minus 27 percent) and 19 to
  16 minutes on Terminal-Bench 2.1 (minus 18 percent). Behavior notes: 27 percent fewer turns,
  54 percent fewer reasoning tokens, first edit at turn 23 instead of 34, tests re-run after the
  last edit in 93 percent vs 81 percent of solved attempts. Known behavior: on the task
  `break-filter-js-from-html` the adapter often declines the task as a possible security exploit
  where the base model works on it.
- Codex: SWE-bench Pro hard 51 (50 graded tasks) pass@3 66.0 to 74.0 (+8.0, interval 12.3 points;
  7 gained, 3 lost), avg@3 46.7 to 60.7 (+14.0, interval 9.9). Terminal-Bench 2.1 pass@3 64.6 to
  65.8 (+1.3, interval 8.3), avg@3 54.0 to 55.3 (+1.3). Efficiency on the tasks both models solve
  in every attempt: 33 percent fewer output tokens and 42 to 50 percent fewer reasoning tokens;
  16 percent fewer tool calls and 16 percent fewer model turns (SWE-bench Pro); 27 percent fewer
  tool calls on Terminal-Bench 2.1. Time per solved task on SWE-bench Pro 22.7 to 17.7 minutes
  (minus 22 percent). Headline is fewer tokens and faster with a small accuracy gain, not a large
  new capability.

Harness-specific requirements stated in the local READMEs:

- pi: install pi (Node.js 22.19 or newer; here pi 1.7.0 was used), add a provider in the pi
  models config with base URL pointing at the server v1 address, api `openai-completions`,
  a dummy API key and a model id (the card example is `inkling-pi`). The card says the
  `openai-completions` value matters because otherwise pi uses the Responses API, which this
  adapter was not trained or evaluated with. Run as
  `pi --provider local --model inkling-pi --print "<prompt>"` (example from the card).
  The evaluations allowed up to 32k output tokens per turn. There is a transformers serve
  alternative (marked in the card itself as untested) and a llama.cpp GGUF path. The card
  describes an optional DSpark drafter that keeps about 97 percent of the base acceptance length
  and runs about 2.1 times faster for one request; UNVERIFIED whether that applies to our Loom
  stack (our card is a Loom NVFP4 GGUF with its own drafter file, not the vLLM setup).
- Hermes: install Hermes Agent v0.22.6 (the evaluation version), point it at the server through
  the OpenAI-compatible provider with the base URL and API key environment variables from the card
  (the card text names them but the exact variable names are in the Hermes README code block;
  see the source file for the exact names) and run a one-shot query with the model name from the
  card (`openai/inkling-hermes` in the card example) and the query flag. The eval allowed up to
  32k output tokens per turn and used stream timeouts of 1800 seconds; the card says to raise
  the stream read and stale timeouts if Hermes cuts long streams short. Hermes keeps its web
  tools in the evaluations. The GGUF path mirrors the others (merged Q8_0 or F16 LoRA over the
  base GGUF, then point Hermes at the llama.cpp server).
- Codex: install Codex CLI 0.172.0, add the server as a provider in the codex home config file
  with the model name from the card (`inkling-codex`), the provider name, a 131072 context
  window, web search disabled, and a `[model_providers.local]` block with the base URL at the
  server v1 address, an API key environment variable name, `wire_api = "responses"` and
  `supports_websockets = false` (layout copied from the card; see the source file for the exact
  keys). Then run a headless exec. Codex talks to the Responses API; the card says to use a
  llama.cpp build that serves it when serving GGUFs the other way. vLLM alternative needs
  `--enable-auto-tool-choice --tool-call-parser inkling --reasoning-parser inkling`.

### pi vs Hermes vs Codex at a glance

| | pi adapter | Hermes adapter | Codex adapter |
|---|---|---|---|
| Trained inside (harness, version) | pi 1.7.0 (eval) | Hermes Agent v0.22.6 (eval) | Codex CLI 0.172.0 `codex exec` (eval) |
| Reasoning effort trained and evaluated at | high (template default) | high (template default) | high (template default) |
| Tasks (UltraTerminal) | 531 coding + 900 cyber, steps 100 | coding + cyber, steps 180 (split not confirmed) | 989 coding + cyber, steps 200 |
| Efficiency bonus (solved rollouts) | tool calls divided by 30 | tool calls divided by 15 | tool calls divided by 30 |
| Length penalty | 0.2 on generated tokens over 65,536 | none listed | minus 0.2 on output tokens over 65,536 |
| Headline result | same accuracy with generous budget; 1 h gain +12.7 avg at 3 | SWE pass at 3 72.0 to 84.0 (+12.0); TB gain not robust | SWE pass at 3 66.0 to 74.0 (+8.0); TB flat |
| Efficiency per solved task | 22 to 33 percent fewer calls, 38 to 40 percent fewer tokens | 22 to 25 percent fewer calls, 37 to 40 percent fewer tokens | 16 to 27 percent fewer calls, 33 to 44 percent fewer tokens, 42 to 50 percent less reasoning |
| Tool and API shape (eval) | 7 built-in tools usable via pi; server on chat completions | Hermes toolsets; server on OpenAI-compatible chat completions | exec_command, write_stdin, request_user_input (+ apply_patch); Responses API |
| Server flags on vLLM (evaluation) | enable LoRA, auto tool choice, inkling tool and reasoning parsers, 131072 len | same shape, inkling parsers, 131072 len | same shape, inkling parsers, 131072 len |
| Sandbox | HF Sandboxes | HF Sandboxes | HF Sandboxes |

### Adapter files and reuse notes

Each adapter repo has two copies: the repo root uses PEFT module names, the `vllm` folder uses
vLLM module names (all three local READMEs say this). Serving a runtime LoRA needs the right
copy; merging in Transformers needs the root copy. Each README also points to a GGUF repo with
the adapter merged into the base as one Q8_0 file and the adapter alone as an F16 LoRA; the
GGUF builds are stated as not re-evaluated. The merge recipe in each README is the standard PEFT
`merge_and_unload` on CPU in bfloat16 with `AutoModelForImageTextToText`, then saving the merged
checkpoint and tokenizer, then serving it without the LoRA flags. The pi README carries two TODOs
that matter for reuse: the merge section TODO asks to check the Auto class and the merged
checkpoint size in BF16, and the transformers section is marked untested.

Reasoning-effort note: all three adapters are for `high`, and each card says the chat template
default is `high` so no template argument is needed. The pi card explicitly says not to set
`reasoning_effort` to `none` and points to a separate preview adapter for that. Nothing in the
three local READMEs states how either new adapter behaves at `low` or `medium` (UNVERIFIED), so
a low-effort bench tests the adapter off its trained effort. That is the design the owner asked
for; section 4 says how to read it.

What is not stated locally (do not assume): the exact system prompt each harness sent (no system
prompt text appears in these local READMEs), the exact default tool schema each harness sent
(the cards describe the evaluation tool names and the parser flags only), and the exact sandbox
configuration beyond `HF Sandboxes`. Also UNVERIFIED: whether the three adapters differ at all
in their `vllm` copies beyond the training run, and the current hub revision ids.

## 2. How we merged and compiled the pi adapter for Loom, and what repeats

What we run today (from `HANDOFF.md`): model `ccore/Inkling-2-Mini-3D-Coder` as BF16 under
`experiments/assets/ccore-bf16` (25 shards, 50 GB), converted to the 24-layer Loom NVFP4 GGUF
`experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-Loom-NVFP4.gguf` (17.6 GB,
attention Q8_0) via `experiments/convert-loom-bf16.py`. Adapter
`harness-hub/Inkling-2-Mini-pi-adapted` (r=32, alpha=64, scale 2.0) merged in float32 to the
96 attention tensors via `experiments/convert-loom-bf16-pi.py`, producing
`experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-pi-NVFP4.gguf`. Runtime is
hrx-loom 0.2.0 on the R9700 with preset `chat` and DSpark depth 1. Card `128k-sampler-pi`
under `experiments/build/loom-coder/model-rdna4-markers-128k-sampler-pi.json`, context 131072,
`INKLING_LOOM_MEMORY=30gib`, sampler patch `patches/loom-sampler.patch` (ledger E026). Harness
is pi 1.7.0 under `tools/pi-1.7.0/node_modules/.bin/pi` with `maxTokens` 32768 and
`contextWindow` 131072, temperature 1.0 (see `HANDOFF.md` section 2 and `bench-suite-local/pi/models.json`).
The bench server in `HANDOFF.md` section 2 is unit `inkling-loom-bench` on port 18495 with card
`128k-sampler-pi`; the port 18496 unit (`inkling-loom-bench2`) and the production unit on port
8094 with card `128k-sampler` are listed for reference and were not touched for this note.

Steps as documented in `docs/notes/T13-NOTES.md` (ledger E025):

1. Get the adapter. The orders named a non-existent `...-pi-adapter` repo; the card is
   `harness-hub/Inkling-2-Mini-pi-adapted`. Downloaded `adapter_config.json` and
   `adapter_model.safetensors` only (52 MB total on disk) into `experiments/assets/pi-adapter`
   with `hf download`, run under `nice -n 19 ionice -c3`. Recorded sizes: 53,507,400 bytes for
   the safetensors, 192 tensors, config r=32 alpha=64, target modules on attention q, k, v, o.
2. Confirm the base weights. The exporter reads BF16 safetensors only; quantised or GGUF-only
   flavors cannot be converted (`HANDOFF.md` section 4). The BF16 input was the Coder folder
   above (25 shards, 50 GB). `HANDOFF.md` also records that the pi delta is about 0.0015
   relative, so quantize then add adapter then requantize would drown the delta: the merge must
   happen in floating point before quantization. UNVERIFIED from the notes: whether the same
   thousandths-scale argument is quantified anywhere else (the pi delta ratio log is the only
   number cited).
3. Map the adapter. `docs/notes/T13-NOTES.md` section 2 maps adapter names
   `base_model.model.model.language_model.layers.{L}.self_attn.{proj}.linear.lora_{A,B}.weight`
   to Coder names `model.llm.layers.{L}.attn.{wq_du,wk_dv,wv_dv,wo_ud}.weight`, with the
   projection roles confirmed by the loader under `experiments/sources/omlx-v0.8.4/`. All 96
   pairs (24 layers times 4 projections) matched 1 to 1 with exact shapes, no missing tensor,
   no shape mismatch; visual tensors untouched. Adapter shapes: q A(32,2304) B(3072,32),
   k/v A(32,2304) B(1024,32), o A(32,3072) B(2304,32). Coder shapes are the matching deltas.
4. Merge during the Loom export (not as a separate BF16 checkpoint). The script
   `experiments/convert-loom-bf16-pi.py` is a copy of `experiments/convert-loom-bf16.py` plus an
   `--adapter` option and delta logic. It computes `delta = (lora_alpha divided by r) times
   (B times A)` in float32 (scale 2.0 here), keyed by output GGUF name (`blk.{L}.attn_{q,k,v,output}.weight`
   in the code), wraps `Inkling2LoopModel.modify_tensors`, adds the delta to the float32 weight
   before the existing quantize or cast step, and records the norm ratio per projection. The
   command (dry run first, then full) reads the BF16 checkpoint folder and writes the pi NVFP4
   GGUF path given above, with a ratios output under `benchmarks/results/loom-rt/T13/`. All
   heavy commands ran as `nice -n 19 ionice -c3` on CPU; no GPU, no service, no card during the
   conversion.
5. Verify the export. Dry run: 744 tensors, 17.6 GB, exit 0. Full conversion: exit 0, 96 merged
   tensors, output `Inkling-2-Mini-3D-Coder-pi-NVFP4.gguf` (17,629,761,312 bytes, same size as
   the unmerged export). Layout check with `compare-gguf-layout.py` against the unsloth mainline
   header (`assets/headers/unsloth-mainline-q4.gguf.header` as named in the notes): exit 0, 744
   shared tensors, no missing, no extra, no shape mismatches, all types identical. Merge check
   against the unmerged export: 96 of 96 attention tensors differ; 648 of 648 other tensors are
   byte-identical. Mean norm ratios: q about 0.001457, k about 0.001446, v about 0.001589,
   output about 0.001609. Logs and JSONs are under `benchmarks/results/loom-rt/T13/`
   (`dry-run.log`, `conversion.log`, `delta-ratios.json`, `layout-verify.json`, `merge-verify.json`,
   plus `adapter-tensors.txt`, `adapter-shapes.json`, `adapter-mapping.txt` and `.json`).
   The notes state this is mechanical only: the adapter was trained on the base model, not on
   the Coder fine-tune, and usefulness on the Coder weights was untested at that stage.
6. Load it. Card `experiments/build/loom-coder/model-rdna4-markers-128k-sampler-pi.json` (see
   the file) names model id `inkling-2-mini-3d-coder-loom`, loads the pi NVFP4 GGUF as the
   model artifact, the DSpark GGUF under `parameter/` as the draft, and the vision mmproj GGUF
   at the repo root mmproj file (both as symlinks under `parameter/` today), uses the sampler
   llm program from `program-rdna4-sampler/llm.loom`, and sets context capacity 131072 with
   `max_tokens` 16384 and draft depth 1 for the `chat` preset (plus depth 0, 2 and 3 variants).
   The launcher `experiments/run-loom-coder.sh` selects that card with
   `INKLING_LOOM_CONTEXT=128k-sampler-pi` (default is `128k-sampler`; the pi value must be set
   explicitly) and the benches used `INKLING_LOOM_MEMORY=30gib` and preset `chat`. Boot smoke in
   `docs/notes/T28-NOTES.md` section 4: the models endpoint reports context length 131072 and a
   request with `max_completion_tokens` 32768 returns `finish_reason: stop` (no 400), so the
   32K output cap the cards advise is accepted by Loom, even though the card preset default is
   16384. Server-side sampling defaults in the chat preset runtime program are temperature 1.0,
   top-p 1.0, top-k 0 (T28 notes section 3); pi 1.7.0 sends temperature 1 and no top-p/top-k,
   which resolves to those defaults. The T28 runs also record that a long session can push
   input plus 32768 over the 131072 context and draw Loom 400 `OUT_OF_RANGE` errors, recovered
   by pi lowering `max_tokens` (ledger E038: two such errors on the plain Coder control, none on
   the adapter run). Performance recorded for the merged card: 108.15 tok/s median in T36,
   quoted as baseline parity (see `LOOM-LEDGER.md` E051 and `HANDOFF.md` section 3).

What repeats for each new adapter (Hermes, Codex). For each of `harness-hub/Inkling-2-Mini-hermes-adapted`
and `harness-hub/Inkling-2-Mini-codex-adapted`:

- Download the same two files (`adapter_config.json`, `adapter_model.safetensors`) into a new
  project-relative folder (mirror the pi layout, e.g. `experiments/assets/hermes-adapter` or
  `experiments/assets/codex-adapter`; those folders do not exist today — checked and absent).
  Expect the same size class (adapter safetensors about 51 MiB, 192 tensors, same shapes if the
  local configs are current — verify on download, do not assume).
- Reuse `experiments/convert-loom-bf16-pi.py` as a template for a per-adapter exporter (copy it
  or parameterize the default adapter folder and output name; the script already takes
  `--adapter`). Keep the BF16 base (`experiments/assets/ccore-bf16`), the float32 delta before
  quantization, the same tensor mapping, and the same verification (744-tensor layout, 96 differ,
  rest byte-identical, ratio log). Do not merge into a quantized GGUF and do not load the GPU
  for the conversion (UNVERIFIED for the new adapters: the notes do not state the BF16 merge as
  a separate step, and the adapter READMEs describe a BF16 `merge_and_unload` for vLLM serving,
  which our Loom path deliberately skips in favor of merging inside the exporter).
- Write a new output GGUF (mirror the pi name, e.g.
  `experiments/build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-hermes-NVFP4.gguf` or
  `...-codex-NVFP4.gguf`) and a new card cloned from
  `model-rdna4-markers-128k-sampler-pi.json` with only the model artifact path changed (keep
  the draft, mmproj, sampler program, context 131072 and presets). Do not edit the pi card or
  the pi GGUF. UNVERIFIED: whether a hermes or codex card needs any other change (tool parser,
  reasoning parser, chat template default) — the Loom card JSON itself carries no vLLM parser
  flags; parser behavior, if needed at all, would live in the runtime program, which was not
  read in this session.
- Restart the bench unit on the new card on a free port (owner to schedule; a Qwen run is in
  progress per the task, and no server is touched in this plan) and point the corresponding
  harness config at its v1 base URL with the model id the Loom card serves
  (`inkling-2-mini-3d-coder-loom` per the card file; the pi agent config hard-codes that id).

Time and disk estimate (from the notes, plus an explicit estimate): the notes record sizes but
no wall-clock time for the pi conversion. Recorded sizes: base BF16 folder 50 GB (25 shards);
adapter folder about 52 MB (safetensors 53,507,400 bytes plus config); unmerged NVFP4 GGUF
17.6 GB; merged pi NVFP4 GGUF 17,629,761,312 bytes; the two NVFP4 GGUFs together about 33 GB
(`HANDOFF.md` section 6 keep or delete item). CPU only, throttled with `nice` and `ionice`, with
a dry run before the full run. Estimate for one new adapter (UNVERIFIED — no measured wall time
is in the notes, and the dry-run and conversion logs give no timestamps): budget about one extra
17 to 18 GB GGUF on disk per adapter (so about 35 GB for both new adapters on top of what is
already there, plus under 1 GB for both adapter downloads), and CPU time in the low-hours range
for dry run plus full export plus the layout and merge checks. The owner should time the first
new-adapter run and replace this estimate with the measurement. Do not delete the pi GGUF or
the BF16 base to make room without owner agreement (`HANDOFF.md` marks both as keep or delete).

## 3. Pointing codex and hermes at the Loom bench server

The server named in the task is the Loom bench server base URL
`http://127.0.0.1:18495/v1`. In this project that URL is also the base URL in
`bench-suite-local/pi/models.json` (provider `local`, api `openai-completions`, model id
`inkling-2-mini-3d-coder-loom`, `contextWindow` 131072, `maxTokens` 32768, temperature 1.0 via
`samplingParams`, reasoning true with low, medium and high levels). The T28 stub capture shows
pi 1.7.0 POSTs to the chat completions endpoint under that base URL with `model`, 
`max_completion_tokens` 32768, `temperature` 1, `reasoning_effort` `high`, no top-p or top-k,
streaming with usage, and tools `read`, `bash`, `edit` and `write`, messages `[system, user]`
(`docs/notes/T28-NOTES.md` section 3). The runner `bench-suite-local/run_pi.sh` calls pi with
provider, model, thinking level, session dir and session id and the page plus brief as the
print prompt, in an isolated work dir.

What `codex --help` and `codex exec --help` show (from the help output run in this session):

- Headless entry is `codex exec` (alias `e`) with an optional positional prompt. If no prompt
  argument is given (or `-` is used), instructions are read from stdin; a piped stdin is appended
  as a stdin block when a prompt is also given. Flags that matter for pointing at a local server:
  `-m` or `--model` for the model name, `-c` or `--config` with a dotted `key=value` TOML
  override (for example `model="o3"` in the help example), `-p` or `--profile` to layer a named
  config file, `--sandbox` with values `read-only`, `workspace-write` or `danger-full-access`,
  `--ask-for-approval` with `on-request` or `never`, `-C` or `--cd` for the working root,
  `--add-dir` for extra writable dirs, `--skip-git-repo-check` to allow running outside a Git
  repo, `--json` for JSONL events, `-o` or `--output-last-message` for the final message file,
  `--ephemeral` to run without persisting session files, `--ignore-user-config` and
  `--ignore-rules`, `--strict-config`, and the bypass flags (do not use them without owner
  agreement). There is no base-URL flag in the help; the base URL goes through the config file
  (codex home config, read from `CODEX_HOME` per the help text) or a `-c` override. The codex
  adapter README's config block is the only local source for the exact keys: model name,
  provider name, 131072 context window, web search disabled, and a `model_providers.local`
  block with the v1 base URL, an API key environment variable name, `wire_api = "responses"` and
  `supports_websockets = false`. Do not copy the home path literally; file it under the codex
  home config location printed by local tooling (exact path UNVERIFIED beyond the help saying
  the file is the codex home `config.toml`).
- Reasoning effort: `codex --help` and `codex exec --help` show no reasoning-effort flag. The
  effort is set in config or by the server side. The adapter cards say the template default is
  `high` and that is what the adapters were trained and evaluated at, so leave it at the default
  unless the owner wants a low-effort variant to test. UNVERIFIED: the exact config key for
  reasoning effort in codex 0.172.0 (it is not shown in the help text run here).
- Tool-call format: the evaluation used the Responses API with tools `exec_command`,
  `write_stdin` and `request_user_input` and `apply_patch` inside `exec_command`
  (codex adapter README, Evaluation setup). The local Loom pi path uses chat completions.
  Whether the Loom bench server also serves the Responses API under the same base URL is
  UNVERIFIED — no file read or help text in this session proves it, and the pi card explicitly
  warns that the adapters were not trained or evaluated on the Responses API for pi. Assume codex
  needs either a Responses-capable server or a proxy, and verify with a single headless exec on
  a scratch prompt before any bench. The card also says Codex retries a reply after 5 minutes
  without data, which matters with slow generations.
- What a headless run on one of our briefs would do (predicted from the help): `codex exec`
  would run a non-interactive agent loop in the working dir (`-C` or the shell cwd), calling the
  model through the Responses provider, executing shell commands through its sandbox (or
  bypassing it if told to), and finishing by writing the last message out; with `--json` its
  events go to stdout. It would not create our pi session JSONL, would not use our pi runner,
  and would not load `AGENTS.md` by itself (UNVERIFIED whether it auto-loads project files — the
  help mentions execpolicy rules files and project or user config, but no brief auto-load is
  stated). Feeding it our brief means passing the same prompt text (environment note plus task
  file) as the exec prompt argument or stdin, with the work dir as cwd, plus sending vendor
  folders and tool wrappers the same way `run_pi.sh` does (see section 4). Add `-a never` and
  the intended sandbox mode for headless use; the risk of approval prompts blocking the run is
  otherwise UNVERIFIED but the flags exist for it. Temperature and the 32k output cap are not
  flags in the help; UNVERIFIED how codex 0.172.0 sets temperature or max tokens for a custom
  provider.

What `hermes --help` and `hermes chat --help` show (from the help output run in this session):

- Headless entry per the Hermes adapter README is `hermes chat --model openai/inkling-hermes
  -q "<prompt>"` (single query, non-interactive mode). `hermes chat --help` confirms `-q` or
  `--query` is the single-query non-interactive mode, `-m` or `--model` picks the model,
  `--provider` picks the inference provider (default auto; built-in or a user-defined name from
  `providers:` in the Hermes config), `--in DIR` changes into the work dir before starting,
  `--max-turns N` caps tool-calling iterations per conversation turn (default 500, or the config
  value), `--yolo` bypasses dangerous-command approval prompts, `-Q` or `--quiet` suppresses
  banner, spinner and tool previews for programmatic use, and `--ignore-user-config` and
  `--ignore-rules` (which skips auto-injection of `AGENTS.md`, `SOUL.md`, cursor rules, memory
  and preloaded skills) plus `--safe-mode` give isolated runs. Top-level `hermes --help` also
  lists `-z` or `--prompt`-style flags (`-z PROMPT`, `-m MODEL`, `--provider`, `--reasoning`,
  `-t TOOLSETS`), but the subcommand help is the reliable one; UNVERIFIED which top-level flags
  forward to the chat session the same way.
- Pointing at the server: the Hermes adapter README says to export the OpenAI-compatible base
  URL and key environment variables and run with model `openai/inkling-hermes`. The exact
  environment variable names are in that README block (read the source file; this plan does not
  retype secrets or paths). `hermes config --help` confirms there is a config command with
  `show`, `edit`, `get`, `set`, `unset`, `path`, `env-path`, `check` and `migrate`, and
  `hermes model --help` is the interactive picker over the portal and inference URLs, so the
  model name and provider can also be set there. The exact local config file path was not read
  in this session (the launcher keeps the user config under the hermes home; the path printed by
  the config command is UNVERIFIED here). Hermes evaluated server mode is OpenAI-compatible
  chat completions, which is the same mode Loom serves for pi — so this is the closer match.
  The card says to set the stream read and stale timeouts to 1800 seconds if long turns get cut.
- Reasoning effort: `hermes chat --help` shows `--reasoning LEVEL` with values
  `none`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max` or `ultra`, overriding the
  `agent.reasoning_effort` config for the run. For the low-effort design, pass `low` here. The
  adapter was trained at `high`, so see the warning in sections 1 and 5.
- Tool-call format: the evaluation ran OpenAI-compatible chat completions with the vLLM
  inkling tool and reasoning parsers, so the tools the model sends go as chat-completions tool
  calls, which is the shape Loom and pi already use. The exact Hermes default toolsets are not
  listed in `hermes chat --help` (only `-t` or `--toolsets` with a comma list) — UNVERIFIED which
  toolsets are on by default and what the file tools are named. The 100-step limit from the
  evaluation is a harness cap; the help default is 500 turns, so set `--max-turns 100` to match
  the evaluation unless the owner wants the pi-style 100-step shape by default.
- What a headless run on one of our briefs would do (predicted): `hermes chat -q "<prompt>"`
  would run a single non-interactive query in the work dir (`--in` or the shell cwd), call the
  model over chat completions, run its tools locally, and print the final response (quiet mode
  prints only the final response and session info). It would not use the pi runner or the pi
  session layout, but `--ignore-rules`-style isolation plus passing the brief as the query, and
  copying vendor folders and tool wrappers into the work dir the same way `run_pi.sh` does, is
  the direct equivalent (see section 4). Add `--yolo` for headless approval behavior; which
  approval prompts would otherwise appear is UNVERIFIED. Web tools were left on in the Hermes
  evaluations; our briefs forbid network fetches, so disable web toolsets or keep the vendor
  copy so the model does not need the network (see section 5).

Version note: local `codex --version` is 0.172.0, matching the evaluation version in the codex
card. Local `hermes --version` is Hermes Agent v0.20.1, older than the v0.22.6 the Hermes card
evaluated with. Tool, config and timeout behavior may differ; mark Hermes results with the
actual installed version and re-check the card's snippets against it before running.

Loom tool-format match summary (from the files): pi sends 4 tools over chat completions and Loom
accepts them (T28 notes, ledger E037). Hermes was evaluated over chat completions with inkling
parsers, so it should send the same family of tool calls; exact tool names are UNVERIFIED. Codex
was evaluated over the Responses API, which Loom is not proven to serve (UNVERIFIED). Neither
codex nor hermes writes the `metrics_before.prom` and `metrics_after.prom` pair that
`run_pi.sh` saves around each pi call (see `HANDOFF.md` section 2), so token and speed
accounting for new-harness runs needs an external read of the server metrics endpoint before and
after each run, the way `run_pi.sh` does it for pi. UNVERIFIED whether codex or hermes exposes
per-turn output token counts through its own logs; the adapter cards count tokens from the
harness session log with the model tokenizer, so save those logs verbatim.

## 4. Experiment design (fewest runs)

Goal: show whether each adapter helps in its own harness, with the same briefs as our other runs,
low effort first, one run each. The four briefs named in the task map to arms the pi runner
already knows (`bench-suite-local/run_pi.sh`):

- lighthouse: brief `bench-suite-local/capability/lighthouse/tasks/lh_t1.md`, cap 2700 s.
- shader cottage: brief `bench-suite-local/shader/sc_t1.md` with env note
  `bench-suite-local/shader/env_note.txt`, cap 1200 s.
- dusk showpiece: brief `bench-suite-local/showpiece/ps_t1.md` with env note
  `bench-suite-local/showpiece/env_note.txt`, cap 3600 s.
- Blender dawn shot: brief `bench-suite-local/capability/blender/tasks/t3_shot.md` (arm
  `bl_t3`), cap 10800 s in the runner.

All four take the environment note plus the task file as the prompt, with the tool note and
vendor copies the runner adds (see below). Caps above are the runner caps in `arm_setup`;
`run_pi.sh` caps are the wall budget for the arm including continuations.

Design: 8 runs total. For each harness (Hermes, Codex) run the 4 briefs once at low effort.
That is 4 runs under Hermes with its adapter merged into the Coder weights, 4 runs under Codex
with its adapter merged into the Coder weights. Controls that would be needed for a full
adapter-vs-base claim (same harness, same brief, unmerged Coder) are not in this minimal set
because the owner asked for the fewest runs that show whether each adapter helps in its own
harness; the read-out is therefore one run each against the existing pi-adapter reference runs
on the same briefs and same caps (ledger rows cited below), not a paired base-vs-adapter
difference. If the owner wants the paired difference, add 8 more runs (same 4 briefs times 2
harnesses on the unmerged Coder card) and read the pair, not the absolute score. Do not add
effort levels, repeats or a second attempt in this pass: with one run each, noise dominates the
card intervals (for example Hermes SWE pass at 3 plus or minus 10.7 points, Codex plus or minus
12.3 points, pi 1 h avg at 3 plus or minus 6.4 points), so a single low-effort run can only
show a large effect or a wiring failure, not a small accuracy difference.

Order: Hermes first, Codex second (Hermes is the closer API match; see section 3). Within each
harness run lighthouse first (cheapest and fastest to score), then shader cottage, then the
dusk showpiece, then the Blender dawn shot. Run sequentially on one GPU; do not parallelize
against the in-progress Qwen run (owner to schedule; this note starts nothing).

Effort: `low` for both harnesses. Hermes takes it as the chat reasoning level (`low` per
`hermes chat --help`); Codex has no effort flag in the help run here, so UNVERIFIED how to set
`low` — the owner must confirm the config key before the Codex leg and record what was sent (for
example in a saved request log or config dump). Do not silently run Codex at its `high` default
and label it `low`. All three adapters were trained at `high` (see section 1), so a low-effort
run tests the adapter off its trained effort; read the outcome as a harness-plus-adapter-under-
low-effort signal, not as the card's published `high` numbers. The pi lane already has low-effort
reference points on these briefs (E040 lighthouse low, E041 voxel low, E045 pymovie low, E062
shader at 600 and 1200 s, E060-E061 showpiece at low) but those are different briefs and caps
and a different harness, so they are context, not controls.

What each harness needs to run our work-dir setup. `run_pi.sh` `arm_setup` does: make an
isolated work dir, copy the three.js core module and (for the showpiece) the addons into a
vendor folder inside the work dir, build the prompt as environment note plus task file, and (for
guidance runs) copy guidance files into the work dir. The pi call then runs with the work dir
as cwd, `--session-dir` inside the work dir and `--session-id pi-<arm>`, and continuation by
sending `Continue.` after a length stop. For Hermes and Codex replicate the same layout without
pi: one isolated work dir per run, vendor folders copied in, the same prompt text passed as the
query (Hermes) or exec prompt (Codex), cwd set to the work dir (`--in` or `-C`/`--cd` or the
shell), session and harness logs saved outside the page under test so the checker does not count
them as deliverables, and tool wrappers the runner puts on PATH (chrome-shot for scene arms,
the Godot and Blender tool notes in the guidance text, godot-shot where relevant) available on
PATH in the work dir. Use the hermes isolated-run flags (`--ignore-user-config` and
`--ignore-rules` or `--safe-mode` from the help) and the codex isolated flags
(`--ignore-user-config`, `--ignore-rules`, `--ephemeral` if the owner wants no persisted
sessions, long-output via `--json`) so the user config and auto-injected rules do not leak in.
Do not read or write the user pi, codex or hermes config files directly; pass config by flag or
by saving an isolated agent or profile folder the way `run_pi.sh` uses `PI_AGENT_DIR` for pi
(T28 notes section 2). Copy `bench-suite-local/pi/models.json` style values (base URL, model id,
context window 131072, output cap 32768, temperature 1.0) into the corresponding hermes and codex
config for the run, and record them. If codex needs Responses and Loom does not serve it
(UNVERIFIED, see section 3), stop after the smoke and let the owner choose a proxy or a different
server; do not substitute the pi adapter to make the run go through.

Scoring, same as our other runs:

- lighthouse: `bench-suite-local/lighthouse/check_lighthouse.py` in default mode (8 checks:
  `one_html`, `no_console_errors`, `canvas_fills_window`, `frames_change`, `sky_darkens`,
  `drag_orbits`, `wheel_zooms`, `frame_time`). Score is the passed over total count plus the
  frame metrics. The checker is blind to content beyond these behaviors (ledger E062 shows 7 of 7
  with no cottage in any frame), so always also look at the saved screenshots by eye.
- shader cottage and dusk showpiece: the same checker with `--generic` (7 checks, same minus
  `sky_darkens`). Score is passed over total plus the frame metrics, plus by-eye review of the
  first frame and the saved screenshots (the briefs are judged from the first frame on load).
  Save the wall time, the step count, the output token count and the image-look count from the
  harness logs the way the pi passes do.
- Blender dawn shot (`bl_t3`): no automated grader is wired for this arm (ledger E043 and the
  runner show graders for `bl_t1`, `bl_t2`, `bl_fix`, `cad_*` and `gd_*` but not `bl_t3`;
  `run_scene_check` handles scene arms only). Score by eye: poster frame, sampled frames, `shot.mp4`
  (1920 by 1080, 24 fps, 240 frames, 10 seconds per the brief), `shot.blend`, scripts and the
  README deliverables listed in `bench-suite-local/capability/blender/tasks/t3_shot.md`. Record
  delivered or timed-out (no video) explicitly; ledger E049 shows a `high` run timed out with no
  video while the `low` pair delivered in 766 s.
- Who looks: the operator opening the rendered frames (judged by eye in recent ledger rows,
  for example E022, E045, E060). Checker scores alone are not quality evidence
  (E060: checker rates low above high on the showpiece brief while by-eye rates high above low).
  Save the harness session log, the final message, the metrics pair (see below), the checker
  JSON, and the screenshots or frames with each run.

Budget clock. The budget clock is a pi extension (`bench-suite-local/pi/ext/budget-clock.ts`)
injected only through `run_pi.sh` when `BUDGET_CLOCK=1` adds it with `-e` and sets
`BUDGET_SECONDS`, plus AGENTS.md completion text. Under codex and hermes there is no equivalent:
hermes default is 500 turns (set `--max-turns 100` to match its evaluation), codex exec ends when
the agent stops. So under the new harnesses: there is no phase or floor signal, no delivery-phase
tool blocking, and no how-to-finish text; the run ends when the agent replies with no tool call
or when the external cap kills it. Expect the failure mode the clock was built to fix (T37 to T40
and T46 hitting the cap with nothing finished, ledger E057-E063): a run may work until the cap
and deliver nothing. Mitigate by enforcing the same external caps as `run_pi.sh`
(match `arm_setup`: 2700, 1200, 3600 and 10800 s as listed above) and by keeping the
completion-and-termination paragraph and the finish-by-reply-with-no-tool-call instruction in a
project file the harness will read where possible (for hermes that may be injected by the
harness or passed in the prompt; UNVERIFIED for both harnesses whether any AGENTS.md-style file
is auto-read — feed the instruction in the prompt text itself to be sure, and record the exact
prompt sent). Without this, wall time variance will be large and the comparison will be of
stopping behavior more than of model help. With it, the clock runs in message form only; the
external cap is the enforcement.

Time cost. Upper bound from the runner caps: per harness, 2700 + 1200 + 3600 + 10800 = 18,300 s
(about 5.1 h) sequential; both harnesses about 10.2 h sequential. Realistic low-effort cost from
pi reference runs on similar briefs (single runs, see ledger): lighthouse low 147 s (E034, pi
adapter), 403 s at low (E040), 767 s with vision in T36; shader cottage 555 s at 600 s cap and
1,113 s at 1200 s cap (E062); showpiece low stopped itself at 1,902 s (E061) vs capped at 3,601 s
(E060 low); Blender dawn low 766 s delivered (E043) vs `high` 5,400 s timed out (E049). A
planning range per harness is therefore roughly 2 to 5 h of GPU bench time for the 4 runs if the
agents stop themselves, and up to the 5.1 h cap if they do not; add the conversion, card and
smoke time in section 2 plus one scratch-prompt smoke per harness in section 3. Score time is
operator time: checker runs are short, by-eye review is the long part (ledger notes minutes to
tens of minutes per run). Do not start while the Qwen run is in progress, and record the actual
harness versions (codex 0.172.0 seen locally; hermes v0.20.1 seen locally vs v0.22.6 evaluated)
in every run folder.

## 5. Risks and open questions

Owner decisions and risks (from the files):

- Low effort vs trained effort. All three adapters are trained and evaluated at `high`. Running
  `low` first means the Hermes and Codex adapters run off-distribution. The pi card warns the
  `high` adapter must not be set to `none` (use the preview adapter for that). Ask: does the
  owner want low first for speed and comparability, or a high-effort Hermes and Codex leg that
  actually tests what was trained? If low first is the choice, read a bad low result as
  inconclusive for the adapter, not as a failure.
- Base vs Coder stacking. The adapters were trained on `thinkingmachines/Inkling-2-Mini`; our
  lane merges them into `ccore/Inkling-2-Mini-3D-Coder` weights. The repo states the benefit is
  measured, not assumed (`HANDOFF.md` section 1, T13 notes). The pi evidence (E037 vs E038 at
  `high`) shows a large speedup at equal checker score on one brief, not a general capability
  proof. The same caveat applies to any new merged card: a better checker score under hermes or
  codex may reflect the Coder base, the adapter, the harness or the stop behavior.
- API match. Hermes chat completions looks close to Loom; Codex Responses does not (UNVERIFIED
  whether Loom serves Responses). The pi card says its adapter was not trained or evaluated on
  Responses. Owner to decide the Codex server path (Responses server or proxy) and to confirm
  the codex config key for reasoning effort and output cap before the Codex leg. UNVERIFIED from
  the help run here: codex temperature and max-token settings for a custom provider.
- Version skew. Hermes installed is v0.20.1; the card evaluated v0.22.6. Config keys, tool
  defaults and timeout names may differ. Confirm the card snippets against the installed
  version and the config show output, and record the version in each run. Codex matches
  (0.172.0).
- Output cap and context. The cards advise up to 32k output tokens per turn at 131k context.
  Our pi runs hit the combination where input plus 32768 exceeds 131072 and draws Loom 400
  `OUT_OF_RANGE` (E038). With different harnesses the same long sessions can hit the same wall
  differently (codex retry after 5 minutes, hermes stream timeouts at 1800 s). Pre-agree the
  per-turn cap, the context window and the continuation policy for each harness, mirroring
  `run_pi.sh` (`Continue.` resume up to 5 times, `maxTokens` 32768).
- No budget clock under the new harnesses. Hermes defaults to 500 turns; codex has no turn limit
  in the help. Without a port of the clock (status, phase and floor lines as ephemeral tails),
  runs may hit the external cap with nothing delivered (T37 to T40 pattern) or stop early for
  harness reasons (first-turn no-tool-call stops seen 3 times in about 3,000 pi turns, ledger
  E063). Owner to decide whether to port a minimal clock or rely on the prompt text plus the
  external cap, and how to score a cap-hit with no deliverable.
- Sandbox and network. The adapter evaluations ran in HF Sandboxes. Our lane runs harnesses
  locally with the GPU server; sandbox flags differ per harness (`codex --sandbox` values,
  `hermes --yolo`). The Hermes evaluation left web tools on and counted online lookups toward
  its Terminal-Bench score; our briefs forbid network fetches and ship vendor copies. Disable web
  toolsets and web search or prove the vendor path is used; log any network use as a contamination
  risk. UNVERIFIED: the exact sandbox policy that matches the evaluation.
- Tool and prompt differences. Pi sends `read`, `bash`, `edit`, `write`; codex sends
  `exec_command`, `write_stdin`, `request_user_input` and `apply_patch`; hermes tool names are
  UNVERIFIED. A tool-naming or parser difference changes tool-call counts and steps, which is
  exactly the efficiency axis the adapters claim (16 to 33 percent fewer calls). Keep the work-dir
  tools (chrome-shot, godot-shot, Blender render, commit of a deliverable) identical in effect
  and record the raw tool-call counts per harness without normalizing them away.
- Single-run noise and blind checkers. One run per brief per harness cannot separate adapter
  help from sampling noise at these intervals (plus or minus 6 to 12 points on the cards). The
  scene checkers pass broken-looking pages (E062) and the showpiece checker rates the weaker
  by-eye run above the stronger (E060). Result by eye is the record; checker scores are wiring
  checks. If a run is borderline, the owner needs to decide whether to repeat it before drawing a
  conclusion.
- Scheduling and disk. A Qwen run is in progress; do not start servers or bench jobs now. Two new
  merged GGUFs will cost about 35 GB plus re-running the export twice. The pi GGUF and the BF16
  base are both marked keep or delete in the repo; owner to confirm keep before a double export.
- Licenses. The adapter and Coder weights are marked Apache-2.0 in the local READMEs; the wider
  license set for the project notes was not fully verified locally (`HANDOFF.md` section 6).
  Nothing in this plan publishes weights.

## Closing message

Wrote `bench-suite-local/harness-adapters/PLAN.md` only, from the local adapter READMEs and
configs, the T12, T13 and T28 notes, `HANDOFF.md`, `LOOM-LEDGER.md`, the pi exporter, card,
agent config and runner, the lighthouse checker and budget-clock extension, and the codex and
hermes help output run here. Unsure / UNVERIFIED: whether Loom serves the Responses API codex
needs; the exact codex config keys for reasoning effort, temperature and output cap; hermes
default toolsets and config file path and behavior differences between v0.20.1 installed and
v0.22.6 evaluated; hermes task-count split (card TODO); any AGENTS.md auto-load by codex or
hermes; system prompt and tool-schema details beyond the card summaries; wall time for the
repeat conversion (not recorded in the notes); the low-effort behavior of both new adapters.




