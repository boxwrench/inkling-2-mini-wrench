#!/usr/bin/env bash
# T27c: pi harness + stacked Coder, lighthouse at medium then high (GPU 1 bench only).
set -u
cd "$(dirname "$0")/.."
P=$(pgrep -f 'opencode run -m longcat' | head -1)
while [ -n "${P:-}" ] && kill -0 "$P" 2>/dev/null; do sleep 20; done
DEV=amdgpu://id/000000e200000081013dbf7dd7035513
L=benchmarks/results/loom-rt/T27b/logs
if [ "$(rocm-smi --showmeminfo vram | awk '/GPU\[1\].*Used/{print $NF}')" -gt 2000000000 ] 2>/dev/null; then systemctl --user stop inkling-loom-bench; sleep 8; fi
systemctl --user stop inkling-loom-bench 2>/dev/null; sleep 5
systemd-run --user --unit=inkling-loom-bench --working-directory="$PWD" \
  --setenv=INKLING_LOOM_DEVICE=$DEV --setenv=INKLING_LOOM_CONTEXT=128k-sampler-pi \
  --setenv=INKLING_LOOM_PRESET=chat --setenv=INKLING_LOOM_MEMORY=30gib --setenv=INKLING_LOOM_PORT=18495 \
  bash experiments/run-loom-coder.sh > $L/systemd-run-stacked-t27c.txt 2>&1
for i in $(seq 1 60); do curl -sf -m2 http://127.0.0.1:18495/v1/models >/dev/null && break; sleep 5; done
for LV in medium high; do
  env MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local LABEL=t27c-pi-$LV ARMS=lighthouse THINKING=$LV \
    GUIDE=1 GUIDE_DIR=guidance_3d CAP=900 MODEL_URL=http://127.0.0.1:18495/v1 \
    ISO_BASE=$PWD/benchmarks/results/loom-rt/T27b/pi-iso OUT=$PWD/bench-runs/capability/t27c-pi-$LV \
    bash bench-suite-local/run_pi.sh > $L/t27c-$LV.log 2>&1
  curl -s -m5 http://127.0.0.1:18495/metrics > $L/t27c-$LV-metrics.txt
done
systemctl --user stop inkling-loom-bench
echo done > $L/t27c.done
