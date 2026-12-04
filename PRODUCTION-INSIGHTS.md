# Production insights

What the benchmarks say about running Inkling 2 Mini 3D Coder as a daily-driver coding agent (Loom on one R9700, pi harness, 128K context). Updated as results come in; each line points to its evidence. Everything is one run per cell unless noted, so treat "likely" as a lean, not a rule. Newest entries go in the log at the bottom.

## Ready to adopt
- **Give the model a way to look at what it makes, and make sure it works.** The biggest single gain came from fixing the environment, not the model: a working screenshot tool (`chrome-shot`, `godot-shot`) and visible error summaries. Before the fix the model could not see its own black screenshots and stopped early or flailed. (LOOM-LEDGER E056, E057; `docs/index.html` tab 2.)
- **Run the budget clock (status line) on long tasks.** A short status block at the tail of each call (percent used, minutes left, phase) made runs finish. Blender runs without it hit their cap with no video (T35, T36, T38, T45); with it they delivered. Lighthouse clock arms finished about 30% sooner. (E057, E058, E059.)
- **Tell the model how to stop.** A pi session ends only when the model replies with no tool call. "Stop when done" is not enough; say so explicitly and say that status lines come from the harness, not the user. Wording is `BUDGET_MODE=floor2`, `BUDGET_TEXT=v2`. With it every clock run stopped itself before the cap. (E061, E062.)
- **Speed numbers worth quoting:** decode about 108 tok/s median, first token 0.42 s, cached 32K prefix 0.40 s against 7.7 s cold, cold 120K prefill 40 s. In a long agent session the model is 73% to 92% of wall time; tools are small. (E013, E015, T36 speed file.)

## Adopt with a caveat
- **A floor ("do not finish before about 40% unless you have looked").** Probably helps, small effect. S2 median about 700 s against about 970 s for status-only on lighthouse, same quality, n=4 each. (E058.)
- **Reasoning effort depends on the task.** `low` is enough for plain build-and-check tasks (lighthouse). `high` looked clearly better on a taste-heavy brief (dusk pagoda, E060) but not on Blender (E059), where it spent more and looked worse. Default `low`, escalate for design-heavy work. One run each.
- **Make the model keep saves out of the way.** "Save a runnable version" led it to scatter backup HTML files (`index-runnable-1..6.html`). Consider telling it to use a `.bak` suffix or a `tmp/` folder. (E061/E062; checker now tolerates it.)

## Needs doing before relying on it
- **A default shell-command timeout** (and a short one for quick probes such as `blender -V`). One run lost 33 minutes to a hung command with the clock still running. Idea: the budget extension sets `timeout` on bash calls that omit it. Not built yet. (E059 notes.)
- **A hard stop in the last few percent** (`BUDGET_ENFORCE`) as a backstop. Built but never tested live.
- **A check that a result has its subject.** The pass/fail checker cannot see content (a scene with no cottage passed 7/7). Production use needs a look, by a person or a vision step. (E062.)

## Open questions
- **Best budget ratio.** Only one setting (30/70/90, floor 40) has real data. A small sweep is running (T49). Most useful work happened before about 55% of budget in the pagoda run; the rest was polish or spinning.
- **Long-context decode.** Decode drops from about 108 tok/s near empty to about 47 tok/s at about 63K context. Whether a split-KV or flash-attention kernel (for example `fa4-amd` ideas) would recover some of that is unmeasured; the first step is a decode-versus-context curve. Parked.
- **Production unit:** `inkling-loom-coder.service` is stopped but enabled at login. Restoring or disabling it is the owner's call.

## Log
| Date | Insight | Evidence |
|---|---|---|
| 2026-12-03 | Fix the environment first; the model could not see its own screenshots. | E056, E057 |
| 2026-12-03 | Budget clock status line makes runs finish; no-clock Blender runs never delivered. | E057-E059 |
| 2026-12-03 | A session only ends on a reply with no tool call; say so explicitly. | E060, E061, E062 |
| 2026-12-03 | High effort helps on taste-heavy briefs, not on Blender; pass counts say little about looks. | E059, E060, E062 |
| 2026-12-03 | A hung shell command burned 33 minutes; add a default timeout. | E059 notes |
| 2026-12-03 | Status lines are read as user instructions unless labelled as harness output. | E060 trace |
