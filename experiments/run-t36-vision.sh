#!/usr/bin/env bash
# T36 (trimmed by owner): pi 1.7.0 + merged adapter, low, 32K out, vision on, metrics captured.
# Arms 1 and 2 only: voxel_vision, then lighthouse. Bench Loom must already be up on 18495.
set -u
cd "$(dirname "$0")/.."
L=benchmarks/results/loom-rt/T36/logs; rm -f $L/t36.done
for pair in "voxel_vision:t36-voxel_vision-low-vision" "lighthouse:t36-lighthouse-low-vision"; do
  arm=${pair%%:*}; label=${pair#*:}
  env MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local LABEL=$label ARMS=$arm THINKING=low \
    GUIDE=1 GUIDE_DIR=guidance_3d CAP=1200 MODEL_URL=http://127.0.0.1:18495/v1 \
    PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi PI_AGENT_DIR=$PWD/benchmarks/results/loom-rt/T36/pi-agent PI_EXT=$PWD/bench-suite-local/pi/ext/keep-last-images.ts \
    ISO_BASE=$PWD/benchmarks/results/loom-rt/T36/pi-iso OUT=$PWD/bench-runs/capability/$label \
    bash bench-suite-local/run_pi.sh > $L/$label.log 2>&1
done
systemctl --user stop inkling-loom-bench
echo done > $L/t36.done
