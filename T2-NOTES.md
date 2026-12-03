# T2 notes: why verification cost grows with draft depth

Read-only analysis. No `.loom` file was edited. Evidence is from
`runtime/loom-r9700/program/dispatch/{hooks_experts,visit,layer,hooks_attn}.loom`,
`runtime/loom-r9700/program/kernel/experts/{router,routes,gate_up,down,down_w64}.loom`,
`runtime/loom-r9700/program/kernel/attn/{attn_tile,attn_merge,attn_kv_append}.loom`,
and the verify path in `experiments/sources/loom-mainline-vision/program/{llm,control}.loom`.

S1 evidence (`LOOM-LEDGER.md:33,49`): depth 2 accepted 57.6% (136/236) yet verify fell
from 70.3 to 52.4 steps/s and code decode from 117.1 to 112.2 tok/s. Depth 3 accepted
39.7% and verify was 53.4 steps/s. The depth-2 step is 1.34x slower for 1.5x the rows, so
the marginal row is cheaper than the first (expert weights are shared), but not free.

## 1. Are routed experts merged across rows, or read once per row? — SUPPRESSED

Merged across rows. `tasks` is built once per layer visit in `hooks_experts.loom:102`
(`records = min(cap*8, cap+128)`, `hooks_experts.loom:63-67`), then filled by
`inkling_router_decode` for `cap <= 16` (`hooks_experts.loom:133-134`). For `n == 1` the
8 routes become 8 one-route records (`router.loom:280-346`); for `n > 1` the routes of all
rows are grouped by expert with `tile = 8` (`router.loom:366` -> `routes.loom:7-89`:
population count `routes.loom:34-39`, exclusive-scan record offsets `routes.loom:46-53`,
route ids `routes.loom:71-87`). `gate_up`/`down` load each expert's weight units once per
record and reuse them for every live route (`gate_up.loom:140-172`, `down.loom:103-128`;
the `live == 1` fast path is `gate_up.loom:65-69`, `down.loom:61-64`). So weight traffic
scales with the number of distinct experts, not with N; only the dot products scale with N.

## 2. Is work done for rows after the first rejected draft token? — OBSERVED

Yes. The verify stage runs the whole 48-visit model over `t = llm.tokens = depth + 1` rows
(`llm.loom:61821`; the shape branches at `llm.loom:61851-61855` are all keyed on `t`), and
the head then computes predictions for `rows = min(spans*width, t)` (`llm.loom:76991-76993`,
`g_spec_rows` at `llm.loom:77011`, `g_head_select` at `llm.loom:77035`). Acceptance is
decided only afterwards in `g_spec_accept` (`llm.loom:77036`, loop `llm.loom:32702-32742`),
which writes `consumed`. Router, experts, attention, projections and head therefore all
compute rows after the first mismatch. The only per-row skip is the shortconv replay, which
is limited to accepted rows (`llm.loom:77037-77040`, replay records `llm.loom:32766-32774`,
`g_ink_sconv_replay_all` gates on `length`/`consumed` at `llm.loom:22035-22038`); the
drafter catch-up also reads only `committed` (`control.loom:4306-4314`).

Cheapest falsification: instrument `g_spec_accept` to record the first mismatch index and
compare it with `t`, or run the depth-2 preset with a drafter forced to mismatch at position
0. If verify steps/s stays at the depth-2 52.4 rather than rising toward the depth-1 70.3,
the extra rows are genuinely computed.

## 3. Per visit, is anything recomputed that does not depend on the visit? — OBSERVED (minor)

No arithmetic recomputation independent of the visit was found: the KV ring and conv state
are visit-indexed (`hooks_attn.loom:51-63`, `hooks_attn.loom:84-96`), the loop controllers
are pass-gated (`layer.loom:131-139,186-189`; `hooks_mix.loom:46-52,152-156`), and the
per-visit scalar setup (`max_splits`, `partial_bytes`, `post_total`) is plan-time because
`visit` is a command specialization.

The one concrete visit-independent per-visit work is the decode attention path: the mode-1
`attn_tile` launch is issued unconditionally (`hooks_attn.loom:130`) with grid
`[span_cap, 8, max_splits]` (`hooks_attn.loom:118-119`), and `attn_post` reserves
`span_cap * 24` merge workgroups (`attn_kv_append.loom:123-129`). Both size from
`span_cap`/`max_splits`, not from `visit`, and both early-exit for a multi-token verify
span: `dc_found = dc_active && (dc_len == 1)` (`attn_tile.loom:258-259`) and
`found = active && (len == 1)` (`attn_merge.loom:24-25`). For depth 2/3 the single
speculative span has `len > 1`, so these workgroups are idle at all 48 visits.

Cheapest falsification: in the verify shape, set the mode-1 grid to one workgroup (or skip
the launch when `cap > span_cap`) and measure verify steps/s. If it does not move, the idle
launch is negligible and this lead is dead.

## 4. Which expert kernel is chosen at N = 1, 2, 3, and is it sensible? — SUPPRESSED

Plain `inkling_experts_gate_up` + plain `inkling_experts_down` (wave32) on the R9700.
`wide = cap >= 48` is false and `decode_rows = cap <= 8` is true for 1, 2, 3
(`hooks_experts.loom:79-80`), so the WMMA pair is prefill-only (`hooks_experts.loom:138-141`).
The down variant is `down_w64` only when the tuned `down_wave` is 64
(`hooks_experts.loom:82-83,145-149`); the template default is 32 and the only 64 provider
targets `@inkling_rdna3` (`hooks_experts.loom:36-46`), while the R9700 is gfx12-generic =
`@inkling_rdna4` (`targets.loom:2-3`). The choice is sensible for N = 2, 3 because the
record's weight units are read once and the route loop covers up to 8 rows
(`down.loom:103-128`), so N = 2, 3 add dot products, not weight reads. The untested part is
only that wave64 is never selected on rdna4; the two down kernels are bit-identical
(`down_w64.loom:3`), so this does not explain the depth-2 slowdown.

## Most promising lead

Q2: the verify forward computes all `depth + 1` rows and acceptance is known only after the
head, so verify cost grows with depth by construction. It is the direct explanation for the
S1 numbers (1.34x step cost for 1.5x rows). The cheapest actionable check is Q3 (skip the
idle mode-1/merge work for multi-token verify spans), but the dominant term is Q2 itself.
