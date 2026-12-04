#!/usr/bin/env bash
# Run one bench arm on Qwen4-35B-A3B through the pi harness, same setup as the Inkling runs.
# Usage: run-qwen4-bench.sh <label> <arm> <variant> <effort> <cap_s>
#   arm:     lighthouse | shader_cottage | shader_space | voxel_vision | pagoda_showpiece (anything run_pi.sh knows)
#   variant: S0 no clock | S1 status only | S2 floor (old text) | S4r floor2 + v1 text (what the Inkling T47-T49 clock runs
#            effectively got; use this for like-for-like) | S4v2 floor2 + v2 text (the intended new wording)
#   effort:  low | high
# Env: Q4_PORT (default 18497), Q4_DEVICE (default Vulkan1), Q4_UNIT (default qwen4-bench). The server is started if not up.
set -u
cd "$(dirname "$0")/../.."
label=$1; arm=$2; variant=$3; effort=$4; cap=$5
PORT="${Q4_PORT:-18497}"; UNIT="${Q4_UNIT:-qwen4-bench}"
A=qwen4/results/agents/$label; ISO=$PWD/qwen4/results/pi-iso-$label; OUT=$PWD/bench-runs/capability/$label
mkdir -p "$A" qwen4/results/logs
be=()
case "$variant" in
  S0) ;;
  S1)   be=( BUDGET_CLOCK=1 BUDGET_MODE=status BUDGET_TEXT=none ) ;;
  S2)   be=( BUDGET_CLOCK=1 BUDGET_MODE=floor BUDGET_TEXT=floor BUDGET_PHASES=30,70,90 BUDGET_FLOOR=40 ) ;;
  S4r)  be=( BUDGET_CLOCK=1 BUDGET_MODE=floor2 BUDGET_TEXT=v1 BUDGET_PHASES=30,70,90 BUDGET_FLOOR=40 ) ;;
  S4v2) be=( BUDGET_CLOCK=1 BUDGET_MODE=floor2 BUDGET_TEXT=floor2 BUDGET_PHASES=30,70,90 BUDGET_FLOOR=40 ) ;;
  *) echo "unknown variant $variant"; exit 2;;
esac
[ "${#be[@]}" -gt 0 ] && be+=( BUDGET_SECONDS=$cap )
kit=(); gd=guidance_3d
[ "$arm" = bl_t3 ] && { kit=( KIT=blender ); gd=guidance_v4; }
echo "=== $label arm=$arm variant=$variant effort=$effort cap=$cap port=$PORT env=${be[*]:-unset}"
[ "${DRY_RUN:-0}" = 1 ] && exit 0
python3 - "$PORT" "$A" <<'PY'
import json,sys
port,A=sys.argv[1:3]
m=json.load(open('qwen4/configs/pi-models.json'))
m['providers']['local']['baseUrl']=f'http://127.0.0.1:{port}/v1'
json.dump(m,open(A+'/models.json','w'),indent=2)
json.dump({"compaction":{"reserveTokens":32768}},open(A+'/settings.json','w'),indent=2)
PY
if ! curl -s -m3 "http://127.0.0.1:$PORT/v1/models" | grep -q qwen; then Q4_PORT=$PORT bash qwen4/scripts/start-qwen4.sh "$UNIT" || exit 1; fi
env MODEL_ID=qwen4-35b-a3b PROVIDER=local LABEL=$label ARMS=$arm THINKING=$effort "${kit[@]}" \
  GUIDE=1 GUIDE_DIR=$gd CAP=$cap MODEL_URL=http://127.0.0.1:$PORT/v1 "${be[@]}" \
  PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi PI_AGENT_DIR=$PWD/$A PI_EXT=$PWD/bench-suite-local/pi/ext/keep-last-images.ts \
  ISO_BASE=$ISO OUT=$OUT bash bench-suite-local/run_pi.sh > qwen4/results/logs/$label.log 2>&1
echo done > qwen4/results/logs/$label.done
