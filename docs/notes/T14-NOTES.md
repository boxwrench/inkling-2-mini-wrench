# T14 — Sampler patch A/B

Question: does applying `tools/patch_sampler.py` to the Coder card's `llm.loom` recover the
13-15% sampled-decode loss without changing outputs? Lead from `T7b-NOTES.md`: the Coder
library runs `k` full-vocabulary passes (200,058 logits) per sampled row; the patch pre-selects
the top-k 128-row chunks and runs the same k rounds over only `k*128` logits.

GPU 1, device `amdgpu://id/000000e200000081013dbf7dd7035513`, port 18494, transient unit
`inkling-loom-exp`, 32K card, `INKLING_LOOM_MEMORY` left at the 28gib default (same as T5/E016).
GPU 1 was 66 MB used before the first run and 66 MB after the last; `inkling-loom-coder.service`
was active on GPU 0 throughout and was never touched.

## What changed

- `experiments/build/loom-coder/program-rdna4-sampler/llm.loom` — copy of
  `program-rdna4/llm.loom`, patched in place with
  `python3 -I experiments/sources/loom-r9700/tools/patch_sampler.py <copy>/llm.loom`.
  The tool takes a single `llm.loom` path and rewrites it in place (its docstring usage);
  it expects no special layout, so nothing else was changed. The tool refuses to patch twice.
- `experiments/build/loom-coder/model-rdna4-markers-sampler-32k.json` — copy of the 32K marker
  card `model-rdna4-markers.json` with exactly one line different:
  `program-rdna4/llm.loom` -> `program-rdna4-sampler/llm.loom` (verified by `diff`).
- `experiments/run-loom-coder.sh` — new `sampler` value for `INKLING_LOOM_CONTEXT` selecting
  that card; the `32k`, `64k` and `128k` cases are untouched.

Sanity check on the patch: the patched `g_head_select` kernel in the Coder copy is
**byte-identical** to the already-patched kernel in `experiments/assets/loom-base/model/program/llm.loom`
(14,150 bytes, `difflib` clean). The patch anchors matched the Coder source on the first try.

## Runs

Four measurement runs (`T14-measurement.py`, a verbatim copy of `T5-measurement.py`; its
`BASE` is already `127.0.0.1:18494`), two variants x two presets, temp 1.0 / top-p 0.95 /
top-k 20, seeds 1-3, 256 tokens, code and prose prompts. Plus four greedy runs
(`greedy-check.py`, temp 0, code prompt, 256 tokens) for the exactness check. Eight result
files in total.

| Variant | Card | Preset | Depth |
| --- | --- | --- | ---: |
| unpatched | `model-rdna4-markers.json` | `chat-no-draft` / `chat` | 0 / 1 |
| patched | `model-rdna4-markers-sampler-32k.json` | `chat-no-draft` / `chat` | 0 / 1 |

## Sampled decode tok/s (median of 3)

| Variant | Depth | Code | Prose |
| --- | ---: | ---: | ---: |
| unpatched | 0 | 85.93 | 86.31 |
| unpatched | 1 | 98.73 | 104.95 |
| patched | 0 | 99.02 | 99.90 |
| patched | 1 | 111.14 | 118.36 |

Ratios patched/unpatched: depth 0 code **1.152x (+15.2%)**, prose **1.157x (+15.7%)**;
depth 1 code **1.126x (+12.6%)**, prose **1.128x (+12.8%)**. All four clear the 10% bar.

Per-seed spread is wider at depth 1 (unpatched code 100.51 / 98.73 / 93.66; patched code
113.02 / 111.14 / 105.46) but the medians are consistent and the ordering holds in every seed.

Greedy (temp 0, code prompt, single run): unpatched 99.17 (d0) and 117.70 (d1); patched 99.91
(d0) and 118.19 (d1). The patch touches only the non-greedy branch, so this is expected.

## GPU 1 against E016 (GPU 0)

| Depth | Prompt | E016 GPU 0 | T14 unpatched GPU 1 |
| ---: | --- | ---: | ---: |
| 0 | Code | 86.1 | 85.93 |
| 0 | Prose | 86.7 | 86.31 |
| 1 | Code | 99.7 | 98.73 |
| 1 | Prose | 106.1 | 104.95 |

Within 0.5% at depth 0 and about 1% at depth 1, so GPU 1 is comparable and the A/B is valid.

## Exactness

- **Greedy, depth 0 and depth 1:** patched `content` and `reasoning` are byte-identical to
  unpatched (reasoning 1,148 chars both; `content` empty both, the runs ended at the 256-token
  cap in reasoning).
- **Sampled, depth 0, seeds 1-3, code and prose:** patched streams identical to unpatched for
  all six runs, both channels. Lengths match exactly.
- Extra, not required: sampled depth 1 is also identical for all six runs, and the depth-1 draft
  counters are identical (proposed 159, accepted 95, traversals 161, 1.594 committed/step).

Caveat: the endpoint does not return logprobs (`logprobs: true, top_logprobs: 5` comes back
`"logprobs":null` on every chunk), so identity is at the detokenized-text level, not proven at
the token-id level. Identical detokenized streams from the same tokenizer make a token-level
difference very unlikely, and the draft counters matching at depth 1 is independent evidence
that the verify path saw the same tokens.

## Decision

Adopt. Sampled decode improves 12.6-15.7% (bar: >=10%), greedy text is identical at both
depths, and sampled streams are identical at depth 0 (and depth 1). Production was not changed;
the patch is a library copy plus a new card, so Claude can apply it by pointing the launcher at
`INKLING_LOOM_CONTEXT=sampler` (or by rebuilding the production card's library from
`program-rdna4-sampler/llm.loom`).

## Files

- Measurement: `benchmarks/results/loom-rt/T14/{unpatched,patched}-depth{0,1}.json`
- Greedy: `benchmarks/results/loom-rt/T14/greedy-{unpatched,patched}-d{0,1}.json`
- Script copies: `benchmarks/results/loom-rt/T14/T14-measurement.py`, `greedy-check.py`
- GPU: `benchmarks/results/loom-rt/T14/gpu-during-patched-d1.txt`, `gpu-after-stop.txt`
- Boots: `benchmarks/results/loom-rt/T14/systemd-run-*.txt`, `model-*.json`
