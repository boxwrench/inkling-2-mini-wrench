#!/usr/bin/env bash
# T42 sweep: lighthouse arm, four budget-ratio variants, two GPUs in parallel (tooling only).
# Usage:
#   DRY_RUN=1 bash experiments/run-t42-sweep.sh   # print every command and env, start nothing
#   bash experiments/run-t42-sweep.sh             # real sweep (owner runs it)
# Variants (guidance_3d, THINKING=low, vision, CAP=1200, BUDGET_SECONDS=cap where clock is on):
#   S0 t42-lighthouse-S0-base    BUDGET_CLOCK unset (chrome-shot still available)
#   S1 t42-lighthouse-S1-status  BUDGET_CLOCK=1 BUDGET_MODE=status BUDGET_TEXT=none
#   S2 t42-lighthouse-S2-floor   BUDGET_CLOCK=1 BUDGET_MODE=floor BUDGET_TEXT=floor BUDGET_PHASES=30,70,90 BUDGET_FLOOR=40
#   S3 t42-lighthouse-S3-verify  BUDGET_CLOCK=1 BUDGET_MODE=verify BUDGET_TEXT=verify BUDGET_PHASES=25,55,90
# Order: GPU 1 on 18495 runs S0 then S2; GPU 0 on 18496 runs S1 then S3.
# Each unit stops its server at the end and writes benchmarks/results/loom-rt/T42/logs/<label>.done.
set -u
cd "$(dirname "$0")/.."
DRY_RUN="${DRY_RUN:-0}"
CAP=1200
L=benchmarks/results/loom-rt/T42/logs
if [ "$DRY_RUN" != "1" ]; then mkdir -p "$L"; fi

# run_one <gpu 0|1> <label> <variant S0|S1|S2|S3>
run_one(){
  local gpu=$1 label=$2 variant=$3
  local DEV PORT UNIT
  if [ "$gpu" = "1" ]; then DEV=amdgpu://id/000000e200000081013dbf7dd7035513; PORT=18495; UNIT=inkling-loom-bench
  else DEV=amdgpu://id/000000e20000008053af3edec80b7cca; PORT=18496; UNIT=inkling-loom-bench2; fi
  local A=benchmarks/results/loom-rt/T42/agents/$label
  local ISO=$PWD/benchmarks/results/loom-rt/T42/pi-iso-$label
  local OUT=$PWD/bench-runs/capability/$label
  # budget env per variant (S0 intentionally leaves the clock unset)
  local budget_env=()
  case "$variant" in
    S0) budget_env=() ;;
    S1) budget_env=( BUDGET_CLOCK=1 BUDGET_MODE=status BUDGET_TEXT=none BUDGET_SECONDS=$CAP ) ;;
    S2) budget_env=( BUDGET_CLOCK=1 BUDGET_MODE=floor BUDGET_TEXT=floor BUDGET_PHASES=30,70,90 BUDGET_FLOOR=40 BUDGET_SECONDS=$CAP ) ;;
    S3) budget_env=( BUDGET_CLOCK=1 BUDGET_MODE=verify BUDGET_TEXT=verify BUDGET_PHASES=25,55,90 BUDGET_SECONDS=$CAP ) ;;
  esac
  echo "=== $label (gpu $gpu, port $PORT, unit $UNIT, variant $variant, CAP $CAP, BUDGET_SECONDS $CAP) ==="
  echo "    L=$L/$label.log OUT=$OUT ISO=$ISO A=$A"
  echo "    budget env: ${budget_env[*]:-(unset)}"
  if [ "$DRY_RUN" = "1" ]; then
    echo "[DRY] mkdir -p $A (and models.json/settings.json via python3 below)"
    echo "[DRY] python3 - \"$PORT\" \"$A\" <<'PY' (write models.json baseUrl http://127.0.0.1:$PORT/v1 + vision, settings.json compaction)"
    echo "[DRY] curl -s -m3 http://127.0.0.1:$PORT/v1/models | grep -q inkling (if missing, start server below)"
    echo "[DRY] systemctl --user stop $UNIT"
    echo "[DRY] systemd-run --user --unit=$UNIT --working-directory=\"$PWD\" --setenv=INKLING_LOOM_DEVICE=$DEV --setenv=INKLING_LOOM_CONTEXT=128k-sampler-pi --setenv=INKLING_LOOM_PRESET=chat --setenv=INKLING_LOOM_MEMORY=30gib --setenv=INKLING_LOOM_PORT=$PORT bash experiments/run-loom-coder.sh > $L/systemd-run-$label.txt 2>&1"
    echo "[DRY] for i in seq 1 90: curl -s -m3 http://127.0.0.1:$PORT/v1/models | grep -q inkling && break; sleep 4 (wait for server)"
    echo "[DRY] env MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local LABEL=$label ARMS=lighthouse THINKING=low GUIDE=1 GUIDE_DIR=guidance_3d CAP=$CAP MODEL_URL=http://127.0.0.1:$PORT/v1 ${budget_env[*]} PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi PI_AGENT_DIR=$PWD/$A PI_EXT=$PWD/bench-suite-local/pi/ext/keep-last-images.ts ISO_BASE=$ISO OUT=$OUT bash bench-suite-local/run_pi.sh > $L/$label.log 2>&1"
    echo "[DRY] systemctl --user stop $UNIT"
    echo "[DRY] echo done > $L/$label.done"
    return 0
  fi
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
  env MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local LABEL=$label ARMS=lighthouse THINKING=low \
    GUIDE=1 GUIDE_DIR=guidance_3d CAP=$CAP MODEL_URL=http://127.0.0.1:$PORT/v1 "${budget_env[@]}" \
    PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi PI_AGENT_DIR=$PWD/$A PI_EXT=$PWD/bench-suite-local/pi/ext/keep-last-images.ts \
    ISO_BASE=$ISO OUT=$OUT \
    bash bench-suite-local/run_pi.sh > $L/$label.log 2>&1
  systemctl --user stop $UNIT
  echo done > $L/$label.done
}

echo "=== T42 sweep: lighthouse, DRY_RUN=$DRY_RUN ==="
echo "GPU 1 (18495): S0 -> S2; GPU 0 (18496): S1 -> S3"
if [ "$DRY_RUN" = "1" ]; then
  run_one 1 t42-lighthouse-S0-base S0 &
  p1=$!
  run_one 0 t42-lighthouse-S1-status S1 &
  p0=$!
  wait $p1 $p0
  run_one 1 t42-lighthouse-S2-floor S2 &
  p1=$!
  run_one 0 t42-lighthouse-S3-verify S3 &
  p0=$!
  wait $p1 $p0
  echo "=== T42 sweep DRY complete: nothing started ==="
else
  run_one 1 t42-lighthouse-S0-base S0 &
  p1=$!
  run_one 0 t42-lighthouse-S1-status S1 &
  p0=$!
  wait $p1 $p0
  run_one 1 t42-lighthouse-S2-floor S2 &
  p1=$!
  run_one 0 t42-lighthouse-S3-verify S3 &
  p0=$!
  wait $p1 $p0
  echo "=== T42 sweep done ==="
fi
