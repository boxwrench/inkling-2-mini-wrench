# T7b — Where does sampling cost decode time?

Read-only half of T7. No `.loom` file edited, no GPU, no service touched, no ledger entry
(E018 stays NOT RUN until the GPU controls run). Line numbers are from the built library
that the cards actually load unless marked "source".

## Which program serves

The launcher passes the card straight to `loom-serve` (`experiments/run-loom-coder.sh:9-19`).
Every Coder card lists `program-rdna4/llm.loom` plus `program/{control,service,storage,prepare}.loom`
as its programs (`experiments/build/loom-coder/model-rdna4-markers-128k.json:11-27`). That
library contains the mainline-style kernels `g_head_select` (`:17980`) and `g_spec_accept`
(`:39863`) and no `inkling_sample_*` symbols, so the served sampler is the stock mainline one.
The catalog runtime under `runtime/loom-r9700/program/` is a different implementation and is
not referenced by these cards; it is summarised at the end.

## Vocabulary and buffers

- Real vocabulary 200,058 (`runtime/loom-r9700/program/config.loom:25`, `llm.loom:10889`);
  logits rows are padded to 200,064 f32 (`llm.loom:18051`), i.e. 800,256 B (~0.80 MB) per row.
- The head matvec also writes 1,563 chunk maxima per row, `{f32 bits, id}` per 128-row chunk
  (`llm.loom:18303`, stored at `:18332-18333`; 1,563 x 8 B = 12.5 KB).
- Verify width is `depth + 1` (`program/prepare.loom:136`), so at depth 1 `t = 2`.

## What runs, and when

- Ordinary decode: `g_head_select[%spans]`, one 256-thread workgroup per span, and only spans
  with the SELECT flag do work (`llm.loom:69059`, `:18014-18017`).
- Speculative verify: `rows = min(spans*width, t)` (`llm.loom:84248-84249`; source
  `llm.loom:76991-76993`), then `g_head_select[%rows]` (`:84291`) and `g_spec_accept`
  (`:84292`). At depth 1 that is 2 prediction rows, so sampling runs once per verify row,
  not only for the emitted token. `g_spec_accept` compares each prediction against the draft
  id (`:39863`, match loop `:32702-32742` in source).
- Draft step: `g_head_select[%spans]` for DSpark (`:85345`).
- Prefill/ordinary rows other than selected spans are not sampled.

## How top-k and top-p are computed

- **top-k is iterative partial selection, not a sort.** `k` rounds; each round scans the whole
  200,058-entry row and keeps the largest logit strictly after the previous pick in
  (value desc, id asc) order (`llm.loom:18052-18093`, load at `:18060`).
  `k = min(top_k, 64)` when `top_k > 0`, else `64` (`:18045-18050`). So production
  `top_k=20` costs exactly 20 full-vocabulary passes; `top_k=0` costs 64.
- **top-p is not a separate vocabulary pass.** After the k rounds, one lane computes
  softmax(l/T) over the k (<= 64) kept candidates, the shortest prefix reaching `top_p` of the
  mass, and the draw (`llm.loom:18096-18170`). Its cost is O(k) on one lane; it selects among
  the k candidates, it does not scan the vocabulary.
- No full-vocabulary sort kernel exists in either program.
- The cheap chunk partials are used only on the greedy branch (`:18024-18035`); the non-greedy
  branch rescans the raw logits.

## Does greedy skip it

Greedy (`temperature <= 0`, `:18021`) reads only the 1,563 chunk partials (12.5 KB, ~7 loads
per lane) plus two workgroup reductions. It skips every full-vocabulary pass, the top-p prefix
and the RNG. Greedy sampling is therefore nearly free next to the head GEMV, so the 13-15%
must come from the non-greedy branch.

## Arithmetic against the measured 13-15%

Measured (E016/T5): depth 0 code 98.9 -> 86.1 tok/s (-13.0%), prose 100.1 -> 86.7 (-13.4%);
depth 1 code 117.1 -> 99.7 (-14.9%), prose 126.3 -> 106.1 (-16.0%).

Depth 0 samples one row per step:

- step time: 1/98.9 = 10.11 ms greedy, 1/86.1 = 11.61 ms sampled; delta = **1.50 ms/token**.
- bytes scanned per row: 20 rounds x 0.80 MB = **16.0 MB**.
- effective rate: 16.0 MB / 1.50 ms = **10.7 GB/s**.

That is single-digit GB/s, far below the part's bandwidth, which is the signature of a
latency-bound single workgroup rather than an arithmetic or bandwidth cost: `g_head_select`
runs 256 threads (one workgroup per row, on one CU of a many-CU part) and the k rounds are
serially dependent (round r
excludes round r-1's winner, `:18052-18058`), so the 20 scans cannot overlap. Per lane that is
ceil(200,058/256) = 782 loads per round, 15,640 loads per row; 1.50 ms / 15,640 = ~96 ns per
load, which is 8-16 outstanding loads at 0.6-1.2 us VRAM latency. The code accounts for the
observed overhead on its own. Depth 1 doubles the sampled rows (t=2), which is consistent with
its slightly larger relative loss.

Sanity check: the same 16 MB read by a full-width kernel at a modest 500 GB/s would take 32 us,
~2% of a step. The cost is occupancy/latency, not FLOPs or bandwidth.

## Cheapest falsification

`experiments/sources/loom-r9700/tools/patch_sampler.py` already implements the fix: select the
top-k of the 1,563 chunk maxima, then run the same k rounds over only those k*128 logits
(2,560 elements instead of 200,058 per round, ~78x less scanned data, same ordering/tie rules).
It is applied in `sources/loom-r9700/package/program/llm.loom` and
`assets/loom-base/model/program/llm.loom` (both contain `selc_v` / "Patched: top-k chunks"),
but **not** in the Coder card's `build/loom-coder/program-rdna4/llm.loom`. Applying the same
patch there and rerunning the T5 settings (depth 0, temp 1.0, top-p 0.95, top-k 20) is the
cheapest direct test; since the 20 scans are the only extra work, it should recover most of the
13-15%.

## What the queued T7 controls will show (prediction)

In the served code, temperature 0 -> greedy partial scan; (temp 1.0, top-k 20, top-p 1.0) ->
k=20 full scans plus a trivial top-p prefix; (top-k 0, top-p 0.95) -> k=64 full scans. So the
second and third settings differ only in k (20 vs 64), and the second differs from production
only in top-p, which is O(k) on one lane. Expect setting 2 to match production's tok/s and
setting 3 to be much slower; that would confirm top-k's k passes are the whole cost and top-p
is free.

## The catalog runtime alternative (not used by these cards)

`runtime/loom-r9700/program/control/chat_sampler.loom` classifies rows (`:74-90`):
deterministic (temp==0 or top_k==1) or plain (top_k==0 and top_p>=1) take three kernels —
block-max stats over 128 blocks x 1,563 columns (`:115-180`), exponential race (`:183-270`),
combine (`:273-343`); every other row runs the vendor template in one 256-thread workgroup
(`lib/vendor/sampling.loom:227-351`). For temp 1.0 / top-p 0.95 / top-k 20 that template does
an initial full-vocab min/max scan, a 64-bit binary search over the key order for the top-k
cutoff (`sampling.loom:127-204`), a probability-mass scan, a second binary search for the
nucleus, and a final race scan — tens of full-vocabulary passes per row (up to ~64), worse
than the mainline stock path's 20. `hooks_dense.loom:159-161` launches these once per packet on
the selected rows (`epoch.loom:158-178`: an ordinary span contributes 1 selected row, a
speculative span contributes its full length). No Coder card references this program, so it
does not explain the measured numbers.
