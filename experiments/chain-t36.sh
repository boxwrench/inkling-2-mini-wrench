#!/usr/bin/env bash
cd "$(dirname "$0")/.."
ok=0
while [ $ok -lt 4 ]; do
  if [ -f T35-NOTES.md ] && ! ps -eo args | grep -E '[o]pencode run.*T35 in ORDERS' >/dev/null; then ok=$((ok+1)); else ok=0; fi
  sleep 30
done
exec /home/boxwrench/.opencode/bin/opencode run -m longcat/LongCat-2.5 "Do T36 in ORDERS.md (read ORDERS.md T36, T32, AGENTS.md, T32-NOTES.md, T35-NOTES.md first). Obey the hard rules: any call outside the project folder ends the session." > benchmarks/results/loom-rt/T36-longcat.log 2>&1
