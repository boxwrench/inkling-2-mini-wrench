#!/usr/bin/env bash
# Second bench instance on GPU 0 (production unit stopped by the owner, 2026-12-02), merged-adapter card, port 18496.
# Usage: run-t36-gpu0.sh <arm> <level> <cap_s> <guide_dir>; label t36g0-<arm>-<level>-vision
set -u
cd "$(dirname "$0")/.."
arm=$1; lvl=$2; cap=$3; gd=$4; label=t36g0-${arm//_/-}-$lvl-vision; L=benchmarks/results/loom-rt/T36/logs
DEV=amdgpu://id/000000e20000008053af3edec80b7cca
if ! curl -s -m3 http://127.0.0.1:18496/v1/models | grep -q inkling; then
  systemd-run --user --unit=inkling-loom-bench2 --working-directory="$PWD" --setenv=INKLING_LOOM_DEVICE=$DEV \
    --setenv=INKLING_LOOM_CONTEXT=128k-sampler-pi --setenv=INKLING_LOOM_PRESET=chat --setenv=INKLING_LOOM_MEMORY=30gib \
    --setenv=INKLING_LOOM_PORT=18496 bash experiments/run-loom-coder.sh > $L/systemd-run-bench2.txt 2>&1
  for i in $(seq 1 90); do curl -s -m3 http://127.0.0.1:18496/v1/models | grep -q inkling && break; sleep 4; done
fi
env MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local LABEL=$label ARMS=$arm THINKING=$lvl \
  GUIDE=1 GUIDE_DIR=$gd CAP=$cap MODEL_URL=http://127.0.0.1:18496/v1 \
  PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi PI_AGENT_DIR=$PWD/benchmarks/results/loom-rt/T36/pi-agent-gpu0 \
  PI_EXT=$PWD/bench-suite-local/pi/ext/keep-last-images.ts \
  ISO_BASE=$PWD/benchmarks/results/loom-rt/T36/pi-iso-g0 OUT=$PWD/bench-runs/capability/$label \
  bash bench-suite-local/run_pi.sh > $L/$label.log 2>&1
echo done > $L/$label.done
