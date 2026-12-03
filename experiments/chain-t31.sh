#!/usr/bin/env bash
cd "$(dirname "$0")/.."
while kill -0 881126 2>/dev/null; do sleep 30; done
[ -f docs/notes/T30-NOTES.md ] || { echo "docs/notes/T30-NOTES.md missing" > benchmarks/results/loom-rt/T31-chain.log; exit 1; }
exec /home/boxwrench/.opencode/bin/opencode run -m longcat/LongCat-2.5 "Do T31 in ORDERS.md (read ORDERS.md T31 and T30, AGENTS.md, docs/notes/T30-NOTES.md first). CPU-only, read-only research plus kit docs; obey exclusions." > benchmarks/results/loom-rt/T31-longcat.log 2>&1
