# T17 — Reproduce the `bl_fix` runaway and find its cause

Done 2026-12-01. GPU 1 bench instance `inkling-loom-bench`, port 18495. Production (`inkling-loom-coder.service`,
GPU 0, port 8094) and `inkling-dsh-web.service` were never touched. `~/.dsh/**` was used read-only except for a
temporary resume probe against a local stub; the original session file was snapshotted and restored
byte-identically (md5 `8cff7e7f31c13daf70a8b988ef092b04` before and after). Raw files under
`benchmarks/results/loom-rt/T17/`.

## Step 1 — reconstructing the step-23 request

Source: `bench-runs/capability/inkling-coder-low-20261201-1240/bl_fix/run.json` gives session
`session-3dcf0d8a-a3bf-497e-b902-8b62674fa974`; its log is
`~/.dsh/sessions/--home-boxwrench-bench-iso-4688529559cc-work--/session-3dcf0d8a-.../session.v4.jsonl.zstd`
(84-frame zstd JSONL, copied to `T17/bl-fix-session.jsonl`).

`T17/build_request.py` rebuilds the body from the session: the stored system message, the three initial user
messages (task, runtime-context snapshot, skill catalog), then each step's `assistant/message` and `tool/result`
in order, plus the 24 tool definitions from the single `request/header` event. Wire shape was taken from DSH
itself: a stub OpenAI server (`T17/dsh-probe/stub_server.py`) captured a live multi-step DSH body, which shows
`{role, content:null, reasoning_content, tool_calls:[{id,type,function:{name,arguments:<JSON string>}}]}` for
assistant turns and `{role:"tool", content, tool_call_id}` for results. Top-level fields:
`model, messages, tools, max_tokens: 24576, reasoning_effort: "low", store: false, stream, stream_options:
{include_usage: true}`. **DSH sends no temperature/top_p/top_k/seed.**

One injection was missed on the first pass and then added: `agent/inbox/spliced` seq 125, a `tool-jobs` notice
(`target: next-step`) delivered at 12:45:38, immediately before step 23:

> background job bash-18 (bash: find / -name "broken.png*" -newer /tmp ... ) finished [status: completed,
> exit code: 0]. Read its output with job_output.

Verification:

- **Byte-exact history.** Resuming the session against the stub (`T17/dsh-probe/requests.jsonl`, request 7)
  produced DSH's own next body. Messages 1–47 are identical to the reconstruction; only the system message
  differs (it carries the current working directory), plus two trailing turn-2 injections (`continue`, a fresh
  runtime-context snapshot). Tool specs are semantically identical (DSH wraps them as `{type, function}`);
  normalized comparison is equal.
- **Token arithmetic.** `/v1/chat/completions/input_tokens` on the rebuilt body = **45,515**. DSH's step-22
  usage gives a 45,099-token context (`cacheReadTokens` 45,041 + `inputTokens` 58); adding the recorded
  step-22 output (208), the step-22 tool result (~125) and the notice (83) gives ~45,515. Agreement within 0.3%.
- **Cache accounting matches the arm.** A cold request reports `prompt_tokens = prefill_tokens = input_tokens`;
  a repeat request caches one 2,048-token block, so `prefill_tokens` reads 45,432 − 2,048 = 43,384, against the
  43,323 seen for each cold retry in the arm's Loom counters.

Artifacts: `T17/request-step22.json` (the replayed body), `request-step21.json` (step-22 warm-up),
`request-step22-noreason.json` (ablation), `build_request.py`.

## Step 2 — direct replays on the patched 128k-sampler card

Replayed `request-step22.json` to `http://127.0.0.1:18495/v1/chat/completions`, streaming, seeds 1–3,
`max_tokens` 24,576, 10-minute cap (`T17/replay.py`; raw under `T17/runs/`). None hit the cap.

| Build | seed | temp | wall s | TTFT s | last delta s | largest gap s | chunks | finish | completion | cached | dec tok/s | reasoning chars | repeated 12-gram share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| patched | 1 | – | 15.9 | 11.0 | 12.3 | 10.8 | 63 | tool_calls | 408 | 2,048 | 308 | 351 | 0.0% |
| patched | 2 | – | 15.9 | 11.0 | 12.3 | 10.9 | 63 | tool_calls | 408 | 2,048 | 310 | 351 | 0.0% |
| patched | 3 | – | 16.1 | 11.2 | 12.5 | 11.0 | 63 | tool_calls | 408 | 2,048 | 305 | 351 | 0.0% |
| patched (notice) | 1 | – | 14.6 | 10.9 | 12.7 | 10.8 | 82 | tool_calls | 301 | 2,048 | 172 | 479 | 0.0% |
| patched (notice) | 2 | – | 14.7 | 11.0 | 12.8 | 10.9 | 82 | tool_calls | 301 | 2,048 | 171 | 479 | 0.0% |
| patched (notice) | 3 | – | 14.9 | 11.2 | 12.9 | 11.0 | 82 | tool_calls | 301 | 2,048 | 171 | 479 | 0.0% |

The first three rows are the body without the tool-jobs notice (an earlier variant, kept for comparison); the
last three are the corrected body. All six are deterministic across seeds. A six-seed sweep (4–9) on the same
card was also identical (301 tokens, `bash` call). With explicit `temperature 1.0` the output varies by seed
(278/301/342 tokens, different reasoning wording) but still ends in a tool call; repetition stays 0%.

Behaviour: the model notices the real fault first — the render came out 480×270 while the scene says
1920×1080 — and calls `bash` to dump `scene.render` settings (`resolution_x/y`, `resolution_percentage`, …).
This matches the first ~350 characters stored from the arm's attempts. It does **not** loop.

No mid-stream stalls: the largest chunk gap equals the initial prefill (cold ~11 s, warm ~2 s); deltas then
arrive continuously. `finish_reason` is `tool_calls`; the server sends a final usage chunk.

## Step 3 — unpatched control

Stopped `inkling-loom-bench`, started the unpatched 128K card with the same unit name, port and 30 GiB
(`INKLING_LOOM_CONTEXT=128k` → `experiments/build/loom-coder/model-rdna4-markers-128k.json`), then repeated
step 2 with seeds 1–3 and one `reasoning_effort: low` + `temperature: 0` run (`T17/run_unpatched.sh`).

| Build | seed | temp | wall s | TTFT s | chunks | finish | completion | dec tok/s | repetition |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| unpatched | 1 | – | 15.8 | 12.1 | 82 | tool_calls | 301 | 173 | 0.0% |
| unpatched | 2 | – | 4.0 | 0.36 | 82 | tool_calls | 301 | 174 | 0.0% |
| unpatched | 3 | – | 4.0 | 0.32 | 82 | tool_calls | 301 | 174 | 0.0% |
| unpatched | 1 | 0.0 | 4.0 | 0.35 | 82 | tool_calls | 301 | 174 | 0.0% |

Identical to the patched card. **The unpatched build does not reproduce the runaway either.** The bench was
left running on this unpatched card, as ordered.

## Step 4 — DSH's side

- `bl_fix/stderr.log`: `dsh: TRANSPORT: terminated`. `events.jsonl`:
  `turn_end {reason:{kind:"error", error:{message:"terminated", code:"TRANSPORT"}}}`.
- The session records **6 `assistant/attempt`s and 5 `llm/retry` events**, all for step 23, policy
  `["normal",5,[EMPTY_RESPONSE,RATE_LIMIT,SERVER,TIMEOUT,TRANSPORT],500,10000,0.1]`, delays
  486 / 1,029 / 2,183 / 3,687 / 7,205 ms, failure `terminated`/`TRANSPORT` each time.
- Attempt windows (session timestamps) and work done (T10 metrics timeline):

| attempt | start | end | duration | committed decode | new prefill |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | 12:45:38 | 12:50:40 | 301.9 s | 22,308 | 403 (warm) |
| 2 | 12:50:52 | 12:55:56 | 303.4 s | 22,015 | 41,277 |
| 3 | 12:56:09 | 13:01:12 | 303.3 s | 22,713 | 43,323 |
| 4 | 13:01:26 | 13:06:30 | 303.3 s | 22,627 | 43,323 |
| 5 | 13:06:45 | 13:11:48 | 303.2 s | 21,879 | 43,323 |
| 6 | 13:12:08 | 13:17:11 | 303.2 s | 21,263 | 43,323 |

- Arm-window Loom counters: prefill 255,712, decode 141,084, draft proposed 94,803, accepted 46,275. Draft
  acceptance collapses monotonically across retries (11,111 → 2,498 of 11,197 → 18,764 proposed), i.e. the
  retry paths drift.
- **Each retry resent the full request**: five cold prefills of 43,323 new tokens (≈45,515 − one surviving
  2,048-token cache block) prove no prefix reuse after an aborted stream. The T10 metrics timeline records
  observation counters only, not `requests_total`, so the six-request count comes from the session itself
  (1 initial + 5 retries), corroborated by the prefill pattern.
- The ~303 s stop is not a generic Loom limit: a synthetic request on the same server streamed **60,000
  completion tokens over 614.7 s** (`finish_reason: length`). It is not a DSH client cap either: a stub
  streaming one chunk every 0.5 s was consumed for the full 400 s (the title call alone timed out at 60 s, its
  own `timeoutMs`). So each arm stream ended early for a stream-specific reason and DSH classified the early
  close as transport (`terminated` maps to `TRANSPORT` in `dsh-llm-pi-ai`).

## Step 5 — cause

- **Not the sampler patch.** Patched and unpatched replays are token-identical for seeds 1–3, and the
  unpatched control did not run away.
- **Not reproducible prompt-intrinsic model behaviour.** Across 20 controlled replays on the two builds
  (seeds 1–9, notice present/absent, temperature 0 and 1.0, cold and warm caches) the model always emitted a
  tool call after 278–408 tokens with 0% repeated 12-grams. The arm's ~22,000-token reasoning blocks did not
  reappear.
- **What the arm actually shows** is a degenerate long-reasoning trajectory (≈21–23K committed tokens per
  attempt, no tool call) whose stream then closed early and was classified `TRANSPORT: terminated`; DSH's
  retry policy re-sent the whole ~45K-token request five more times, turning one stuck turn into 2,094 s and
  a failed arm.
- The stack is not bit-deterministic here: regenerating the arm's step-22 request yields slightly different
  text and 159 completion tokens against the recorded 208 (reasoning “Can't view images…” vs “I can't view
  images…”, shorter tool arguments). Small trajectory differences therefore exist between runs, and the
  runaway is best described as **state-dependent/stochastic model overthinking, amplified by DSH's retry
  policy** — not by the sampler patch. Because it does not reproduce, this remains a strong inference rather
  than a demonstrated mechanism.

Production guidance (for Claude; nothing changed): the sampler patch is exonerated. The actionable risk is a
single stuck turn being retried five times with full re-prefill; consider suppressing or shortening retries
for long-running `TRANSPORT` streams, and/or bounding this model's per-turn output more tightly than 24,576
tokens. Any change to `max_tokens`/retry policy is a production decision.

## Cleanup

Original session directory restored byte-identically; the temporary resume copy and scratch work dirs were
removed; stub/slow/probe systemd units stopped. `inkling-loom-bench` is active on GPU 1, port 18495, with the
unpatched 128K card, preset `chat`, 30 GiB. GPU 0 / 8094 and both protected services are unchanged.
