#!/usr/bin/env bash
cd "$(dirname "$0")/.."
ok=0
while [ $ok -lt 4 ]; do
  if [ -f docs/notes/T29-NOTES.md ] && ! ps -eo args | grep -E '[o]pencode run.*T29b in ORDERS' >/dev/null; then ok=$((ok+1)); else ok=0; fi
  sleep 30
done
exec /home/boxwrench/.opencode/bin/opencode run -m longcat/LongCat-2.5 "Do T32 in ORDERS.md (read ORDERS.md T32 and its addendum, the 'Owner method decision' section, T28, T29, AGENTS.md, docs/notes/T29-NOTES.md, bench-suite/capability/CAPABILITY.md, bench-suite/capability/LESSONS.md first). Skip and record any refused call." > benchmarks/results/loom-rt/T32-longcat.log 2>&1
