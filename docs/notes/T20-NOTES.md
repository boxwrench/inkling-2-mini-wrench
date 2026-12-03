# T20 — LastLoop KV feasibility in Loom

Read-only, CPU only. No `.loom` file edited, no ledger entry, no service touched.

## Files read

- Served program: `experiments/build/loom-coder/program-rdna4/llm.loom` (generated, 86,264 lines) and the
  storage it links to, `experiments/sources/loom-mainline-vision/program/storage.loom` (the card's `program`
  symlink resolves there).
- Hand-written reference runtime: `runtime/loom-r9700/program/{config,storage,prepare}.loom`,
  `dispatch/{visit,model,hooks_attn}.loom`, `kernel/attn/{attn_kv_append,attn_tile,attn_merge,attn_conv_commit}.loom`.
- Configs: `runtime/loom-r9700/llm_config.json`, `experiments/sources/loom-mainline-vision/llm_config.json`,
  `experiments/assets/loom-base/model/llm_config.json`.
- int8-KV variant: `experiments/sources/loom-r9700/package/program/{llm,storage}.loom`,
  `experiments/sources/loom-r9700/tools/kv8_patch.py`.
- `ROOFLINE.md`, `runtime/loom-r9700/PORTING.md`.

## 0. The loop, the 8 global visits, and what the config fields mean

24 physical layers; layers 6..17 run 3 passes, so one token makes 48 layer visits. The global layers are the
complement of `sliding_layers` (physical 5, 11, 17, 23). Expanded by the loop, 5 and 23 run once and 11 and 17
run three times, giving the 8 global visits.

- `runtime/loom-r9700/llm_config.json:130-146` — `kv_layers: 8`, `loop {start:6, end:18, count:3, visits:48,
  global_visits:[5,11,17,23,29,35,41,47]}`.
- `runtime/loom-r9700/program/dispatch/visit.loom:4-10` (`layer % 6 == 5` = global), `:13-20` (loop body),
  `:35-49` (visit index: pass 0 -> `layer`; pass p>0 -> `24 + 12*(p-1) + (layer-6)`).
- `runtime/loom-r9700/program/dispatch/model.loom:114-125` — the unrolled schedule (0..5, 3x 6..17, 18..23).
- `runtime/loom-r9700/program/config.loom:29,31` — `global_visits = 8`, `local_visits = 40`.
- Generated program: `llm.loom:53067-68730` step comments; global steps are 5, 11, 17, 23, 29, 35, 41, 47
  (step 23 = blk.11 pass 1, step 29 = blk.17 pass 1, step 35 = blk.11 pass 2, step 41 = blk.17 pass 2,
  step 47 = blk.23). The `fslot` constants at `llm.loom:54556, 56174, 57787, 60149, 62518, 64903, 67274, 68903`.
- Mainline/base config: `llm_config.json:6` (`layers: 48`), `:22-43` (`sliding_layers`),
  `:157-171` (`inkling2 {n_phys:24, core_start:6, core_end:18, n_passes:3}`).

`kv_layers` / `global_visits`: the programs do not read `llm_config.json` for the math
(`runtime/loom-r9700/PORTING.md:24`). `global_visits` is the runtime config's explicit list of the 8 global
visit indices. `kv_layers` is a build fact whose value differs by config style: 8 in the runtime config (the 8
global visits) and 48 in the mainline/base config (the 48 visits). It is not the plane count and not read by the
programs; the authoritative mapping is `loop.global_visits` / the generated `fslot` map.

## 1. How many distinct global KV caches exist, and bytes per token

**8 distinct global KV caches, one per global visit. Each is 4096 bytes per token (K + V, f16: 8 KV heads x
128 x 2 B x 2). Total 32,768 bytes per token.**

- Generated program: `storage.loom:1` ("16 planes (K and V per attention layer) of pool x 2048 bytes");
  `:51-54` (`kv_position_bytes = 2048`, `plane_count = 16`, `plane_bytes = pool*2048`,
  `pool_bytes = plane_bytes*16`). 16 planes = 8 visits x 2 (K,V). `pool` is the context capacity in
  positions: `llm.loom:52837` (`@llm.pool`), `:52843`, `:52870` (`blocks = context/16`), and
  `g_kv_offset` at `llm.loom:10-35` (`plane_slot = plane*pool + slot`, `bytes = plane_slot*2048`,
  `slot = physical*16 + pos%16`, `physical = map[pos/16]`).
- Visit -> plane: `fslot_5=0, fslot_11=1, fslot_17=2, fslot_23=3, fslot_29=4, fslot_35=5, fslot_41=6,
  fslot_47=7`; `k_plane = 2*fslot`, `v_plane = 2*fslot+1` (`llm.loom:23354-23358`, `23472-23474`,
  `21859-21863`, `86045-86049`).
- Hand-written runtime: `storage.loom:31-34` (`kv_token_bytes = 32768`, `planes = 8`,
  `plane_token_bytes = 4096`), `:49-50` (`pool_bytes = pool*32768`), `:123-128` (geometry);
  `hooks_attn.loom:51-59` (`gv = visit/6`, `kv_origin = gv*pool*4096`). `PORTING.md:72`: "8 planes ... 4096
  bytes per token per plane ... 32 KiB per token".
- Config note: `runtime/loom-r9700/llm_config.json:154,157` (`kv_bytes_per_position: 39400`; "the global KV
  alone is 32768 bytes per position").
- int8 variant (for reference): `experiments/sources/loom-r9700/package/program/storage.loom:1,51-54,191`
  (16 planes x 1088 B = 17,408 B/token), produced by `tools/kv8_patch.py:13,122,161-165`.

The rest of the KV is not global: 40 local visits use a 1024-token ring each (4 MiB x 40 = 160 MiB fixed;
`config.loom:35,41`; `PORTING.md:73`), and 48 conv states (`config.loom:35,43`). `ROOFLINE.md:9` prices the
global KV at 0.23 / 1.24 / 2.32 / 4.10 GB at 2K / 32K / 64K / 120K.

## 2. What has to change to make the looped passes share a slot

The orders' phrase "share one cache slot" has two readings; the byte arithmetic differs.

- **(A) Per looped layer** (this is the reading that matches "halves global KV bytes"): block 11's three passes
  share one slot and block 17's three passes share one slot. Distinct global slots: blk5, blk11, blk17, blk23
  = 4 (was 8). Storage 8 -> 4 planes = **half**.
- **(B) All six looped visits in one slot**: distinct slots = blk5, shared, blk23 = 3. Storage 8 -> 3 planes
  = 37.5% (a 62.5% cut).

Changes, for (A):

- Generated program: remap the `fslot` constants — `fslot_11 = fslot_23 = fslot_35 = 1`,
  `fslot_17 = fslot_29 = fslot_41 = 2`, keep `fslot_5 = 0`, renumber `fslot_47` from 7 to 3. (For (B):
  `fslot_11/17/23/29/35/41 = 1`, `fslot_5 = 0`, `fslot_47 = 2`.)
- Allocation: `storage.loom:52` `plane_count` 16 -> 8 (A) or 6 (B); `:53-54` `plane_bytes`/`pool_bytes` follow;
  the geometry words at `:189-190` follow. The card's `context_capacity` and `pool` do not change.
- `g_kv_offset` (`llm.loom:10-35`) needs no change, and the per-row block map (`storage.loom:63-66,169-172`)
  is shared by all planes, so it needs no change.
- Hand-written runtime: `hooks_attn.loom:51-59` map `gv = visit/6` to the shared ordinal; `storage.loom:31-34,
  49-50, 123-128` (`planes`, `kv_token_bytes`, `plane_token_bytes`). Kernels unchanged.
- The generated `llm.loom` is produced by `gen_llm.py` from `cfg.json`; that generator is not in this tree. The
  durable route is a generator/schedule change plus the `storage.loom` plane count, or a post-generation patch
  in the style of `experiments/sources/loom-r9700/tools/patch_sampler.py`.

**Important:** this is a *storage* change, not a per-token read-bandwidth change. Every global visit still reads
the full plane during its attention (`llm.loom:23442-23453`: for a global visit `w_low = 0`,
`n_keys = pos+1`; runtime `attn_tile.loom:10-12` "Keys below the span position come from the cache"). With a
shared slot the six looped visits read the same slot six times, so the total plane-reads per token stays 8
(was 8). Only the resident bytes drop: at 120K, (A) frees ~2.05 GB and (B) ~2.56 GB. The decode-speed win is
therefore limited to L2 reuse of the shared slot at short context; it is not a KV-bandwidth lever.

## 3. Kernels, strides and indices involved; schedule vs card vs kernel

- Write: `g_ink_sconv1_dyn_kv_prep_store` (`llm.loom:21821`; plane at `:21859-21863`),
  `g_ink_kv_prep_store` (`:23319`; `:23354-23358`), `g_ink_kv_prep_store_lv` (`:86004`; `:86045-86049`).
  Runtime: `attn_kv_append.loom:47-54` (global page lookup), `:66-92` (K and V store).
- Read: `g_ink_attn_split` (`:23390`; plane `:23472-23474`; loads `:23499-23514`),
  `g_ink_attention_flash2_ts2` (`:24669`; plane `:24785`), `g16_ink_attn_split_listed` (`:31096`; plane
  `:31176`). Runtime: `attn_tile.loom:407` (`slot_ring = slot + kv_origin`), `:418` (`head_off = kvh*32768`),
  `:422-437` (global page read, `v_off = k_off + 16384`).
- Merge: `g_ink_attn_combine` (`:23586`) and `g16_ink_attn_combine_listed` (`:31236`); runtime
  `attn_merge.loom:5-93`. These combine split partials and apply sink/gate; they do not read KV. The KV read is
  in the tile/split kernels.
- Strides/indices: `position_bytes = 2048` (K or V per position per plane), `plane_stride = pool*2048`,
  `plane = 2*fslot + kind`, `slot = physical*16 + (pos%16)`, `physical = map[pos/16]`, `page = pos/16`,
  `blocks = context/16`. Runtime: `kv_origin = (visit/6)*pool*4096`, page = 262,144 B (64 tokens), local ring
  = 16 pages per local visit.
- **Verdict:** a schedule/card edit (the visit -> plane map plus the plane count/allocation), not a kernel edit.
  The kernels already take the plane/slot as a launch argument. The one caveat is that the served `llm.loom` is
  machine-generated, so the schedule edit belongs in the generator or in a patch script, and the plane count
  must be changed in `storage.loom` to realise the saving.

## 4. What the change does to attention, and how to measure the damage

Within one token step the passes run in order and each writes before it attends (generated:
`llm.loom:54562` store, `:54575` attention; runtime: `hooks_attn.loom` prep -> tile -> post, with the current
token's own K/V supplied from the activation buffers at `attn_tile.loom:10-12,63-70`). With a shared slot:

- pass 0 writes the current token's pass-0 K/V, then attends over positions < p, which still hold the previous
  token's last-pass (pass-2) K/V;
- pass 1 overwrites with pass-1 K/V, then attends over the previous token's pass-2 K/V plus the current token's
  pass-1 K/V;
- pass 2 overwrites with pass-2 K/V, then attends over the previous token's pass-2 K/V plus the current token's
  pass-2 K/V.

So for the current token's earlier passes the history is the **previous token's last-pass KV** — a pass-mismatched
approximation. The self-position is always correct. For a prefill chunk, positions before the chunk are the
previous chunk's last-pass KV; positions inside the chunk are the current pass.

Measurement plan:

1. Greedy divergence on a fixed prompt set (the `compare.py` golden set, or the 23-prompt set referenced at
   `PORTING.md:70-73`), token-by-token and top-5 logprobs against the unpatched build; report the first
   divergent token and whether it is a near-tie.
2. The long-context needle (T1 step 4): a fact planted near the start of a ~120K prompt, asked at the end.
3. The benchmark arms: `lighthouse` (checker 8/8) and `bl_t1` (23/24 at low), plus `bl_fix` if it runs.
4. Speed/VRAM at 32K and 120K: decode tok/s, peak and free VRAM. Expect no KV-bandwidth win (reads unchanged);
   the win is capacity.

## 5. Effort and risk

- Effort: 3-6 h for the generated path (remap `fslot`, change `plane_count`, new card, boot, greedy exactness,
  speed/VRAM, quality gates). The hand-written runtime path is 2-3 h but is not the served program. The generator
  is not in the tree, so a post-generation patch is the realistic route.
- Risk: medium-high. Layers 11 and 17 are the core recurrence; the approximation could compound over three
  passes and hurt long-context and agent quality. The `fslot` remap must cover all 48 steps consistently and
  `plane_count` must match, or the arena is under-allocated (corruption) or over-allocated. The `pool`/page-map
  arithmetic is shared, so the edit itself is small; the quality bar is the risk.
- The TensorFold `--last-loop-kv` implementation is not in this tree (only a credit at
  `experiments/sources/omlx-v0.8.4/README.md:504`); the "keeps only the last pass's KV" description is from the
  orders. "Halves" matches interpretation (A), not (B).

## Most promising lead

The capacity lever is real — half the global KV at 120K is ~2.05 GB — but it is **not** a decode-bandwidth
lever: the shared slot is still read once per pass, so per-token KV reads are unchanged. The decision should be
driven by the quality gates (greedy divergence, the 120K needle, `lighthouse`/`bl_t1`), not by a speed
expectation. If the owner wants the capacity, interpretation (A) (per-layer sharing, 8 -> 4 planes) is the one
that matches the TensorFold "halves" claim.
