#!/usr/bin/env bash
# T27d: pi + stacked Coder, lighthouse at high with a 2700 s cap (T27c high hit the 900 s cap). GPU 1 bench only.
set -u
cd "$(dirname "$0")/.."
DEV=amdgpu://id/000000e200000081013dbf7dd7035513; L=benchmarks/results/loom-rt/T27b/logs
rm -f $L/t27d.done
systemctl --user stop inkling-loom-bench 2>/dev/null; sleep 8
systemd-run --user --unit=inkling-loom-bench --working-directory="$PWD" \
  --setenv=INKLING_LOOM_DEVICE=$DEV --setenv=INKLING_LOOM_CONTEXT=128k-sampler-pi \
  --setenv=INKLING_LOOM_PRESET=chat --setenv=INKLING_LOOM_MEMORY=30gib --setenv=INKLING_LOOM_PORT=18495 \
  bash experiments/run-loom-coder.sh > $L/systemd-run-stacked-t27d.txt 2>&1
for i in $(seq 1 60); do curl -sf -m2 http://127.0.0.1:18495/v1/models >/dev/null && break; sleep 5; done
env MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local LABEL=t27d-pi-high-2700 ARMS=lighthouse THINKING=high \
  GUIDE=1 GUIDE_DIR=guidance_3d CAP=2700 MODEL_URL=http://127.0.0.1:18495/v1 \
  ISO_BASE=$PWD/benchmarks/results/loom-rt/T27b/pi-iso OUT=$PWD/bench-runs/capability/t27d-pi-high-2700 \
  bash bench-suite-local/run_pi.sh > $L/t27d-high.log 2>&1
curl -s -m5 http://127.0.0.1:18495/metrics > $L/t27d-high-metrics.txt
systemctl --user stop inkling-loom-bench
echo done > $L/t27d.done
