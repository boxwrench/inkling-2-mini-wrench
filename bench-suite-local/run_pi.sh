#!/usr/bin/env bash
# pi runner for the capability arms: one fresh pi session per arm in an isolated dir, then the hidden grader.
# Method: capability/CAPABILITY.md. Same arms, caps, isolation, graders and run.json fields as
# capability/run_capability.sh; the model call is pi --provider local --model <id> --print "<prompt>".
#   MODEL_ID=<pi model id> LABEL=<label> [ARMS="..."] [THINKING=low|medium|high] [PI_TOOLS=...] \
#   [PI_BIN=<pi binary>] [PI_AGENT_DIR=<pi config dir>] [MODEL_URL=http://127.0.0.1:8196/v1] \
#   [BL_DEFER=1] [REVISE=1] [REVISE_THINKING=high] [REVISE_CAP=1800] [REVISE_PROMPT_FILE=<file>] \
#   [WORLD=<world>] [VOXEL8_PROMPT_FILE=<file>] (arm voxel8 only) \
#   bash bench-suite-local/run_pi.sh
# Sessions stay in the work dir (--session-dir <work>/sessions, --session-id pi-<arm>), so token and
# tool-call counts come from pi's own JSONL session log. pi's per-turn output limit is the model's
# maxTokens in the pi agent's models.json; a "length" stop is resumed with "Continue." like dsh's
# max-tokens.
# REVISE=1 runs two passes in one session: pass 1 = THINKING (the fast draft), then the work dir is
# snapshotted to <OUT>/<arm>/pass1 and checked, then pass 2 continues the SAME session with
# REVISE_THINKING and the fixed revision prompt (REVISE_PROMPT_FILE). <arm>/run.json holds the summed
# wall/continues/stats plus a pass1/pass2 breakdown; <arm>/pass1/run.json the pass-1 record.
# BL_DEFER=1 (arms bl_t3 and pymovie3d only): final renders are deferred to the studio render
# queue; the model delivers its scene (a saved .blend) and a render.json spec and renders only
# preview stills (at most 8 frames at 640x360 or smaller). The finish check for those arms then
# accepts render.json plus the .blend instead of the mp4. Default 0: every arm and prompt is
# byte-identical to the unpatched runner.
# voxel8 (8-World Voxel Art Benchmark, one run per world): needs WORLD and VOXEL8_PROMPT_FILE
# (a prompts/base/voxel8-<world>.txt in the Qwen repo). The prompt is read from that file
# verbatim behind the standard ENV_NOTE and vendor line; the generic page checker runs as
# voxel8_checker.log and the deliverable left in the run folder is index.html.
set -u
CAP_DIR="$(cd "$(dirname "$0")" && pwd)/capability"; SUITE="$(cd "$CAP_DIR/.." && pwd)"; ROOT="$(cd "$SUITE/.." && pwd)"
export PATH="$ROOT/tools/bin:$HOME/.local/bin:$PATH"  # local OpenSCAD wrapper (T33a); unity CLI (unity_pagoda)
MODEL_ID="${MODEL_ID:?set MODEL_ID (the id in the pi agent models.json)}"; LABEL="${LABEL:?set LABEL}"
ALL="cad_t1 cad_sc_t1 bl_t1 gd_t1 bl_fix cad_t2 cad_sc_t2 bl_t2 gd_t2 cad_t3 cad_sc_t3 gd_t3 bl_t3 unity_pagoda"
ARMS="${ARMS:-$ALL}"; OUT="${OUT:-$ROOT/bench-runs/capability/$LABEL-$(date +%Y%m%d-%H%M)}"; mkdir -p "$OUT"
PI_BIN="${PI_BIN:-${PI:-pi}}"; PI_AGENT_DIR="${PI_AGENT_DIR:-}"; PROVIDER="${PROVIDER:-local}"; PY="${PY:-$HOME/.venvs/bench/bin/python}"
THINKING="${THINKING:-high}"; PI_TOOLS="${PI_TOOLS:-}"; export GODOT="${GODOT:-godot}"
ISO_BASE="${ISO_BASE:-$HOME/bench-iso}"; MODEL_URL="${MODEL_URL:-http://127.0.0.1:8196/v1}"
REVISE="${REVISE:-0}"; REVISE_THINKING="${REVISE_THINKING:-high}"; REVISE_CAP="${REVISE_CAP:-1800}"
REVISE_PROMPT_FILE="${REVISE_PROMPT_FILE:-$SUITE/pi/revise_prompt.txt}"
log(){ echo "$*" | tee -a "$OUT/progress.log"; }
cp "$SUITE/pi/models.json" "$OUT/models.json" 2>/dev/null || true

ENV_NOTE="Environment: Linux. On PATH: blender (5.3.0 snap; the briefs target 5.2 LTS), python3, ffmpeg, google-chrome, \
solidcraft-cli, pi, openscad (OpenSCAD 2021.01, headless STL export). Godot is not installed here. Work in the current folder. System RAM is plentiful \
(about 120 GB available). An AMD R9700 (20 GB, ROCm/HIP) is available for rendering."

arm_setup(){  # sets prompt, cap, grade
  local d=$1 a=$2 t; grade=""
  case $a in
    cad_t1|cad_sc_t1) t=t1_bracket; cap=2700;;  cad_t2|cad_sc_t2) t=t2_enclosure; cap=7200;;  cad_t3|cad_sc_t3) t=t3_pagoda; cap=10800;;
    bl_t1) t=t1_spec; cap=2700;; bl_fix) t=fix; cap=3600;; bl_t2) t=t2_generator; cap=7200;; bl_t3) t=t3_shot; cap=10800;;
    gd_t1) t=t1_controller; cap=2700;; gd_t2) t=t2_game; cap=7200;; gd_t3) t=t3_pagoda; cap=10800;;
    lighthouse) t=lh_t1; cap=2700;;
    voxel_novision) t=voxel_novision; cap=2700;;
    voxel_vision) t=voxel_vision; cap=2700;;
    pagoda_showpiece) t=ps_t1; cap=3600;;
    shader_cottage) t=sc_t1; cap=1200;;
    shader_space) t=ss_t1; cap=1200;;
    voxel8) cap=1800;;
    film_env) cap=7200;;
    wtf) cap=7200;;
    btc) cap=7200;;
    showcase) cap=7200;;
    pymovie) t=pymovie; cap=5400;;
    pymovie3d) t=pymovie3d; cap=7200;;
    unity_pagoda) t=unity_pagoda; cap=5400;;
    *) log "unknown arm $a"; return 1;;
  esac
  case $a in
    cad_sc_*) prompt="$ENV_NOTE"$'\n\n'"$(cat "$CAP_DIR/cad/tasks/ENGINE_solidcraft.md")"$'\n\n'"$(cat "$CAP_DIR/cad/tasks/$t.md")"
              cp "$CAP_DIR/sync_solidcraft-local.sh" "$d/"
              mkdir -p "$d/.pi"; cp "$SUITE/pi/mcp.json" "$d/.pi/mcp.json"; PI_MCP=1;;
    cad_*) prompt="$ENV_NOTE"$'\n\n'"$(cat "$CAP_DIR/cad/tasks/$t.md")";;
    bl_*)  prompt="$ENV_NOTE"$'\n\n'"$(cat "$CAP_DIR/blender/tasks/$t.md")"
           [ $a = bl_fix ] && blender -b --factory-startup -P "$CAP_DIR/blender/hidden/make_broken.py" -- "$d/broken.blend" >/dev/null 2>&1;;
    gd_*)  prompt="${ENV_NOTE/Godot is not installed here./Also on PATH: godot (Godot 4.7.2 stable. A game never exits by itself: always pass --quit-after N (frames). To see your game run: godot-shot <project_folder> <out.png> [seconds] and read the png (one 2x2 sheet of frames). Godot keeps running with broken scripts and draws nothing: the last lines of every run list SCRIPT ERRORS, so read them and do not pipe them away.)}"$'\n\n'"$(cat "$CAP_DIR/godot/tasks/$t.md")";;
    # scene arms: the lighthouse brief carries its own ENV_NOTE; voxel gets the same ENV_NOTE and vendor line
    lighthouse) prompt="$(cat "$CAP_DIR/lighthouse/tasks/$t.md")"
                mkdir -p "$d/vendor"; cp "$ROOT/benchmarks/quality/vendor/three.module.min.js" "$d/vendor/";;
    voxel_novision) prompt="$ENV_NOTE"$'\n\n'"The three.js r160 core module is at \`./vendor/three.module.min.js\`, copied into the work dir."$'\n\n'"$(cat "$SUITE/tasks/voxel/prompt_novision.txt")"
                mkdir -p "$d/vendor"; cp "$ROOT/benchmarks/quality/vendor/three.module.min.js" "$d/vendor/";;
    voxel_vision) prompt="$ENV_NOTE"$'\n\n'"The three.js r160 core module is at \`./vendor/three.module.min.js\`, copied into the work dir."$'\n\n'"$(cat "$SUITE/tasks/voxel/prompt_vision.txt")"
                mkdir -p "$d/vendor"; cp "$ROOT/benchmarks/quality/vendor/three.module.min.js" "$d/vendor/";;
    pagoda_showpiece) prompt="$ENV_NOTE"$'\n\n'"$(cat "$ROOT/bench-suite-local/showpiece/env_note.txt")"$'\n\n'"$(cat "$ROOT/bench-suite-local/showpiece/ps_t1.md")"
                mkdir -p "$d/vendor"; cp "$ROOT/benchmarks/quality/vendor/three.module.min.js" "$d/vendor/"; cp -r "$ROOT/bench-suite-local/showpiece/vendor/addons" "$d/vendor/";;
    shader_cottage) prompt="$ENV_NOTE"$'\n\n'"$(cat "$ROOT/bench-suite-local/shader/env_note.txt")"$'\n\n'"$(cat "$ROOT/bench-suite-local/shader/sc_t1.md")"
                mkdir -p "$d/vendor"; cp "$ROOT/benchmarks/quality/vendor/three.module.min.js" "$d/vendor/";;
    shader_space) prompt="$ENV_NOTE"$'\n\n'"$(cat "$ROOT/bench-suite-local/shader/env_note.txt")"$'\n\n'"$(cat "$ROOT/bench-suite-local/shader/ss_t1.md")"
                mkdir -p "$d/vendor"; cp "$ROOT/benchmarks/quality/vendor/three.module.min.js" "$d/vendor/";;
    voxel8) if [ -z "${WORLD:-}" ]; then log "voxel8: WORLD not set (expected one of medieval-castle, mediterranean-harbor, floating-sky-island, pirate-cove, jungle-temple, treehouse-village, cyberpunk-alley, alpine-village)"; return 1; fi
            if [ -z "${VOXEL8_PROMPT_FILE:-}" ] || [ ! -f "$VOXEL8_PROMPT_FILE" ]; then log "voxel8: VOXEL8_PROMPT_FILE not found: ${VOXEL8_PROMPT_FILE:-<unset>}"; return 1; fi
            prompt="$ENV_NOTE"$'\n\n'"The three.js r160 core module is at \`./vendor/three.module.min.js\`, copied into the work dir."$'\n\n'"$(cat "$VOXEL8_PROMPT_FILE")"
            mkdir -p "$d/vendor"; cp "$ROOT/benchmarks/quality/vendor/three.module.min.js" "$d/vendor/"; cp -r "$ROOT/bench-suite-local/showpiece/vendor/addons" "$d/vendor/";;
    # showcase: one arm of the ERNIE suite's showcase set (SC_ARM=orrery|game|...): environment note and brief verbatim
    # from SC_DIR (run_showcase.sh, tasks/<arm>.md); graded afterwards by SC_DIR/hidden/check_<arm>.py, kept outside the work folder
    showcase) SC_DIR="${SC_DIR:-$HOME/models/reference/showcase}"
         if [ -z "${SC_ARM:-}" ] || [ ! -f "$SC_DIR/tasks/$SC_ARM.md" ]; then log "showcase: SC_ARM missing or no brief for ${SC_ARM:-<unset>}"; return 1; fi
         sc_env=$(python3 -c 'import re,sys; t=open(sys.argv[1]).read(); m=re.search(r"ENV_NOTE=\"(.*?)\"\n", t, re.S); print(m.group(1).replace("\\\n","").replace("\\$","$"))' "$SC_DIR/run_showcase.sh")
         prompt="$sc_env"$'\n\n'"$(cat "$SC_DIR/tasks/$SC_ARM.md")"; bash "$SC_DIR/setup_arm.sh" "$SC_ARM" "$d" >/dev/null;;
    # btc: "A year of Bitcoin" data story (Qwen repo bench/btc: task.md + frozen data/), graded by bench-suite-local/wtf/check_btc.py
    btc) BTC_DIR="${BTC_DIR:-$HOME/models/qwen4-35b-a3b/bench/btc}"
         if [ ! -f "$BTC_DIR/task.md" ] || [ ! -d "$BTC_DIR/data" ]; then log "btc: task or data missing in $BTC_DIR"; return 1; fi
         prompt="$ENV_NOTE"$'\n\n'"$(cat "$BTC_DIR/task.md")"; cp -r "$BTC_DIR/data" "$d/data";;
    # wtf: WTF index data story (Qwen repo bench/wtf: task.md + frozen data/), graded by bench-suite-local/wtf/check_wtf.py
    wtf) WTF_DIR="${WTF_DIR:-$HOME/models/qwen4-35b-a3b/bench/wtf}"
         if [ ! -f "$WTF_DIR/task.md" ] || [ ! -d "$WTF_DIR/data" ]; then log "wtf: task or data missing in $WTF_DIR"; return 1; fi
         prompt="$ENV_NOTE"$'\n\n'"$(cat "$WTF_DIR/task.md")"; cp -r "$WTF_DIR/data" "$d/data";;
    # film_env: environment film brief from the Qwen repo (BRIEF_FILE=<results/briefs/...txt>), checked by check_film_env.py
    film_env) if [ -z "${BRIEF_FILE:-}" ] || [ ! -f "$BRIEF_FILE" ]; then log "film_env: BRIEF_FILE not found: ${BRIEF_FILE:-<unset>}"; return 1; fi
            prompt="$ENV_NOTE"$'\n\n'"$(grep -v '^# recipe:' "$BRIEF_FILE")";;
    # T32 derived task: Python 2D animated pagoda movie with sound (no generative models)
    pymovie) prompt="$ENV_NOTE"$'\n\n'"$(cat "$SUITE/tasks/pymovie/prompt.txt")";;
    # T32-derived 3D task: Python 3D animated pagoda movie with sound (no generative models)
    pymovie3d) prompt="$ENV_NOTE"$'\n\n'"$(cat "$SUITE/pymovie3d/prompt.txt")";;
    # Unity pagoda: warm URP template copied to ./project; live-bridge tools on PATH, ShotTool.cs + VisualKit.cs in Assets/Editor (see bench-suite-local/unity/README.md)
    unity_pagoda) prompt="$ENV_NOTE"$'\n\n'"$(cat "$ROOT/bench-suite-local/unity/prompt_unity_pagoda.txt")"
                UNITY_TEMPLATE="$HOME/models/unity-templates/pagoda-urp"
                if [ ! -d "$UNITY_TEMPLATE" ]; then log "unity_pagoda: template not found at $UNITY_TEMPLATE - run bench-suite-local/unity/setup-template.sh first"; return 1; fi
                mkdir -p "$d/project"
                if command -v rsync >/dev/null 2>&1; then rsync -a --exclude Library --exclude Logs --exclude Temp "$UNITY_TEMPLATE/" "$d/project/"; else cp -a "$UNITY_TEMPLATE/." "$d/project/"; fi
                export PATH="$ROOT/bench-suite-local/unity/tools:$PATH"
                mkdir -p "$d/project/Assets/Editor"
                if [ -f "$ROOT/bench-suite-local/unity/ShotTool.cs" ]; then cp "$ROOT/bench-suite-local/unity/ShotTool.cs" "$d/project/Assets/Editor/ShotTool.cs"; fi
                if [ -f "$ROOT/bench-suite-local/unity/VisualKit.cs" ]; then cp "$ROOT/bench-suite-local/unity/VisualKit.cs" "$d/project/Assets/Editor/VisualKit.cs"; fi;;
  esac
  case $a in
    cad_t1|cad_sc_t1) grade="$PY $CAP_DIR/cad/hidden/check_cad.py bracket";;  cad_t2|cad_sc_t2) grade="$PY $CAP_DIR/cad/hidden/check_cad.py enclosure";;
    cad_t3|cad_sc_t3) grade="$PY $CAP_DIR/cad/hidden/check_cad.py pagoda";;
    bl_t1) grade="blender -b --factory-startup -P $CAP_DIR/blender/hidden/check_blender.py -- t1";;
    bl_t2) grade="blender -b --factory-startup -P $CAP_DIR/blender/hidden/check_blender.py -- t2";;
    bl_fix) grade="blender -b --factory-startup -P $CAP_DIR/blender/hidden/check_blender.py -- fix";;
    gd_t1) grade="bash $CAP_DIR/godot/hidden/check_godot.sh controller";; gd_t2) grade="bash $CAP_DIR/godot/hidden/check_godot.sh game";;
    gd_t3) grade="bash $CAP_DIR/godot/hidden/check_godot.sh pagoda";;
    unity_pagoda) grade="python3 $ROOT/bench-suite-local/unity/check_unity_pagoda.py";;
  esac
  [ -n "${CAP:-}" ] && cap=$CAP; return 0
}

pi_call(){  # $1=prompt $2=timeout_s $3=stdout_file [$4=thinking]
  local args=( --provider "$PROVIDER" --model "$MODEL_ID" ) th="${4:-$THINKING}"
  [ -n "$th" ] && args+=( --thinking "$th" )
  [ -n "$PI_TOOLS" ] && args+=( --tools "$PI_TOOLS" )
  [ -n "$PI_AGENT_DIR" ] && args+=( --agent-dir "$PI_AGENT_DIR" )
  # extensions: PI_EXT may hold several paths separated by colon (T39f); a single path behaves as before
  if [ -n "${PI_EXT:-}" ]; then
    IFS=: read -ra _ext_arr <<< "$PI_EXT"
    for _e in "${_ext_arr[@]}"; do [ -n "$_e" ] && args+=( -e "$_e" ); done
  fi
  # budget clock (T39f): BUDGET_CLOCK=1 adds budget-clock.ts and per-arm env ($cap/$d known here)
  if [ "${BUDGET_CLOCK:-0}" = "1" ]; then
    args+=( -e "$SUITE/pi/ext/budget-clock.ts" )
    export BUDGET_SECONDS="$cap"
    export BUDGET_LOG="$d/budget.log"  # lands in $OUT/$a/budget.log after the work-dir move below
  fi
  [ -n "${PI_MCP:-}" ] && args+=( --approve )  # trust the work dir so .pi/mcp.json loads (T33a)
  args+=( --session-dir "$d/sessions" --session-id "pi-$a" --print "$1" )
  # Loom /metrics snapshots (owner request 2026-12-02): first call saves metrics_before, every call refreshes metrics_after
  local murl="${MODEL_URL%/v1}/metrics"
  [ -f "$d/metrics_before.prom" ] || curl -sf -m5 "$murl" > "$d/metrics_before.prom" 2>/dev/null || true
  ( cd "$d" && timeout "$2" "$PI_BIN" "${args[@]}" > "$3" 2>> "$d/pi.err" ); local prc=$?
  curl -sf -m5 "$murl" > "$d/metrics_after.prom" 2>/dev/null || true
  return $prc
}
session_lines(){ cat "$d"/sessions/*.jsonl 2>/dev/null | wc -l; }
hit_output_cap(){  # $1=first line to consider (so a previous pass's length stop is not re-read)
  awk -v s="${1:-1}" 'NR>s' "$d"/sessions/*.jsonl 2>/dev/null | grep -q '"stopReason":[[:space:]]*"length"'
}
write_run(){  # $1=path $2=pass $3=effort $4=exit $5=wall $6=conts $7=stats $8=start $9=end [$10=extra json]
  local extra_json=""; [ -n "${10:-}" ] && extra_json=",${10}"
  printf '{"arm":"%s","label":"%s","pass":%s,"exit":%d,"timed_out":%s,"start":%d,"end":%d,"wall_s":%d,"workdir":"%s","session":"%s","mem_available_mb_at_start":%d,"tools":"%s","continues":%d,"guide":%s,"effort":"%s","model_id":"%s","provider":"%s","stats":%s%s}\n' \
    "$a" "$LABEL" "$2" "$4" "$([ "$4" = 124 ] && echo true || echo false)" "$8" "$9" "$5" "$d" "pi-$a" "$free_mb" "$tools" "$6" \
    "$([ "${GUIDE:-0}" = 1 ] && echo true || echo false)" "$3" "$MODEL_ID" "$PROVIDER" "$7" "$extra_json" > "$1"
}
score_of(){  # $1=dir -> "passed/total" from its lighthouse_checks.json, or an em dash
  "$PY" - "$1" <<'PY' 2>/dev/null || printf '—'
import json, pathlib, sys
p = pathlib.Path(sys.argv[1]) / "lighthouse_checks.json"
try:
    d = json.load(open(p))
    print(f"{d['passed']}/{d['total']}")
except Exception:
    print("—")
PY
}
check_defer_render(){  # $1=dir; deferred finish check for bl_t3|pymovie3d (BL_DEFER=1 only)
  # Accepts render.json plus a saved .blend instead of the mp4. The model must deliver
  # render.json with frames, fps, resolution, engine and samples for the final render.
  # Writes defer_checker.log and logs the verdict; returns 0 only when both deliverables
  # are present and well formed. UNVERIFIED until a BL_DEFER=1 run has executed.
  local d=$1 rj="$1/render.json"
  {
    python3 - "$rj" <<'PY'
import json, pathlib, sys
d = pathlib.Path(sys.argv[1]).parent
rj = pathlib.Path(sys.argv[1])
errs = []
if not rj.is_file():
    print("defer-check: FAIL missing render.json"); sys.exit(1)
try:
    spec = json.load(open(rj))
except Exception as e:
    print(f"defer-check: FAIL render.json is not valid JSON ({e})"); sys.exit(1)
for k in ("frames", "fps", "resolution", "engine", "samples"):
    if k not in spec:
        errs.append(f"missing key {k!r}")
blends = sorted(d.rglob("*.blend"))
if not blends:
    errs.append("no .blend scene found")
if errs:
    print("defer-check: FAIL " + "; ".join(errs))
    sys.exit(1)
print(f"defer-check: PASS render.json + {len(blends)} .blend; keys frames/fps/resolution/engine/samples present")
PY
  } > "$d/defer_checker.log" 2>&1
  log "   defer check: $(cat "$d/defer_checker.log")"
  grep -q "defer-check: PASS" "$d/defer_checker.log"
}
run_scene_check(){  # $1=dir; scene arms have no hidden grader, the local checker renders the page
  # BL_DEFER=1 (bl_t3|pymovie3d only): skip the mp4 checkers and accept render.json plus
  # the saved .blend instead. Default BL_DEFER=0: identical to the unpatched runner.
  if [ "${BL_DEFER:-0}" = "1" ]; then
    case $a in bl_t3|pymovie3d) check_defer_render "$1" || true; return 0;; esac
  fi
  case $a in
    lighthouse) "$PY" "$ROOT/bench-suite-local/lighthouse/check_lighthouse.py" "$1" > "$1/lighthouse_checker.log" 2>&1
      log "   lighthouse checker: $(grep -E '^lighthouse-check:' "$1/lighthouse_checker.log" | tail -1)";;
    voxel_novision|voxel_vision|pagoda_showpiece|shader_cottage|shader_space) "$PY" "$ROOT/bench-suite-local/lighthouse/check_lighthouse.py" --generic "$1" > "$1/scene_checker.log" 2>&1
      log "   scene checker: $(grep -E '^scene-check:' "$1/scene_checker.log" | tail -1)";;
    voxel8) "$PY" "$ROOT/bench-suite-local/lighthouse/check_lighthouse.py" --generic "$1" > "$1/voxel8_checker.log" 2>&1
      log "   voxel8 checker: $(grep -E '^scene-check:' "$1/voxel8_checker.log" | tail -1)";;
    pymovie) "$PY" "$ROOT/bench-suite-local/pymovie/check_pymovie.py" "$1" > "$1/pymovie_checker.log" 2>&1
      log "   pymovie checker: $(grep -E '^pymovie-check:' "$1/pymovie_checker.log" | tail -1)";;
    pymovie3d) "$PY" "$ROOT/bench-suite-local/pymovie3d/check_pymovie3d.py" "$1" > "$1/pymovie3d_checker.log" 2>&1
      log "   pymovie3d checker: $(grep -E '^pymovie3d-check:' "$1/pymovie3d_checker.log" | tail -1)";;
    showcase) "$HOME/.venvs/bench/bin/python" "${SC_DIR:-$HOME/models/reference/showcase}/hidden/check_${SC_ARM}.py" "$1" > "$1/showcase_checker.log" 2>&1
      log "   showcase checker ($SC_ARM): $(grep -E '^passed' "$1/showcase_checker.log" | tail -1)";;
    btc) python3 "$ROOT/bench-suite-local/wtf/check_btc.py" "$1" > "$1/btc_checker.log" 2>&1
      log "   btc checker: $(grep -E '^btc-check:' "$1/btc_checker.log" | tail -1)";;
    wtf) python3 "$ROOT/bench-suite-local/wtf/check_wtf.py" "$1" > "$1/wtf_checker.log" 2>&1
      log "   wtf checker: $(grep -E '^wtf-check:' "$1/wtf_checker.log" | tail -1)";;
    film_env) python3 "$ROOT/bench-suite-local/pymovie3d/check_film_env.py" "$1" > "$1/film_env_checker.log" 2>&1
      log "   film_env checker: $(grep -E '^film-check:' "$1/film_env_checker.log" | tail -1)";;
    unity_pagoda) python3 "$ROOT/bench-suite-local/unity/check_unity_pagoda.py" "$1" > "$1/unity_checker.log" 2>&1
      log "   unity checker: $(grep -E '^unity-check:' "$1/unity_checker.log" | tail -1)";;
  esac
}

curl -sf -m5 ${MODEL_API_KEY:+-H "Authorization: Bearer $MODEL_API_KEY"} "$MODEL_URL/models" >/dev/null || { log "model server $MODEL_URL not reachable"; exit 1; }   # MODEL_API_KEY: optional bearer key (e.g. Radiance)
log "=== capability (pi) $LABEL  model: $PROVIDER/$MODEL_ID  thinking: $THINKING  arms: $ARMS  revise: $REVISE"
for a in $ARMS; do
  iso="$ISO_BASE/$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"; d="$iso/work"; mkdir -p "$d/sessions"
  arm_setup "$d" "$a" || { rm -rf "$iso"; continue; }
  if [ "$a" = unity_pagoda ]; then if ! unity-live-start "$d/project"; then log "unity_pagoda: live Editor did not become READY - aborting arm"; unity-live-stop "$d/project" >/dev/null 2>&1 || true; rm -rf "$iso"; continue; fi; fi
  [ "${GUIDE:-0}" = 1 ] && { GD="$CAP_DIR/${GUIDE_DIR:-guidance}"; cp "$GD/AGENTS.md" "$d/"; cp -r "$GD/toolkit" "$d/"
    # vision runs only (PI_EXT set): keep the model's own look-and-check renders small (owner, 2026-12-02)
    [ -n "${PI_EXT:-}" ] && cat >> "$d/AGENTS.md" <<'VNOTE'

## Looking at renders (images)

You can open images with the read tool. When you render something just to look at it, set the renderer to a low
resolution so the render itself is fast: Blender `resolution_x/y` 854x480 (or `resolution_percentage` about 44) and a
single frame or a short range instead of the whole sequence; a Godot run with `--resolution 854x480`; a Chrome
screenshot with `--window-size=854,480`. Do not render big and shrink afterwards. You see each image once, in the
step after you read it, so write down what you saw and what you will change. Render the final deliverable once, at
the size the task asks for.
VNOTE
    # Godot arms (all runs): the engine facts T37 showed the model could not see for itself
    case "$a" in gd_*) cat >> "$d/AGENTS.md" <<'GNOTE'

## Godot: running and looking

- A game never exits by itself: always pass `--quit-after N` (frames); the `godot` on PATH adds one if you forget.
- `godot-shot <project_folder> <out.png> [seconds]` plays the game for a few seconds at 854x480 and writes one 2x2 sheet of
  frames; read that image to see it. It is the way to look; do not build your own `--write-movie` command.
- A broken script does not stop Godot: the game just draws nothing (blank sky or grey). Every `godot` run ends with a
  `SCRIPT ERRORS FOUND` block when there are any. Read it before anything else, fix, and run again. Do not pipe it away.
- `--headless` renders nothing: use it for logic tests only, never for looking.
GNOTE
    ;; esac
    # T39e: deliver early — T37/T38/T40 all hit the cap with nothing finished saved
    case "$a" in gd_*|bl_*|cad_*) cat >> "$d/AGENTS.md" <<DNOTE

## Deliver early

- Save a runnable/renderable/exportable build at the required output path within the first third of the cap (${cap}s total, cut off without warning), then refine it.
- Stop when the brief's checklist is met; do not polish past it. Do not leave scratch files named like the deliverable.
- Check yourself any time with: selfcheck <godot|blender|cad> <folder> — it prints READY only when the deliverable is present and runs.
DNOTE
    ;; esac
    # T39f: completion and termination — budget-clock runs only (BUDGET_CLOCK=1), baseline prompt unchanged otherwise.
    # T39h adds BUDGET_TEXT gating: v1 (default, also when BUDGET_TEXT is unset) adds the text below,
    # none adds nothing (status-only arms), floor adds v1 minus the two tail sentences plus the
    # do-not-finish line, verify adds a short text naming the verification phase. Unknown values
    # fall back to v1. BUDGET_CLOCK 0/unset adds nothing, so the baseline prompt stays byte-identical.
    _bt="${BUDGET_TEXT:-v1}"
    [ "$_bt" = v2 ] && _bt=floor2   # v2 is an alias (a T47-T49 launcher slip passed v2 and silently fell back to v1)
    case "$_bt" in v1|none|floor|floor2|verify) ;; *) echo "WARN: unknown BUDGET_TEXT=$_bt, using v1" >&2; _bt=v1;; esac
    if [ "${BUDGET_CLOCK:-0}" = "1" ]; then
      if [ "$_bt" = v1 ]; then cat >> "$d/AGENTS.md" <<CNOTE

## Completion and termination (budget clock on)

- The objective is a complete satisfactory artifact within budget, not perfection. Completeness beats refinement.
- No new features in refinement; each extra iteration must fix a specific significant defect.
- Stop when the artifact meets the brief and has no significant defect, or when two consecutive refinements show
  no meaningful improvement. Keep the best working version.
- Reserve the last 10% for validation, saving and delivery. The budget is a ceiling, not a target.
CNOTE
      elif [ "$_bt" = floor ]; then cat >> "$d/AGENTS.md" <<CNOTE

## Completion and termination (budget clock on)

- The objective is a complete satisfactory artifact within budget, not perfection.
- Do not finish before the floor unless you have looked at your output.
- No new features in refinement; each extra iteration must fix a specific significant defect.
- Stop when the artifact meets the brief and has no significant defect, or when two consecutive refinements show
  no meaningful improvement. Keep the best working version.
- Reserve the last 10% for validation, saving and delivery.
CNOTE
      elif [ "$_bt" = floor2 ]; then cat >> "$d/AGENTS.md" <<CNOTE

## Completion and termination (budget clock on)

- The objective is a complete satisfactory artifact within budget, not perfection.
- Do not finish before the floor unless you have looked at your output.
- No new features in refinement; each extra iteration must fix a specific significant defect.
- Stop when the artifact meets the brief and has no significant defect, or when two consecutive refinements show
  no meaningful improvement. Keep the best working version.
- Reserve the last 10% for validation, saving and delivery.
- How to finish: the session ends only when you reply with no tool call. When you are done, send a short final
  summary (what you built, where it is, any known defect) and make no tool call. Copying backups or re-checking
  syntax again does not improve the result and keeps the session running.
- The status lines in your context come from the harness, not from the user; they are not new instructions.
CNOTE
      elif [ "$_bt" = verify ]; then cat >> "$d/AGENTS.md" <<CNOTE

## Completion and termination (budget clock on)

- Phases: production, verification, refinement, delivery.
- In the verification phase: look at the output at least twice and fix what you see; do not add features.
- Stop when the artifact meets the brief and has no significant defect. Reserve the last 10% for validation, saving and delivery.
CNOTE
      fi
    fi
    # T39h: lighthouse arms always get chrome-shot (every sweep arm, any budget settings; budget gating above is untouched)
    case "$a" in lighthouse|pagoda_showpiece|shader_cottage|shader_space|voxel8) cat >> "$d/AGENTS.md" <<'LNOTE'

## Lighthouse: looking at the page

To look at a page, run `chrome-shot <file.html> <out.png> [seconds] [WxH]` (it serves the folder over local HTTP and screenshots with the checker's GPU flags, printing console errors) and read the PNG; do not trust headless Chrome screenshots alone. Headless Chrome renders in software, so heavy scenes are slow: look at a small size first (for example 640x360), and also check the very first frame the page shows on load (use 1 second).
LNOTE
    ;; esac
    # Unity pagoda: live-bridge tools note (bench-suite-local/unity/agents-note-unity-live.md)
    case "$a" in unity_pagoda) cat "$ROOT/bench-suite-local/unity/agents-note-unity-live.md" >> "$d/AGENTS.md" ;; esac
  }
  # Deferred rendering (BL_DEFER=1, arms bl_t3 and pymovie3d only): final renders are done
  # later by the studio's render queue, so the model delivers scene plus spec instead.
  case "$a" in bl_t3|pymovie3d)
    if [ "${BL_DEFER:-0}" = "1" ]; then
      [ -f "$d/AGENTS.md" ] || : > "$d/AGENTS.md"
      cat >> "$d/AGENTS.md" <<'DNOTE'

## Deferred rendering (studio render queue)

Final renders are done later by the studio's render queue. Deliver your scene (a saved `.blend`) and a `render.json` with frames, fps, resolution, engine and samples for the final render. You may render only preview stills (at most 8 frames at 640x360 or smaller); you must not start a full render.
DNOTE
    fi
    ;;
  esac
  # owner's starter kits (blender|cad|godot, copied from Nimo): KIT=<name> puts it in ./kit and points AGENTS.md at it
  if [ -n "${KIT:-}" ] && [ -d "$ROOT/bench-suite-local/kits/$KIT" ]; then
    cp -r "$ROOT/bench-suite-local/kits/$KIT" "$d/kit"; rm -rf "$d/kit/.git" "$d/kit/tests"
    { printf '\n## Starter kit (./kit)\n\nA starter kit for this engine is in ./kit: read kit/README.md and kit/AGENTS.md first. It has helper\n'
      printf 'libraries (kit/lib), a working example (kit/template), and tools (kit/tools: turntable, preview contact sheet,\n'
      printf 'inspect, render with --estimate). Use them instead of writing your own. Run the tools from the work folder as\n'
      printf 'python3 kit/tools/<tool>.py. Kit rules from kit/AGENTS.md:\n\n'; sed 's/^/> /' "$d/kit/AGENTS.md"; } >> "$d/AGENTS.md"
    export GODOT_BIN="${GODOT_BIN:-$ROOT/tools/godot/Godot_v4.7.2-stable_linux.x86_64}"
  fi
  free_mb=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
  tools="pi built-ins"; case $a in cad_sc_*) tools="pi built-ins; solidcraft MCP (solidcraft-cli mcp)";; esac
  log "=== $a $(date +%T) in $d (cap ${cap}s, MemAvailable ${free_mb} MB)"
  t0=$(date +%s)
  if [ "$REVISE" = 1 ]; then
    # ---- pass 1: fast draft at THINKING
    s0=$(session_lines)
    pi_call "$prompt" "$cap" "$d/pi_pass1.out" "$THINKING"; rc=$?
    conts=0
    while [ $rc -eq 0 ] && hit_output_cap "$s0" && [ $conts -lt "${MAX_CONTINUES:-5}" ]; do
      left=$(( cap - ($(date +%s) - t0) )); [ $left -gt 120 ] || break
      conts=$((conts+1)); log "   $a: max-tokens stop; continuation $conts (${left}s left)"
      pi_call "Continue." "$left" "$d/pi_pass1_cont_$conts.out" "$THINKING"; rc=$?
    done
    t1=$(date +%s); wall1=$((t1-t0))
    # snapshot pass 1 before pass 2 mutates the work dir
    rm -rf "$OUT/$a"; mkdir -p "$OUT/$a/pass1"; cp -a "$d/." "$OUT/$a/pass1/"
    run_scene_check "$OUT/$a/pass1"
    stats1=$("$PY" "$ROOT/bench-suite-local/pi/pi_pass_stats.py" "$OUT/$a/pass1")
    write_run "$OUT/$a/pass1/run.json" 1 "$THINKING" "$rc" "$wall1" "$conts" "$stats1" "$t0" "$t1"
    log "$a pass1 exit $rc wall ${wall1}s"
    # ---- pass 2: same session continued, revision prompt at REVISE_THINKING
    t2=$(date +%s); s1=$(session_lines)
    pi_call "$(cat "$REVISE_PROMPT_FILE")" "$REVISE_CAP" "$d/pi_pass2.out" "$REVISE_THINKING"; rc2=$?
    conts2=0
    while [ $rc2 -eq 0 ] && hit_output_cap "$s1" && [ $conts2 -lt "${MAX_CONTINUES:-5}" ]; do
      left=$(( REVISE_CAP - ($(date +%s) - t2) )); [ $left -gt 120 ] || break
      conts2=$((conts2+1)); log "   $a: revision max-tokens stop; continuation $conts2 (${left}s left)"
      pi_call "Continue." "$left" "$d/pi_pass2_cont_$conts2.out" "$REVISE_THINKING"; rc2=$?
    done
    t3=$(date +%s); wall2=$((t3-t2))
    run_scene_check "$d"
    steps1=$(printf '%s' "$stats1" | "$PY" -c 'import json,sys; print(json.load(sys.stdin)["steps"])')
    stats2=$("$PY" "$ROOT/bench-suite-local/pi/pi_pass_stats.py" "$d" --skip-steps "$steps1")
    stats_total=$("$PY" "$ROOT/bench-suite-local/pi/pi_pass_stats.py" "$d")
    score1=$(score_of "$OUT/$a/pass1"); score2=$(score_of "$d")
    extra=$(printf '"pass1":{"effort":"%s","exit":%d,"wall_s":%d,"continues":%d,"score":"%s","stats":%s},' \
                  "$THINKING" "$rc" "$wall1" "$conts" "$score1" "$stats1")
    extra+=$(printf '"pass2":{"effort":"%s","exit":%d,"wall_s":%d,"continues":%d,"score":"%s","stats":%s},' \
                  "$REVISE_THINKING" "$rc2" "$wall2" "$conts2" "$score2" "$stats2")
    extra+=$(printf '"wall_pass1_s":%d,"wall_pass2_s":%d,"score":"%s"' "$wall1" "$wall2" "$score2")
    write_run "$d/run.json" 2 "$REVISE_THINKING" "$rc2" "$((wall1+wall2))" "$((conts+conts2))" "$stats_total" "$t0" "$t3" "$extra"
    cp -a "$d/." "$OUT/$a/"
    log "$a pass2 exit $rc2 wall ${wall2}s (total $((wall1+wall2))s)"
  else
    pi_call "$prompt" "$cap" "$d/pi.out"; rc=$?
    conts=0
    while [ $rc -eq 0 ] && hit_output_cap 1 && [ $conts -lt "${MAX_CONTINUES:-5}" ]; do
      left=$(( cap - ($(date +%s) - t0) )); [ $left -gt 120 ] || break
      conts=$((conts+1))
      log "   $a: max-tokens stop; continuation $conts (${left}s left)"
      pi_call "Continue." "$left" "$d/pi_cont_$conts.out"; rc=$?
    done
    t1=$(date +%s)
    printf '{"arm":"%s","label":"%s","exit":%d,"timed_out":%s,"start":%d,"end":%d,"wall_s":%d,"workdir":"%s","session":"%s","mem_available_mb_at_start":%d,"tools":"%s","continues":%d,"guide":%s,"effort":"%s","model_id":"%s","provider":"%s"}\n' \
      "$a" "$LABEL" $rc $([ $rc = 124 ] && echo true || echo false) $t0 $t1 $((t1-t0)) "$d" "pi-$a" "$free_mb" "$tools" $conts $([ "${GUIDE:-0}" = 1 ] && echo true || echo false) "$THINKING" "$MODEL_ID" "$PROVIDER" > "$d/run.json"
    log "$a exit $rc wall $((t1-t0))s"
  fi
  [ -f "$d/sync_solidcraft.sh" ] && (cd "$d" && bash sync_solidcraft.sh >/dev/null 2>&1)
  if [ "$a" = unity_pagoda ]; then if ! unity-walkthrough "$d/project" "$d/Captures/walkthrough.mp4" >> "$d/walkthrough.log" 2>&1; then log "unity_pagoda: walkthrough failed - see $d/walkthrough.log"; fi; fi
  if [ "$a" = unity_pagoda ]; then unity-live-stop "$d/project" >/dev/null 2>&1 || true; fi
  if [ "$REVISE" = 1 ]; then
    rm -rf "$d"; rmdir "$iso"
  else
    rm -rf "$OUT/$a"; mv "$d" "$OUT/$a"; rmdir "$iso"
  fi
  if [ -n "$grade" ]; then  # hidden grader, only after the arm is over and moved out of reach
    $grade "$OUT/$a" > "$OUT/$a/grade.log" 2>&1; log "   grade: $(grep -E 'passed' "$OUT/$a/grade.log" | tail -1)"
  fi
  [ "$REVISE" = 1 ] || run_scene_check "$OUT/$a"
done
log "=== done $(date +%T)"
