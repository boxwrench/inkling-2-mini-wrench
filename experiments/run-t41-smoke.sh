#!/usr/bin/env bash
# T41 smoke: lighthouse arm with BUDGET_CLOCK=1, same settings as T36 lighthouse (guidance_3d, cap 1200). Usage: run-t41-smoke.sh 1 lighthouse - low 1200
# Usage: run-t41-budget.sh <gpu 0|1> <arm> <kit blender|godot|cad> <level> <cap_s> <wait-for-file>
# For the T41 arm call it as: run-t41-budget.sh 0 bl_t3 blender low <cap_s> [wait-file]
set -u
cd "$(dirname "$0")/.."
gpu=$1; arm=$2; kit=$3; lvl=$4; cap=$5; waitf=${6:-}
[ -n "$waitf" ] && until [ -f "$waitf" ]; do sleep 15; done
if [ "$gpu" = 1 ]; then DEV=amdgpu://id/000000e200000081013dbf7dd7035513; PORT=18495; UNIT=inkling-loom-bench
else DEV=amdgpu://id/000000e20000008053af3edec80b7cca; PORT=18496; UNIT=inkling-loom-bench2; fi
label=t41-lighthouse-low-vision-budget; L=benchmarks/results/loom-rt/T41/logs; mkdir -p $L
A=benchmarks/results/loom-rt/T41/agents/$label; mkdir -p $A
python3 - "$PORT" "$A" <<'PY'
import json,sys
port,A=sys.argv[1:3]
m=json.load(open('benchmarks/results/loom-rt/T28/pi-agent/models.json'))
m['providers']['local']['baseUrl']=f'http://127.0.0.1:{port}/v1'
m['providers']['local']['models'][0]['input']=['text','image']
json.dump(m,open(A+'/models.json','w'),indent=2)
json.dump({"compaction":{"reserveTokens":32768}},open(A+'/settings.json','w'),indent=2)
PY
if ! curl -s -m3 http://127.0.0.1:$PORT/v1/models | grep -q inkling; then
  systemctl --user stop $UNIT 2>/dev/null; sleep 5
  systemd-run --user --unit=$UNIT --working-directory="$PWD" --setenv=INKLING_LOOM_DEVICE=$DEV \
    --setenv=INKLING_LOOM_CONTEXT=128k-sampler-pi --setenv=INKLING_LOOM_PRESET=chat --setenv=INKLING_LOOM_MEMORY=30gib \
    --setenv=INKLING_LOOM_PORT=$PORT bash experiments/run-loom-coder.sh > $L/systemd-run-$label.txt 2>&1
  for i in $(seq 1 90); do curl -s -m3 http://127.0.0.1:$PORT/v1/models | grep -q inkling && break; sleep 4; done
fi
env MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local LABEL=$label ARMS=$arm THINKING=$lvl \
  GUIDE=1 GUIDE_DIR=guidance_3d CAP=$cap MODEL_URL=http://127.0.0.1:$PORT/v1 BUDGET_CLOCK=1 \
  PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi PI_AGENT_DIR=$PWD/$A PI_EXT=$PWD/bench-suite-local/pi/ext/keep-last-images.ts \
  ISO_BASE=$PWD/benchmarks/results/loom-rt/T41/pi-iso-$label OUT=$PWD/bench-runs/capability/$label \
  bash bench-suite-local/run_pi.sh > $L/$label.log 2>&1
systemctl --user stop $UNIT
echo done > $L/$label.done
