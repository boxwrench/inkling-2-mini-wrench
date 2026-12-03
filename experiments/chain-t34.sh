#!/usr/bin/env bash
cd "$(dirname "$0")/.."
# wait for T33b to finish: T33b was seen running and no T33b opencode process for 2 consecutive minutes
ok=0
while [ $ok -lt 4 ]; do
  if ! ps -eo args | grep -E '[o]pencode run.*T33b in ORDERS' >/dev/null; then ok=$((ok+1)); else ok=0; fi
  sleep 30
done
exec /home/boxwrench/.opencode/bin/opencode run -m longcat/LongCat-2.5 "Do T34 in ORDERS.md (read ORDERS.md T34, T32, AGENTS.md, docs/notes/T32-NOTES.md first). Obey the hard rules: any call outside the project folder ends the session." > benchmarks/results/loom-rt/T34-longcat.log 2>&1
