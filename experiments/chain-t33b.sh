#!/usr/bin/env bash
cd "$(dirname "$0")/.."
# wait for T32 to finish: notes exist and no T32/T29/T31b/T33a opencode process for 2 consecutive minutes
ok=0
while [ $ok -lt 4 ]; do
  if [ -f docs/notes/T32-NOTES.md ] && [ -f docs/notes/T33-NOTES.md ] && ! ps -eo args | grep -E '[o]pencode run.*(T29|T32|T33a) in ORDERS' >/dev/null; then ok=$((ok+1)); else ok=0; fi
  sleep 30
done
exec /home/boxwrench/.opencode/bin/opencode run -m longcat/LongCat-2.5 "Do T33b in ORDERS.md (read ORDERS.md T33, T32, AGENTS.md, docs/notes/T33-NOTES.md, docs/notes/T32-NOTES.md first). Skip and record any refused call." > benchmarks/results/loom-rt/T33b-longcat.log 2>&1
