# Loom runtime spec — Inkling 2 Mini 3D Coder

Dispatchable work spec. Loom only; LoopCD, Radiance and Paiton are dropped. Goal: a better real-session runtime for the Coder on one R9700, using the fewest measurements that support a decision.

## Operating rules for the work agent

- **YAGNI.** Run the smallest test that answers each question. No sweeps beyond those listed. No new tooling if `benchmarks/compare.py`, `benchmarks/quality.py`, Loom's own counters or a 20-line script will do. Do not build anything until a gate says to.
- **Equivalence bar.** Loom's own greedy output is the reference. A change is either token-identical (greedy, drafting off and on) or it goes to the owner as a question. Model quality, quant choice and retraining are out of scope.
- **Negative results count.** Record `CORRECT_NO_GAIN`, `KILLED` and `SUPPRESSED` with the same care as wins, then stop that lead.
- **Do not disturb anything running.** Check `systemctl --user is-active inkling-3d-coder.service inkling-loom-coder.service` and `rocm-smi --showmemuse`. Pick an explicit free card via `experiments/assets/loom-base/venv/bin/amdf-info --format=json`, set `INKLING_LOOM_DEVICE`, and use a separate port. Stop only processes you started.
- **One ledger.** Append every run to `LOOM-LEDGER.md` (create it on the first run) as: `E### | date | question | config | result | verdict`. Raw outputs go in `benchmarks/results/loom-rt/`. Never claim a number without the file that holds it.
- **Fixed workload** (every run, so results compare): `experiments/run-loom-coder.sh` with `INKLING_LOOM_CONTEXT=32k`, preset `chat` (DSpark) or `chat-no-draft`, sampling temp 1.0 / top-p 0.95 / top-k 20 for quality runs and temp 0 for parity runs, prompts from `benchmarks/quality/cases.json` (`cargo-pad`, `gantry-reference`, `save-scene`) and the `compare.py` 1,930-in / 256-out shape. Median of 3 for any speed figure.

## Check-in triggers (the only times to stop and ask)

Stop and report with the evidence file when:

1. **G1 fails** (Loom scenes worse than Q4_K_M) — the cutover decision belongs to the owner.
2. **S1 shows acceptance is the lever** (or is not) — this chooses between S4a, S4b and stopping.
3. **S2 shows more than 60% of real-session prefill is repeated prefix** and Loom does not reuse it — a runtime change would be needed in someone else's engine.
4. **S3 finds a candidate DEC lead** with a plausible mechanism — before any kernel or schedule edit.
5. Any step would need more than ~2 hours of GPU time, a large download, or editing files outside this folder.

Otherwise proceed to the next step without asking. At the end, deliver one summary (below).

## Steps

### S0. Gate G1: is Loom good enough to be the daily driver?

Question: do the Loom NVFP4 scenes match Q4_K_M on the three cases?

- Reuse existing results first: `benchmarks/results/loom-coder-dspark-final-quality/report.json`, `.../coder-current-no-thinking/report.json`, `.../loom-coder-vision-16k/`. Reuse them only if both sides used the same sampling and output cap; otherwise run `benchmarks/quality.py` once per side (3 cases each) at the same settings.
- Score against `benchmarks/quality/cases.json` as pass/fail per checklist item, and view the rendered HTML (headless Chrome, as before) for the gantry case.
- **Pass:** Loom fails no checklist item that Q4_K_M passes, and the tool call is valid. **Fail or mixed:** check in (trigger 1).
- No perplexity run unless the scenes differ.

### S1. Decode per committed token: is drafter acceptance the lever?

Question: how much of the gap between Loom's no-draft (90.6) and DSpark (109 at depth 1; base Inkling gets 122 at depth 3) is acceptance?

- Presets: `chat-no-draft` and DSpark at depth 1, 2, 3 (change depth only; check `build/loom-coder/model-rdna4-markers.json` for the knob).
- Prompts: one code prompt (the `cargo-pad` scene, 256 generated tokens), one prose prompt, one 32K-deep continuation. Greedy, 1 run each plus the existing 3-run median for the winner only.
- Record per depth: decode tok/s, accepted/proposed drafts (loom-serve's drafted-token counters, as `perf.py` does), verify steps/s, and tokens committed per step.
- Check parity: greedy text identical across depths for the code prompt.
- **Decision rule:** acceptance on code below ~50% at depth 2 means drafter quality is the limit, so go to S4a. Acceptance above that with a steep verify-cost increase per depth means the limit is verify cost: pick the best depth and skip S4a. Depth chosen = highest tok/s with identical greedy text.
- Output: the chosen depth, applied to the launcher default.

### S2. Prefix reuse: how much of a real session is repeated prefill?

Question: is DSH resending most of the prompt each turn, and does Loom reuse it?

- **Offline, no GPU:** take 3–5 recent DSH sessions for this project (`~/.dsh/sessions/`, zstd logs; `/ai/github/Maya-data/agent-tools` has decoders if needed). For each turn compute `shared_prefix_tokens / prompt_tokens` against the previous turn. Report the mean and the share of total prompt tokens that are repeats.
- **One GPU check, only if the repeat share is above 60%:** send the same 20K-token prompt twice, then the same prompt plus a 200-token tail, and compare time to first token. If TTFT drops sharply on the repeat, Loom already caches. If not, it does not.
- **Outcome:** below 60% repeated, stop (`SUPPRESSED`). Above 60% and not cached, check in (trigger 3) with the measured seconds saved per turn.

### S3. Read the Loom schedule for DEC leads (read-only, no GPU)

Question: does the Loom dispatch do work that cannot affect the result?

- Read `runtime/loom-r9700/program/dispatch/hooks_experts.loom` (169 lines), `visit.loom` (49), `layer.loom` (212) and `hooks_attn.loom` (134). Skim the rest only if one of these points there.
- Answer three yes/no questions with line references:
  1. After route IDs exist, is any loop over all experts rather than the selected set (L006)?
  2. In verification, is work for draft positions after the first mismatch still executed (L010)?
  3. Across the two visits of each looped layer, is anything recomputed that does not depend on the visit (retained-state lead)?
- Record each as `OBSERVED` with the cheapest falsification, or `SUPPRESSED` with the reason. Do **not** edit the schedule. Any `OBSERVED` lead goes to the owner (trigger 4) before further work.

### S4. Conditional work — run only if the gate says so

- **S4a. Drafter acceptance (only if S1 says acceptance is the lever).** Do not fine-tune. First try a prompt-lookup draft (match the last 3 tokens against earlier context, as in the gufo notes in `~/e450-spec-stack/` on nimo) in front of DSpark, and measure acceptance on the S1 code prompt. Keep it only if tokens/step rises with identical greedy text. If Loom does not expose a hook for this, record that and check in.
- **S4b. Two instances.** Only if a concurrency need is stated by the owner: start a second Loom on the other card and port and measure 2-stream aggregate decode with `c4_steady.py`-style load. Otherwise skip.

### S5. Cutover housekeeping (after G1 passes; mechanical)

- Make `inkling-loom-coder.service` the permanent unit with `INKLING_LOOM_DEVICE` pinned and the S1 depth. Point `dsh-inkling.yml` and `open-dsh.sh` at port 8094 and model `inkling-2-mini-3d-coder-loom`, merging in `experiments/dsh-loom.yml`.
- Leave `inkling-3d-coder.service` disabled with its GGUF as the fallback.
- Run one DSH session end to end: an image prompt and a tool call.
- Do not delete the LoopCD sources, BF16 shards or any large asset without the owner's approval. List them with sizes as the cleanup proposal (about 53 GB of BF16 and about 0.5 GB of LoopCD and worker sources).

## Explicitly not in scope

LoopCD; Radiance; Paiton; drafter retraining; new quants; MoE kernel rewrites; long-context attention or KV-format work. Revisit only if S1 or S3 produces evidence for them.

## Final deliverable

One short report appended to `LOOM-LEDGER.md` with:

- G1 verdict (pass/fail, with the checklist table).
- Chosen DSpark depth and its tok/s against the 109 baseline.
- The measured repeated-prefix share and whether Loom reuses it.
- S3's three answers.
- Whether S4 ran and what it showed.
- A list of what was cut, and what the owner should decide next.
