#!/usr/bin/env bash
# run-experiment.sh <preset> <gpu> ...: unified launcher for the four Loom bench runs.
# Preset in experiments/presets/<name>.env; old scripts are untouched and not called.
#   t37-godot       := run-t37-godot.sh <gpu> <level> <vision 0|1> <cap> [wait]
#   t38-kit         := run-t38-kit.sh <gpu> <arm> <kit> <level> <cap> [wait]
#   t40-godot-fixed := run-t40-godot-fixed.sh <gpu> <level> <vision 0|1> <cap> [wait]
#   t41-budget      := run-t41-budget.sh <gpu> <arm> <kit> <level> <cap> [wait]
# DRY_RUN=1 prints the commands and env without starting anything.
set -u
cd "$(dirname "$0")/.."
preset=$1; shift
. "experiments/presets/$preset.env"
case "$preset" in
  t37-godot|t40-godot-fixed) gpu=$1; lvl=$2; vis=$3; cap=$4; waitf=${5:-} ;;
  t38-kit|t41-budget) gpu=$1; arm=$2; kit=$3; lvl=$4; cap=$5; waitf=${6:-} ;;
  *) echo "unknown preset: $preset" >&2; exit 2 ;;
esac
if [ "$gpu" = 1 ]; then DEV=amdgpu://id/000000e200000081013dbf7dd7035513; PORT=18495; UNIT=inkling-loom-bench
else DEV=amdgpu://id/000000e20000008053af3edec80b7cca; PORT=18496; UNIT=inkling-loom-bench2; fi
if [ "$preset" = t41-budget ]; then label=t41-bl-t3-kit-low-vision-budget
elif [ "$preset" = t38-kit ]; then label=t38-${arm//_/-}-kit-$lvl-vision
else vtag=$([ "$vis" = 1 ] && echo -vision || echo ""); if [ "$preset" = t37-godot ]; then label=t37-gd-t3-$lvl$vtag; else label=t40-gd-t3-$lvl$vtag-fixed; fi; fi
L=$LOG_BASE/logs; A=$LOG_BASE/agents/$label
if [ "$VISION_MODE" = arg ]; then
  if [ "$vis" = 1 ]; then INPUT="text,image"; else INPUT="text"; fi
  EXT=""; [ "$vis" = 1 ] && EXT=$PWD/bench-suite-local/pi/ext/keep-last-images.ts
else vis=1; INPUT="text,image"; EXT=$PWD/bench-suite-local/pi/ext/keep-last-images.ts; fi
if [ "$ARMS_MODE" = arg ]; then arms=$arm; else arms=$ARMS_FIXED; fi
eargs=(MODEL_ID=inkling-2-mini-3d-coder-loom PROVIDER=local LABEL=$label ARMS=$arms THINKING=$lvl)
[ "$KIT_MODE" = arg ] && eargs+=(KIT=$kit)
eargs+=(GUIDE=1 GUIDE_DIR=$GUIDE_DIR CAP=$cap MODEL_URL=http://127.0.0.1:$PORT/v1)
[ -n "$BUDGET_CLOCK" ] && eargs+=(BUDGET_CLOCK=$BUDGET_CLOCK)
eargs+=(PI_BIN=$PWD/tools/pi-1.7.0/node_modules/.bin/pi PI_AGENT_DIR=$PWD/$A PI_EXT=$EXT ISO_BASE=$PWD/$LOG_BASE/pi-iso-$label OUT=$PWD/bench-runs/capability/$label)
SYSD="systemd-run --user --unit=$UNIT --working-directory=$PWD --setenv=INKLING_LOOM_DEVICE=$DEV --setenv=INKLING_LOOM_CONTEXT=128k-sampler-pi --setenv=INKLING_LOOM_PRESET=chat --setenv=INKLING_LOOM_MEMORY=30gib --setenv=INKLING_LOOM_PORT=$PORT bash experiments/run-loom-coder.sh"
if [ "${DRY_RUN:-0}" = "1" ]; then
  echo "# DRY_RUN=1 preset=$preset gpu=$gpu lvl=$lvl cap=$cap vis=$vis INPUT=$INPUT label=$label"
  echo "# L=$L A=$A ISO_BASE=$PWD/$LOG_BASE/pi-iso-$label OUT=$PWD/bench-runs/capability/$label"
  echo "mkdir -p $L"
  echo "mkdir -p $A"
  echo "# python3 - $PORT $vis $A  # writes models.json (input=$INPUT) + settings reserveTokens=32768"
  echo "$SYSD > $L/systemd-run-$label.txt 2>&1"
  echo "env ${eargs[*]} bash bench-suite-local/run_pi.sh > $L/$label.log 2>&1"
  echo "systemctl --user stop $UNIT"
  echo "echo done > $L/$label.done"
  exit 0
fi
[ -n "$waitf" ] && until [ -f "$waitf" ]; do sleep 15; done
mkdir -p $L
mkdir -p $A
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
env "${eargs[@]}" bash bench-suite-local/run_pi.sh > $L/$label.log 2>&1
systemctl --user stop $UNIT
echo done > $L/$label.done
