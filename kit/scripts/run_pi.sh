#!/usr/bin/env bash
# kit snapshot of bench-suite-local/run_pi.sh (2026-12-02). Do not edit the copy; edit the original.
# pi runner for the capability arms: one fresh pi session per arm in an isolated dir, then the hidden grader.
# Method: capability/CAPABILITY.md. Same arms, caps, isolation, graders and run.json fields as
# capability/run_capability.sh; the model call is pi --provider local --model <id> --print "<prompt>".
#   MODEL_ID=<pi model id> LABEL=<label> [ARMS="..."] [THINKING=low|medium|high] [PI_TOOLS=...] \
#   [PI_BIN=<pi binary>] [PI_AGENT_DIR=<pi config dir>] [MODEL_URL=http://127.0.0.1:8196/v1] bash bench-suite-local/run_pi.sh
# Sessions stay in the work dir (--session-dir <work>/sessions, --session-id pi-<arm>), so token and
# tool-call counts come from pi's own JSONL session log. pi's per-turn output limit is the model's
# maxTokens in ~/.pi/agent/models.json; a "length" stop is resumed with "Continue." like dsh's max-tokens.
set -u
CAP_DIR="$(cd "$(dirname "$0")" && pwd)/capability"; SUITE="$(cd "$CAP_DIR/.." && pwd)"; ROOT="$(cd "$SUITE/.." && pwd)"
MODEL_ID="${MODEL_ID:?set MODEL_ID (the id in ~/.pi/agent/models.json)}"; LABEL="${LABEL:?set LABEL}"
ALL="cad_t1 cad_sc_t1 bl_t1 gd_t1 bl_fix cad_t2 cad_sc_t2 bl_t2 gd_t2 cad_t3 cad_sc_t3 gd_t3 bl_t3"
ARMS="${ARMS:-$ALL}"; OUT="${OUT:-$ROOT/bench-runs/capability/$LABEL-$(date +%Y%m%d-%H%M)}"; mkdir -p "$OUT"
PI_BIN="${PI_BIN:-${PI:-pi}}"; PI_AGENT_DIR="${PI_AGENT_DIR:-}"; PROVIDER="${PROVIDER:-local}"; PY="${PY:-$HOME/.venvs/bench/bin/python}"
THINKING="${THINKING:-high}"; PI_TOOLS="${PI_TOOLS:-}"; export GODOT="${GODOT:-godot}"
ISO_BASE="${ISO_BASE:-$HOME/bench-iso}"; MODEL_URL="${MODEL_URL:-http://127.0.0.1:8196/v1}"
log(){ echo "$*" | tee -a "$OUT/progress.log"; }
cp "$SUITE/pi/models.json" "$OUT/models.json" 2>/dev/null || true

ENV_NOTE="Environment: Linux. On PATH: blender (5.3.0 snap; the briefs target 5.2 LTS), python3, ffmpeg, google-chrome, \
solidcraft-cli, pi. Godot and OpenSCAD are not installed here. Work in the current folder. System RAM is plentiful \
(about 120 GB available). An AMD R9700 (20 GB, ROCm/HIP) is available for rendering."

arm_setup(){  # sets prompt, cap, grade
  local d=$1 a=$2 t; grade=""
  case $a in
    cad_t1|cad_sc_t1) t=t1_bracket; cap=2700;;  cad_t2|cad_sc_t2) t=t2_enclosure; cap=7200;;  cad_t3|cad_sc_t3) t=t3_pagoda; cap=10800;;
    bl_t1) t=t1_spec; cap=2700;; bl_fix) t=fix; cap=3600;; bl_t2) t=t2_generator; cap=7200;; bl_t3) t=t3_shot; cap=10800;;
    gd_t1) t=t1_controller; cap=2700;; gd_t2) t=t2_game; cap=7200;; gd_t3) t=t3_pagoda; cap=10800;;
    lighthouse) t=lh_t1; cap=2700;;
    voxel_novision) t=voxel_novision; cap=2700;;
    *) log "unknown arm $a"; return 1;;
  esac
  case $a in
    cad_sc_*) prompt="$ENV_NOTE"$'\n\n'"$(cat "$CAP_DIR/cad/tasks/ENGINE_solidcraft.md")"$'\n\n'"$(cat "$CAP_DIR/cad/tasks/$t.md")"
              cp "$CAP_DIR/sync_solidcraft-local.sh" "$d/";;
    cad_*) prompt="$ENV_NOTE"$'\n\n'"$(cat "$CAP_DIR/cad/tasks/$t.md")";;
    bl_*)  prompt="$ENV_NOTE"$'\n\n'"$(cat "$CAP_DIR/blender/tasks/$t.md")"
           [ $a = bl_fix ] && blender -b --factory-startup -P "$CAP_DIR/blender/hidden/make_broken.py" -- "$d/broken.blend" >/dev/null 2>&1;;
    gd_*)  prompt="$ENV_NOTE"$'\n\n'"$(cat "$CAP_DIR/godot/tasks/$t.md")";;
    # scene arms: the lighthouse brief carries its own ENV_NOTE; voxel gets the same ENV_NOTE and vendor line
    lighthouse) prompt="$(cat "$CAP_DIR/lighthouse/tasks/$t.md")"
                mkdir -p "$d/vendor"; cp "$ROOT/benchmarks/quality/vendor/three.module.min.js" "$d/vendor/";;
    voxel_novision) prompt="$ENV_NOTE"$'\n\n'"The three.js r160 core module is at \`./vendor/three.module.min.js\`, copied into the work dir."$'\n\n'"$(cat "$SUITE/tasks/voxel/prompt_novision.txt")"
                mkdir -p "$d/vendor"; cp "$ROOT/benchmarks/quality/vendor/three.module.min.js" "$d/vendor/";;
  esac
  case $a in
    cad_t1|cad_sc_t1) grade="$PY $CAP_DIR/cad/hidden/check_cad.py bracket";;  cad_t2|cad_sc_t2) grade="$PY $CAP_DIR/cad/hidden/check_cad.py enclosure";;
    cad_t3|cad_sc_t3) grade="$PY $CAP_DIR/cad/hidden/check_cad.py pagoda";;
    bl_t1) grade="blender -b --factory-startup -P $CAP_DIR/blender/hidden/check_blender.py -- t1";;
    bl_t2) grade="blender -b --factory-startup -P $CAP_DIR/blender/hidden/check_blender.py -- t2";;
    bl_fix) grade="blender -b --factory-startup -P $CAP_DIR/blender/hidden/check_blender.py -- fix";;
    gd_t1) grade="bash $CAP_DIR/godot/hidden/check_godot.sh controller";; gd_t2) grade="bash $CAP_DIR/godot/hidden/check_godot.sh game";;
    gd_t3) grade="bash $CAP_DIR/godot/hidden/check_godot.sh pagoda";;
  esac
  [ -n "${CAP:-}" ] && cap=$CAP; return 0
}

pi_call(){  # $1=prompt $2=timeout_s $3=stdout_file
  local args=( --provider "$PROVIDER" --model "$MODEL_ID" )
  [ -n "$THINKING" ] && args+=( --thinking "$THINKING" )
  [ -n "$PI_TOOLS" ] && args+=( --tools "$PI_TOOLS" )
  [ -n "$PI_AGENT_DIR" ] && args+=( --agent-dir "$PI_AGENT_DIR" )
  args+=( --session-dir "$d/sessions" --session-id "pi-$a" --print "$1" )
  ( cd "$d" && timeout "$2" "$PI_BIN" "${args[@]}" > "$3" 2>> "$d/pi.err" )
}
hit_output_cap(){ grep -q '"stopReason":[[:space:]]*"length"' "$d"/sessions/*.jsonl 2>/dev/null; }

curl -sf -m5 "$MODEL_URL/models" >/dev/null || { log "model server $MODEL_URL not reachable"; exit 1; }
log "=== capability (pi) $LABEL  model: $PROVIDER/$MODEL_ID  thinking: $THINKING  arms: $ARMS"
for a in $ARMS; do
  iso="$ISO_BASE/$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"; d="$iso/work"; mkdir -p "$d/sessions"
  arm_setup "$d" "$a" || { rm -rf "$iso"; continue; }
  [ "${GUIDE:-0}" = 1 ] && { GD="$CAP_DIR/${GUIDE_DIR:-guidance}"; cp "$GD/AGENTS.md" "$d/"; cp -r "$GD/toolkit" "$d/"; }
  free_mb=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
  log "=== $a $(date +%T) in $d (cap ${cap}s, MemAvailable ${free_mb} MB)"
  t0=$(date +%s)
  pi_call "$prompt" "$cap" "$d/pi.out"; rc=$?
  conts=0
  while [ $rc -eq 0 ] && hit_output_cap && [ $conts -lt "${MAX_CONTINUES:-5}" ]; do
    left=$(( cap - ($(date +%s) - t0) )); [ $left -gt 120 ] || break
    conts=$((conts+1))
    log "   $a: max-tokens stop; continuation $conts (${left}s left)"
    pi_call "Continue." "$left" "$d/pi_cont_$conts.out"; rc=$?
  done
  t1=$(date +%s)
  [ -f "$d/sync_solidcraft.sh" ] && (cd "$d" && bash sync_solidcraft.sh >/dev/null 2>&1)
  tools="pi built-ins"; case $a in cad_sc_*) tools="pi built-ins; solidcraft-cli on PATH";; esac
  printf '{"arm":"%s","label":"%s","exit":%d,"timed_out":%s,"start":%d,"end":%d,"wall_s":%d,"workdir":"%s","session":"%s","mem_available_mb_at_start":%d,"tools":"%s","continues":%d,"guide":%s,"effort":"%s","model_id":"%s","provider":"%s"}\n' \
    "$a" "$LABEL" $rc $([ $rc = 124 ] && echo true || echo false) $t0 $t1 $((t1-t0)) "$d" "pi-$a" "$free_mb" "$tools" $conts $([ "${GUIDE:-0}" = 1 ] && echo true || echo false) "$THINKING" "$MODEL_ID" "$PROVIDER" > "$d/run.json"
  rm -rf "$OUT/$a"; mv "$d" "$OUT/$a"; rmdir "$iso"
  log "$a exit $rc wall $((t1-t0))s"
  if [ -n "$grade" ]; then  # hidden grader, only after the arm is over and moved out of reach
    $grade "$OUT/$a" > "$OUT/$a/grade.log" 2>&1; log "   grade: $(grep -E 'passed' "$OUT/$a/grade.log" | tail -1)"
  fi
  case $a in  # no hidden grader; the local checker renders the page and writes *_checks.json
    lighthouse)
      "$PY" "$ROOT/bench-suite-local/lighthouse/check_lighthouse.py" "$OUT/$a" > "$OUT/$a/lighthouse_checker.log" 2>&1
      log "   lighthouse checker: $(grep -E '^lighthouse-check:' "$OUT/$a/lighthouse_checker.log" | tail -1)";;
    voxel_novision)
      "$PY" "$ROOT/bench-suite-local/lighthouse/check_lighthouse.py" --generic "$OUT/$a" > "$OUT/$a/scene_checker.log" 2>&1
      log "   scene checker: $(grep -E '^scene-check:' "$OUT/$a/scene_checker.log" | tail -1)";;
  esac
done
log "=== done $(date +%T)"
