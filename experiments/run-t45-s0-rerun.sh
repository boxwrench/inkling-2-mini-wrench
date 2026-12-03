#!/usr/bin/env bash
# T45: bl_t3 S0 rerun on GPU 0, low.
set -u
cd "$(dirname "$0")/.."
DRY_RUN="${DRY_RUN:-0}"; L=benchmarks/results/loom-rt/T45/logs; mkdir -p $L
cd "$(dirname "$0")/.."
DRY_RUN="${DRY_RUN:-0}"; L=benchmarks/results/loom-rt/T45/logs; mkdir -p $L
run_one(){ # gpu label arm variant cap
  local gpu=$1 label=$2 arm=$3 variant=$4 cap=$5 DEV PORT UNIT
  if [ "$gpu" = 1 ]; then DEV=amdgpu://id/000000e200000081013dbf7dd7035513; PORT=18495; UNIT=inkling-loom-bench
  else DEV=amdgpu://id/000000e20000008053af3edec80b7cca; PORT=18496; UNIT=inkling-loom-bench2; fi
  local A=benchmarks/results/loom-rt/T45/agents/$label ISO=$PWD/benchmarks/results/loom-rt/T45/pi-iso-$label OUT=$PWD/bench-runs/capability/$label
  local be=() kit=() gd=guidance_3d
  case "$variant" in
    S0) be=() ;;
    S1) be=( BUDGET_CLOCK=1 BUDGET_MODE=status BUDGET_TEXT=none BUDGET_SECONDS=$cap ) ;;
    S2) be=( BUDGET_CLOCK=1 BUDGET_MODE=floor BUDGET_TEXT=floor BUDGET_PHASES=30,70,90 BUDGET_FLOOR=40 BUDGET_SECONDS=$cap ) ;;
  esac
  if [ "$arm" = bl_t3 ]; then kit=( KIT=blender ); gd=guidance_v4; fi
  echo "=== $label gpu=$gpu arm=$arm variant=$variant cap=$cap env=${be[*]:-unset} kit=${kit[*]:-none} guide=$gd"
  [ "$DRY_RUN" = 1 ] && return 0
  mkdir -p "$A"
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
  env MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local LABEL=$label ARMS=$arm THINKING=${THINKING:-low} "${kit[@]}" \
    GUIDE=1 GUIDE_DIR=$gd CAP=$cap MODEL_URL=http://127.0.0.1:$PORT/v1 "${be[@]}" \
    PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi PI_AGENT_DIR=$PWD/$A PI_EXT=$PWD/bench-suite-local/pi/ext/keep-last-images.ts \
    ISO_BASE=$ISO OUT=$OUT bash bench-suite-local/run_pi.sh > $L/$label.log 2>&1
  echo done > $L/$label.done
}
# T45: one bl_t3 run at HIGH reasoning with the floor clock (S2), cap 5400, GPU 1. Compare with t43-bl-S2 (low).
# T45: clean no-clock (S0) baseline for bl_t3 at low on GPU 0 (the T43 S0 run ended on one empty reply). Cap 5400.
run_one 0 t45-bl-S0-rerun bl_t3 S0 5400
systemctl --user stop inkling-loom-bench2
echo "=== T45 done ==="
