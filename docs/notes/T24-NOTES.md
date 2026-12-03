# T24 — Reasoning-level proxy for Paiton (prepare only)

Done 2026-12-01, CPU only. No GPU, no model, no service started or stopped
(`inkling-loom-coder.service` untouched). No project file outside this folder was
read; the only external read was one self-created scratch log under
`/tmp/opencode/` while debugging the first proxy error (all final test artifacts
are under `benchmarks/results/loom-rt/T24/`). Commands used: `python3`, `curl`,
`ss`, `pgrep`, `dsh --profile headless` against my own stub, and `kill` on my own
test processes; no `systemctl`, no `sudo`. `dsh` wrote its session under `~/.dsh`
(not read). No `*/hidden/*` file was read.

## Files

- `bench-suite-local/reasoning_proxy.py` — stdlib-only localhost proxy.
  `--port` (default 18195), `--upstream` (default `http://127.0.0.1:8195`),
  `--timeout` (default 3600 s), `--quiet`. It forwards `/v1/*` to the upstream.
  For `POST /v1/chat/completions` it copies top-level `reasoning_effort` into
  `chat_template_kwargs.reasoning_effort`, keeping existing kwargs and leaving
  every other field, including the top-level field, unchanged
  (`rewrite_chat_body`, reasoning_proxy.py:27; call at :107). Responses are
  relayed as HTTP/1.1 chunked, one `read1` at a time, flushed per chunk
  (`_relay`, :129; write/flush :146-147); there is no 300 s timer and no body
  buffering. Request bodies may be Content-Length or chunked
  (`read_request_body`, :46).
- `bench-suite-local/stub_upstream.py` — stub OpenAI upstream. Modes: `normal`
  (JSON, or a proper SSE stream with `finish_reason` when `stream` is true),
  `timed` (SSE chunks 0.5 s apart), `slow` (SSE spread over `--slow-total`,
  default 400 s). Logs every request body and every SSE send.
- `bench-suite-local/test_reasoning_proxy.py` — runs the three checks below,
  starting and stopping its own stub and proxy on ports 18195-18197 /
  18295-18297.

These are new files in `bench-suite-local/`; like `run_pi.sh`, they are not in
`bench-suite-local.patch`, which only carries changes to files present in
`bench-suite/`.

## Results

`python3 bench-suite-local/test_reasoning_proxy.py` (final run 17:18-17:24;
`benchmarks/results/loom-rt/T24/test_summary.json`):

| check | result | evidence |
| --- | --- | --- |
| body | PASS | `reasoning_effort: low` plus existing `chat_template_kwargs {temperature: 0.5, top_p: 0.9}` arrived as `{temperature: 0.5, top_p: 0.9, reasoning_effort: low}`; top-level `reasoning_effort`, `model`, `max_tokens` and `messages` unchanged; a request with no `reasoning_effort` was forwarded untouched |
| timing | PASS | 6 SSE chunks 0.5 s apart: send gaps 0.5/0.5/0.5/0.5/0.5, receive gaps 0.5/0.5/0.5/0.5/0.5, total 2.501 s; each chunk arrived after it was sent and within 1 s of that send |
| slow | PASS | 9 SSE chunks spread over 400 s (50 s apart): all 9 plus `[DONE]`, elapsed 400.0 s, no cut, no exception |

A DSH end-to-end smoke through the proxy also passed: a copy of
`bench-suite/models/inkling-coder-low.cordis.yml` with `baseURL`
`http://127.0.0.1:18195/v1`, run as `dsh --profile headless ... "Say OK"`,
exited 0 (2 POSTs: session title plus agent call). Both bodies carried
`chat_template_kwargs: {"reasoning_effort": "low"}` while the top-level field
remained `low` (`dsh_stub.jsonl`, `dshwork/events.jsonl`, empty
`dshwork/stderr.log`).

## Exact start command for T16

With Paiton on 8195:

```bash
cd /home/boxwrench/models/inkling-2-mini-3d-coder
python3 bench-suite-local/reasoning_proxy.py --port 18195 --upstream http://127.0.0.1:8195
```

Detached, as T16 runs detached:

```bash
cd /home/boxwrench/models/inkling-2-mini-3d-coder
systemd-run --user --unit=reasoning-proxy --working-directory=$PWD \
  python3 bench-suite-local/reasoning_proxy.py --port 18195 --upstream http://127.0.0.1:8195
```

Point the Paiton DSH patches at the proxy (`baseURL: http://127.0.0.1:18195/v1`)
instead of 8195 when using it. If T16 finds a cordis `extraBody`-style option
that makes DSH send `chat_template_kwargs`, the proxy is unnecessary; otherwise
this is the fallback. The proxy adds the field; it does not remove the top-level
`reasoning_effort`.

## Raw files

`benchmarks/results/loom-rt/T24/`: `test_summary.json`,
`body_stub_requests.jsonl`, `timed_stub_requests.jsonl`,
`timed_stub_timing.jsonl`, `slow_stub_requests.jsonl`, `slow_stub_timing.jsonl`,
`dsh_stub.jsonl`, `dsh-smoke.cordis.yml`, `dshwork/`.

No ledger entry is specified for T24. Stopping after these notes.
