#!/usr/bin/env bash
# Check a running "custom Inkling on Loom" endpoint and, with --full, run one lighthouse arm.
#
#   bash kit/bench/check-install.sh            # quick: liveness, 96+ token reply, one tool call,
#                                             #        decode speed vs a floor, TTFT, red/blue vision
#   bash kit/bench/check-install.sh --full     # adds the lighthouse arm (pi or DSH) + 8-check checker
#
# Reuses the project's own tooling: benchmarks/compare.py (speed + vision),
# bench-suite-local/lighthouse/check_lighthouse.py (scene checker), bench-suite-local/run_pi.sh
# and bench-suite-local/capability/run_capability.sh (the arm). No new renderer or speed harness.
#
# Env:   INKLING_URL   endpoint base without /v1 (default http://127.0.0.1:8094)
#        MIN_TOK_S    decode floor in tok/s (default 100)
#        OUT          output dir (default benchmarks/results/kit-check-<timestamp>)
#        HARNESS      pi|dsh for --full (default pi)
#        THINKING     pi thinking level for --full (default low)
#        CAP          arm cap in seconds for --full (default 900)
#        PI_BIN       pi binary for --full (default tools/pi-1.7.0/node_modules/.bin/pi)
# Args:  --full
#        --device-note <text>   target label printed in the copy-paste result block
#                              (paste that row into kit/TARGETS.md)
# Reference printed by this script: 109 tok/s and 0.414 s TTFT on the R9700 production build
# (2K shape, E013); lighthouse 147 s / 34 steps / 14,033 output tokens / 8-8 for pi + stacked
# Coder (docs/notes/T27-NOTES.md). Those are one machine's numbers, not a promise for yours.
set -u
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd); cd "$ROOT"
BASE=${INKLING_URL:-http://127.0.0.1:8094}
URL="$BASE/v1"
MIN_TOK_S=${MIN_TOK_S:-100}
OUT=${OUT:-$ROOT/benchmarks/results/kit-check-$(date +%Y%m%d-%H%M%S)}
FULL=0; DEVICE_NOTE=""
while [[ $# -gt 0 ]]; do
  case $1 in
    --full) FULL=1 ;;
    --device-note) DEVICE_NOTE=${2:-}; shift ;;
    --device-note=*) DEVICE_NOTE=${1#*=} ;;
    *) printf 'unknown argument: %s (use --full or --device-note <text>)\n' "$1" >&2; exit 2 ;;
  esac
  shift
done
HARNESS=${HARNESS:-pi}; THINKING=${THINKING:-low}; CAP=${CAP:-900}
mkdir -p "$OUT"
pass=0; fail=0; failed=()
ok(){ printf 'PASS  %s\n' "$*"; pass=$((pass+1)); }
bad(){ printf 'FAIL  %s  -- %s\n' "$1" "${2:-}"; fail=$((fail+1)); failed+=("$1"); }
ref(){ printf 'REF   %s\n' "$*"; }

echo "== quick check: $URL (base $BASE)${DEVICE_NOTE:+  target: $DEVICE_NOTE}"
models=$(curl -sf -m 10 "$URL/models") || { bad "server answers /v1/models" "curl failed"; echo; echo "passed $pass, failed $fail"; exit 1; }
MODEL_ID=$(printf '%s' "$models" | python3 -c 'import json,sys; d=json.load(sys.stdin)["data"][0]; print(d["id"])')
CONTEXT=$(printf '%s' "$models" | python3 -c 'import json,sys; d=json.load(sys.stdin)["data"][0]; print(d.get("context_length"))')
ok "server answers /v1/models (model $MODEL_ID, context $CONTEXT)"

# a reply of 96+ tokens with visible content
reply=$(python3 - "$URL" "$MODEL_ID" <<'PY'
import json, sys, urllib.request
url, model = sys.argv[1], sys.argv[2]
body = {"model": model, "messages": [{"role": "user", "content":
        "Explain how a lighthouse beam works, in a few sentences."}], "max_tokens": 256}
r = json.load(urllib.request.urlopen(urllib.request.Request(
    url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=180))
text = r["choices"][0]["message"]["content"] or ""
print(json.dumps({"chars": len(text.strip()), "completion_tokens": r["usage"]["completion_tokens"]}))
PY
) || reply=""
if [[ "$reply" ]]; then
  echo "$reply" | python3 -c 'import json,sys; d=json.load(sys.stdin); raise SystemExit(0 if d["completion_tokens"]>=96 and d["chars"]>0 else 1)' \
    && ok "96+ token reply has visible content ($reply)" || bad "96+ token reply has visible content" "$reply"
else
  bad "96+ token reply has visible content" "request failed"
fi

# one tool call (direct OpenAI-style tools request)
tool=$(python3 - "$URL" "$MODEL_ID" <<'PY'
import json, sys, urllib.request
url, model = sys.argv[1], sys.argv[2]
body = {"model": model, "max_tokens": 256,
        "messages": [{"role": "user", "content": "Call the get_fixture tool now and reply with its result."}],
        "tools": [{"type": "function", "function": {"name": "get_fixture",
                    "description": "Return the fixture value.",
                    "parameters": {"type": "object", "properties": {}, "required": []}}}]}
r = json.load(urllib.request.urlopen(urllib.request.Request(
    url + "/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=180))
calls = r["choices"][0]["message"].get("tool_calls") or []
print(json.dumps({"calls": len(calls), "name": calls[0]["function"]["name"] if calls else None}))
PY
) || tool=""
if [[ "$tool" ]]; then
  echo "$tool" | python3 -c 'import json,sys; d=json.load(sys.stdin); raise SystemExit(0 if d["calls"]>=1 else 1)' \
    && ok "one tool call ($tool)" || bad "one tool call" "$tool"
else
  bad "one tool call" "request failed"
fi

# decode speed + TTFT + red/blue vision, via the project harness
DECODE="?"; TTFT="?"; VISION="n/a"
if python3 benchmarks/compare.py "$BASE" "$OUT/compare.json" > "$OUT/compare.log" 2>&1; then
  SPEED_OK=0
  SPEED_OUT=$(python3 - "$OUT/compare.json" "$MIN_TOK_S" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); floor = float(sys.argv[2])
dec = d["median_stream_decode_tokens_per_second"]; ttft = d["median_first_token_seconds"]
vision = d.get("vision", {})
ok = dec >= floor and str(vision.get("answer", "")).lower().startswith("red, blue")
print(dec); print(ttft); print(str(vision.get("answer")))
print(f"decode {dec} tok/s (floor {floor:g})   TTFT {ttft} s   vision: {vision.get('answer')!r} (expected {vision.get('expected')!r})")
raise SystemExit(0 if ok else 1)
PY
  ) && SPEED_OK=1
  if [[ -n "$SPEED_OUT" ]]; then
    mapfile -t SPEED <<< "$SPEED_OUT"
    DECODE=${SPEED[0]:-?}; TTFT=${SPEED[1]:-?}; VISION=${SPEED[2]:-n/a}
    printf '%s\n' "$SPEED_OUT" | tee "$OUT/speed-summary.txt"
  fi
  if [[ $SPEED_OK -eq 1 ]]; then ok "decode >= $MIN_TOK_S tok/s and vision red/blue"; else bad "decode >= $MIN_TOK_S tok/s and vision red/blue" "see $OUT/compare.json"; fi
  ref "this R9700 production build: 109 tok/s, 0.414 s TTFT, 2K shape (E013)"
else
  bad "decode speed + vision" "compare.py failed (see $OUT/compare.log)"
fi

if (( FULL )); then
  echo
  echo "== full: lighthouse arm via $HARNESS (cap ${CAP}s, thinking $THINKING)"
  arm="$OUT/lighthouse"
  if [[ "$HARNESS" == pi ]]; then
    PI_BIN=${PI_BIN:-tools/pi-1.7.0/node_modules/.bin/pi}
    env MODEL_ID="$MODEL_ID" PROVIDER=local LABEL=kit-full ARMS=lighthouse THINKING="$THINKING" \
        GUIDE=1 GUIDE_DIR=guidance_3d CAP="$CAP" MODEL_URL="$URL" PI_BIN="$PI_BIN" \
        PY="${PY:-python3}" ISO_BASE="$OUT/iso" OUT="$arm" bash bench-suite-local/run_pi.sh
  else
    patch="$OUT/dsh-loom-$(printf '%s' "$URL" | tr ':/' '__').yml"
    sed "s#http://127.0.0.1:8094/v1#$URL#" kit/config/dsh-loom.yml > "$patch"
    env MODEL="$patch" LABEL=kit-full ARMS=lighthouse GUIDE=1 GUIDE_DIR=guidance_3d \
        CAP="$CAP" MODEL_URL="$URL" PY="${PY:-python3}" OUT="$arm" \
        bash bench-suite-local/capability/run_capability.sh
  fi
  echo "-- arm result"
  [[ -f "$arm/run.json" ]] && cat "$arm/run.json"
  [[ -f "$arm/lighthouse_checker.log" ]] && grep -E '^lighthouse-check:' "$arm/lighthouse_checker.log" | tail -1
  echo "-- collector"
  python3 bench-suite-local/collect.py "$OUT" 2>/dev/null || true
  ref "T27 lighthouse (pi + stacked Coder, low): 147 s, 34 steps, 14,033 output tokens, 8/8"
  ref "T28/T29 numbers: not available when this kit was packaged; fill in from docs/notes/T28-NOTES.md / docs/notes/T29-NOTES.md"
fi

# copy-paste row for kit/TARGETS.md
ARM_WALL="not run"; ARM_EXIT=""; ARM_CHECK="not run"
if [[ -f "${arm:-$OUT/lighthouse}/run.json" ]]; then
  read -r ARM_WALL ARM_EXIT < <(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d.get("wall_s","?"), d.get("exit","?"))' "${arm:-$OUT/lighthouse}/run.json")
fi
if [[ -f "${arm:-$OUT/lighthouse}/lighthouse_checker.log" ]]; then
  ARM_CHECK=$(grep -E '^lighthouse-check:' "${arm:-$OUT/lighthouse}/lighthouse_checker.log" | tail -1 | sed 's/^lighthouse-check: *//')
  [[ -n "$ARM_CHECK" ]] || ARM_CHECK="see log"
fi
echo
echo "## copy-paste result for kit/TARGETS.md"
echo
echo "Target: ${DEVICE_NOTE:-<unset>}"
echo
echo "| target | status | context | decode tok/s | TTFT s | lighthouse | checker | note |"
echo "| --- | --- | --- | --- | --- | --- | --- | --- |"
if (( FULL )); then
  echo "| ${DEVICE_NOTE:-?} | quick+full | ${CONTEXT:-?} | ${DECODE} | ${TTFT} | ${ARM_WALL}s (exit ${ARM_EXIT}) | ${ARM_CHECK} | |"
else
  echo "| ${DEVICE_NOTE:-?} | quick | ${CONTEXT:-?} | ${DECODE} | ${TTFT} | not run | not run | |"
fi
echo
echo "Raw output: $OUT"

echo
echo "passed $pass, failed $fail"
(( fail )) && { printf 'failed: %s\n' "${failed[@]}"; exit 1; }
exit 0
