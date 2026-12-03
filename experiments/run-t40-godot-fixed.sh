#!/usr/bin/env bash
# T40: gd_t3 re-run with the Godot harness fixes (guard, godot-shot, error summary); same prompt and guidance_v3 as T37.
# Usage: run-t37-godot.sh <gpu 0|1> <level> <vision 0|1> <cap_s> [wait-for-file]
# gpu 1 -> bench unit inkling-loom-bench on 18495; gpu 0 -> inkling-loom-bench2 on 18496. Stops its Loom at the end.
set -u
cd "$(dirname "$0")/.."
gpu=$1; lvl=$2; vis=$3; cap=$4; waitf=${5:-}
[ -n "$waitf" ] && until [ -f "$waitf" ]; do sleep 15; done
if [ "$gpu" = 1 ]; then DEV=amdgpu://id/000000e200000081013dbf7dd7035513; PORT=18495; UNIT=inkling-loom-bench
else DEV=amdgpu://id/000000e20000008053af3edec80b7cca; PORT=18496; UNIT=inkling-loom-bench2; fi
vtag=$([ "$vis" = 1 ] && echo -vision || echo ""); label=t40-gd-t3-$lvl$vtag-fixed; L=benchmarks/results/loom-rt/T40/logs; mkdir -p $L
A=benchmarks/results/loom-rt/T40/agents/$label; mkdir -p $A
python3 - "$PORT" "$vis" "$A" <<'PY'
import json,sys
port,vis,A=sys.argv[1:4]
m=json.load(open('benchmarks/results/loom-rt/T28/pi-agent/models.json'))
m['providers']['local']['baseUrl']=f'http://127.0.0.1:{port}/v1'
m['providers']['local']['models'][0]['input']=['text','image'] if vis=='1' else ['text']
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
EXT=""; [ "$vis" = 1 ] && EXT=$PWD/bench-suite-local/pi/ext/keep-last-images.ts
env MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local LABEL=$label ARMS=gd_t3 THINKING=$lvl \
  GUIDE=1 GUIDE_DIR=guidance_v3 CAP=$cap MODEL_URL=http://127.0.0.1:$PORT/v1 \
  PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi PI_AGENT_DIR=$PWD/$A PI_EXT=$EXT \
  ISO_BASE=$PWD/benchmarks/results/loom-rt/T40/pi-iso-$label OUT=$PWD/bench-runs/capability/$label \
  bash bench-suite-local/run_pi.sh > $L/$label.log 2>&1
systemctl --user stop $UNIT
echo done > $L/$label.done
