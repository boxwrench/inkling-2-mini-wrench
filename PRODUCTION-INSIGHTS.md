# Production insights

What the benchmarks say about running Inkling 2 Mini 3D Coder as a daily-driver coding agent (Loom on one R9700, pi harness, 128K context). Updated as results come in; each line points to its evidence. Everything is one run per cell unless noted, so treat "likely" as a lean, not a rule. Newest entries go in the log at the bottom.

## Ready to adopt
- **Give the model a way to look at what it makes, and make sure it works.** The biggest single gain came from fixing the environment, not the model: a working screenshot tool (`chrome-shot`, `godot-shot`) and visible error summaries. Before the fix the model could not see its own black screenshots and stopped early or flailed. (LOOM-LEDGER E056, E057; `docs/index.html` tab 2.)
- **Run the budget clock (status line) on long tasks.** A short status block at the tail of each call (percent used, minutes left, phase) made runs finish. Blender runs without it hit their cap with no video (T35, T36, T38, T45); with it they delivered. Lighthouse clock arms finished about 30% sooner. (E057, E058, E059.)
- **Tell the model how to stop.** A pi session ends only when the model replies with no tool call. "Stop when done" is not enough; say so explicitly and say that status lines come from the harness, not the user. The working change was `BUDGET_MODE=floor2`: end-of-run lines in the status block ("To finish: ... reply with no tool call", "Stop now: ..."). With it every clock run stopped itself before the cap. Caveat: those runs also had the older v1 instruction text, not the longer how-to-finish paragraph we meant to add, so the exact cause is not isolated. (E061-E063.)
- **Speed numbers worth quoting:** decode about 108 tok/s median, first token 0.42 s, cached 32K prefix 0.40 s against 7.7 s cold, cold 120K prefill 40 s. In a long agent session the model is 73% to 92% of wall time; tools are small. (E013, E015, T36 speed file.)

## Adopt with a caveat
- **Qwen decode stays near 64 to 75 tok/s to 120K while Inkling falls from 115 to 46.5 tok/s (same-method depth curve, one R9700 each, 128K context, one pass per depth, n=1).** Lines cross near 38K; Qwen about 37% faster at 120K. Different model, runtime and quantisation (Loom hand-tuned vs llama.cpp-Vulkan Q4_K_M), so this is runtime plus model together, treat as a lean. (E064; the Qwen repo, results/speed.md — https://github.com/boxwrench/qwen4-35b-a3b-wrench.)
- **Inkling cold prefill is about 1.6 to 2.1 times faster at every depth (42 s vs 69 s at 120K, same curve, n=1).** Prompt caching reduces how often prefill matters. (E064; the Qwen repo, results/speed.md.)
- **Qwen low runs all stopped by themselves under the same S4r clock text and by eye produced scenes closer to the briefs than the Inkling same-brief runs (one run each, different model, runtime and quantisation, so a signal not a ranking).** Checker scores alone say little (8/8 lighthouse, 7/7 others). (E065; the Qwen repo, results/runs-low.md, the Qwen repo, results/byeye.md.)
- **A floor ("do not finish before about 40% unless you have looked").** Probably helps, small effect. S2 median about 700 s against about 970 s for status-only on lighthouse, same quality, n=4 each. (E058.)
- **Reasoning effort depends on the task.** `low` is enough for plain build-and-check tasks (lighthouse). `high` looked clearly better on a taste-heavy brief (dusk pagoda, E060) but not on Blender (E059), where it spent more and looked worse. Default `low`, escalate for design-heavy work. One run each.
- **Make the model keep saves out of the way.** "Save a runnable version" led it to scatter backup HTML files (`index-runnable-1..6.html`). Consider telling it to use a `.bak` suffix or a `tmp/` folder. (E061/E062; checker now tolerates it.)

## Needs doing before relying on it
- **Treat a reply with no text and no tool call as "keep going".** A reply that is only reasoning (or empty) ends a pi session. Seen 3 times in about 3,000 turns, twice at the very first turn of one brief. In a real agent this looks like it quit for no reason. Needs a retry or nudge in the harness, and a look at whether Loom is dropping the tool call after the reasoning block. (E059 notes, E063.)
- **Do not trust the model's own looking.** One run viewed its output 17 times and shipped a washed-out pink pattern with no scene; the pass count was 7/7. (E063.)
- **A default shell-command timeout** (and a short one for quick probes such as `blender -V`). One run lost 33 minutes to a hung command with the clock still running. Idea: the budget extension sets `timeout` on bash calls that omit it. Not built yet. (E059 notes.)
- **A hard stop in the last few percent** (`BUDGET_ENFORCE`) as a backstop. Built but never tested live.
- **A check that a result has its subject.** The pass/fail checker cannot see content (a scene with no cottage passed 7/7). Production use needs a look, by a person or a vision step. (E062.)

## Open questions
- **Best budget ratio.** A small sweep (T49) leans against a very low floor (25% stopped at 31% with defects) and shows no benefit from a more generous floor beyond what 40% gave, but with one run each and a broken-looking result at 40%, nothing is settled. Most useful work happened before about 55% of budget in the pagoda run; the rest was polish or spinning.
- **Long-context decode.** Decode drops from about 108 tok/s near empty to about 47 tok/s at about 63K context. Whether a split-KV or flash-attention kernel (for example `fa4-amd` ideas) would recover some of that is unmeasured; the first step is a decode-versus-context curve. Parked.
- **Production unit:** `inkling-loom-coder.service` is stopped but enabled at login. Restoring or disabling it is the owner's call.
- **Qwen follow-ups (all unmeasured, n=0):** a HIP/ROCm build might narrow the cold-prefill gap; MTP speculative decoding (head downloaded, `Q4_MTP=1` untested) might change decode; a Loom port would need new work for Gated DeltaNet, sparse-attention indexer, n-gram embeddings and hyper-connection residuals. (E064; the Qwen repo, results/setup-log.md, the Qwen repo, FACTS.md.)

## Log
| Date | Insight | Evidence |
|---|---|---|
| 2026-12-03 | Fix the environment first; the model could not see its own screenshots. | E056, E057 |
| 2026-12-03 | Budget clock status line makes runs finish; no-clock Blender runs never delivered. | E057-E059 |
| 2026-12-03 | A session only ends on a reply with no tool call; say so explicitly. | E060, E061, E062 |
| 2026-12-03 | High effort helps on taste-heavy briefs, not on Blender; pass counts say little about looks. | E059, E060, E062 |
| 2026-12-03 | A hung shell command burned 33 minutes; add a default timeout. | E059 notes |
| 2026-12-03 | Status lines are read as user instructions unless labelled as harness output. | E060 trace |
| 2026-12-03 | A launcher name slip (v2 vs floor2) silently fell back to old text in T47-T49; unknown settings now warn. Always check the AGENTS.md a run actually received. | E063 |
| 2026-12-03 | Replies with no tool call after reasoning end sessions (3 times); passing the checker is not the same as a good picture. | E063 |
| 2026-12-03/04 | Qwen decode stays near 64 to 75 tok/s to 120K while Inkling falls 115 to 46.5 tok/s; lines cross near 38K (one pass per depth, n=1, different model/runtime/quant). | E064, the Qwen repo, results/speed.md |
| 2026-12-03/04 | Inkling cold prefill about 1.6 to 2.1 times faster than Qwen (42 s vs 69 s at 120K, same curve, n=1). | E064, the Qwen repo, results/speed.md |
| 2026-12-03/04 | Qwen low runs stopped by themselves under same S4r clock text and looked closer to briefs by eye (one run each, different model/runtime/quant). | E065, the Qwen repo, results/runs-low.md, the Qwen repo, results/byeye.md |
