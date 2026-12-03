#!/usr/bin/env bash
# T36 follow-up (owner request): one Blender arm at low with vision. Usage: run-t36-bl-vision.sh <arm> <cap_s> [label-suffix] [wait-for-file]
# Boots the bench Loom (GPU 1, 18495), runs the arm with the keep-last-images extension, stops the Loom.
set -u
cd "$(dirname "$0")/.."
arm=${1:-bl_t3}; cap=${2:-3600}; suffix=${3:-}; waitf=${4:-}; label=t36-${arm//_/-}-low-vision${suffix}; L=benchmarks/results/loom-rt/T36/logs
[ -n "$waitf" ] && until [ -f "$waitf" ]; do sleep 15; done
DEV=amdgpu://id/000000e200000081013dbf7dd7035513
systemctl --user stop inkling-loom-bench 2>/dev/null; sleep 6
systemd-run --user --unit=inkling-loom-bench --working-directory="$PWD" --setenv=INKLING_LOOM_DEVICE=$DEV \
  --setenv=INKLING_LOOM_CONTEXT=128k-sampler-pi --setenv=INKLING_LOOM_PRESET=chat --setenv=INKLING_LOOM_MEMORY=30gib \
  --setenv=INKLING_LOOM_PORT=18495 bash experiments/run-loom-coder.sh > $L/systemd-run-$label.txt 2>&1
for i in $(seq 1 90); do curl -s -m3 http://127.0.0.1:18495/v1/models | grep -q inkling && break; sleep 4; done
env MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local LABEL=$label ARMS=$arm THINKING=low \
  GUIDE=1 GUIDE_DIR=guidance_v3 CAP=$cap MODEL_URL=http://127.0.0.1:18495/v1 \
  PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi PI_AGENT_DIR=$PWD/benchmarks/results/loom-rt/T36/pi-agent \
  PI_EXT=$PWD/bench-suite-local/pi/ext/keep-last-images.ts \
  ISO_BASE=$PWD/benchmarks/results/loom-rt/T36/pi-iso OUT=$PWD/bench-runs/capability/$label \
  bash bench-suite-local/run_pi.sh > $L/$label.log 2>&1
systemctl --user stop inkling-loom-bench
echo done > $L/$label.done
