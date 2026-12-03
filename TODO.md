# TODO and check-backs

Updated 2026-12-01. Items are ordered by when they matter. Evidence for anything marked done is in `LOOM-LEDGER.md`.

## Check back later
- **LoopCD-Logits (`--loopcd-logits 0.5`, `--loopcd-skip-thinking`), around 2026-12-08.** Claimed: about 23% fewer tokens and about 22% less GPU time per solved problem on LiveCodeBench hard, no accuracy drop. Not found in `Maxrio9/inkling-2-mini-exl3-recipes` or `Maxrio9/TensorFold` (branch `inkling2-mini`) as of 2026-12-01 (latest commits 2026-11-30; the only LoopCD commit is the 11-28 removal of `--loopcd-hidden`, "no benefit"). Re-check both repos' commits and branches for `loopcd-logits`, find the original post, and note it is NVIDIA/TensorFold only. Only worth porting if code is public, the numbers are reproducible on a workload like ours, and the cost per step is small (our earlier adaptive LoopCD cost was 19.9 vs 48.8 tok/s).
- Nimo's `ernie-v3-download` is stopped with partials intact. Resume: `systemd-run --user --unit=ernie-v3-download bash ~/models/get_v3.sh` (on Nimo).

## Speed levers, queued (see ORDERS.md T17-T20 and BENCH-PLAN.md)
1. **Stop the runaway/retry waste:** T17 cleared the sampler patch and could not reproduce the runaway; the retries all ended at about 300 s (T22 tests that ceiling and finds the config key; production `dsh-inkling.yml` has no timeout settings yet).
2. **Prefill chunk size** (T18, config only, PARKED): `prefill_capacity` 2048 to 4096 or more; cold 120K prefill is 40 s, but 95-97% of prompt tokens are cached in real runs.
3. **Attribute decode time per step at 8K/20K/40K, then one change worth at least 5%** (T21, supersedes T19). Real DSH steps run at 12-40K context with 95-97% of prompt tokens cached, so everyday-depth costs matter more than 120K ones.
4. **LastLoop KV** (T20 read-only done): a **capacity** lever, not a decode-speed lever. The shared slot is still read once per pass, so per-token KV reads are unchanged (my earlier +14% at 120K was wrong). Per-layer sharing (8 to 4 planes) frees about 2 GB of VRAM at 120K. Effort 3-6 h on the generated program (remap `fslot`, `plane_count`, new card), risk medium-high (layers 11 and 17 are the recurrence; quality gates needed). Queue only if 120K context or more concurrent streams becomes a real need.
5. **Guidance (owner's Ernie notes):** `harness-workspace/AGENTS.md` (3D version of guidance_v3: short steps, do not draft files twice in reasoning, deliver first, one render check) is in place for DSH Web; T26 (after T16) tests it on `bl_fix` and `lighthouse`. Delete the file to turn it off.
6. **Tokens per task:** reasoning level (done at `low`), Paiton comparison (T16), then the pi adapter.
6. Parked: long-context attention kernel (after T19), fp8 KV, lower-bit attention weights, drafter work, Q8, short-context kernel tuning.

## Owner to-dos
- Try an image upload in DSH Web (`./open-dsh.sh`); tool calls already pass headless.
- Decide whether to keep `ccore-bf16` (50 GB, rebuildable) after the pi and stacked-adapter questions are settled (`CLEANUP-PROPOSAL.md`).
- `~/.pi` access from helper agents is still unverified as blocked; keep tasks off it.
