# Notes (running)

Add one dated entry per run or finding. Keep entries short. Name the evidence file for each claim.

Entry format:

Date: YYYY-MM-DD
Run: (task, harness, effort, or speed check)
What was run: (command or script name; caps and budget-clock settings if a task)
Result: (checker count, wall time, stopped at)
Screenshots: (how many viewed, and by whom)
Faults: (any, or none)
File: (path under qwen4/results/ or other project-relative path)

## Entries

Date: 2026-12-03
Run: docs only, no server or bench runs
What was run: wrote README.md, PLAN.md, RESULTS-TEMPLATE.md and this file from qwen4/FACTS.md, PRODUCTION-INSIGHTS.md, HANDOFF.md, LOOM-LEDGER.md (last 15 rows) and experiments/run-t49-ratio.sh
Result: no Qwen speed or task numbers yet; Inkling reference numbers are read values from qwen4/FACTS.md
Screenshots: none viewed
Faults: none
File: qwen4/RESULTS-TEMPLATE.md

## Insights for production

Write entries here so they can be copied into PRODUCTION-INSIGHTS.md at the repo root. Each entry needs the evidence file name. The owner does the copying.

Entry format for copying:

- **(One plain line: what the result says.)** One or two sentences of evidence with file names. Note that each cell is one run unless stated otherwise.

Date: YYYY-MM-DD
Insight: (the one line above)
Evidence: (project-relative file names, for example qwen4/results/...)
Run: (task, harness, effort, caps)
