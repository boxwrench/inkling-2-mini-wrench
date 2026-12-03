#!/usr/bin/env bash
cd "$(dirname "$0")/.."
while kill -0 825274 2>/dev/null; do sleep 30; done
[ -f docs/notes/T28-NOTES.md ] || { echo "docs/notes/T28-NOTES.md missing, T29 not started" > benchmarks/results/loom-rt/T29-chain.log; exit 1; }
exec /home/boxwrench/.opencode/bin/opencode run -m longcat/LongCat-2.5 "Do T29 in ORDERS.md (read ORDERS.md T29 and T28, AGENTS.md, docs/notes/T28-NOTES.md first). Follow the rules exactly." > benchmarks/results/loom-rt/T29-longcat.log 2>&1
