#!/usr/bin/env bash
# kit snapshot of tests/smoke.sh (2026-12-02). Do not edit the copy; edit the original.
# Smoke and regression tests for the Inkling Coder runtime.
#   tests/smoke.sh          quick: static checks and production liveness (under 1 min)
#   tests/smoke.sh --full   adds a matched speed run, a DSH tool call, and the scene regression (about 15 min: includes a 400 s proxy stream test)
# Production is only sent small requests; run --full when nobody is using DSH.
set -u
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd); cd "$root"
full=0; [[ ${1:-} == --full ]] && full=1
url=${INKLING_URL:-http://127.0.0.1:8094}
pass=0; fail=0; skip=0; failed=()
ok()   { printf 'PASS  %s\n' "$1"; pass=$((pass+1)); }
bad()  { printf 'FAIL  %s  -- %s\n' "$1" "${2:-}"; fail=$((fail+1)); failed+=("$1"); }
skp()  { printf 'SKIP  %s  -- %s\n' "$1" "${2:-}"; skip=$((skip+1)); }
t()    { local name=$1; shift; local out s0=$SECONDS; if out=$("$@" 2>&1); then ok "$name ($((SECONDS-s0))s)"; else bad "$name ($((SECONDS-s0))s)" "$(printf '%s' "$out" | tail -1 | cut -c1-140)"; fi; }

echo "== static"
for f in run-rocm.sh open-dsh.sh experiments/run-loom-coder.sh experiments/run-paiton-inkling.sh bench-suite-local/capability/run_capability.sh tests/smoke.sh; do
  [[ -f $f ]] && t "bash -n $f" bash -n "$f" || skp "bash -n $f" "missing"
done
t "python compile (benchmarks, bench-suite-local)" python3 -m py_compile benchmarks/compare.py benchmarks/quality.py bench-suite-local/collect.py bench-suite-local/reasoning_proxy.py bench-suite-local/lighthouse/check_lighthouse.py
t "launcher --print (paiton w3)" bash experiments/run-paiton-inkling.sh --print
for cfg in dsh-inkling.yml dsh-inkling-q4-fallback.yml; do
  t "dsh config composes: $cfg" bash -c "dsh --profile headless --patch $cfg --dump-config >/dev/null"
done
t "dsh-inkling.yml points at Loom 8094, 131072" bash -c "grep -q '127.0.0.1:8094' dsh-inkling.yml && grep -q 'contextWindow: 131072' dsh-inkling.yml"
[[ -f bench-suite-local/test_reasoning_proxy.py ]] && t "reasoning proxy unit test (fast checks)" python3 bench-suite-local/test_reasoning_proxy.py --skip-slow || skp "reasoning proxy unit test" "missing"
t "ledger has no duplicate E-numbers" bash -c "! grep -o '^E[0-9][0-9][0-9]' LOOM-LEDGER.md | sort | uniq -d | grep -q ."
t "card JSONs parse and 128k-sampler uses the patched library" python3 - <<'PY'
import json
c=json.load(open('experiments/build/loom-coder/model-rdna4-markers-128k-sampler.json'))
s=json.dumps(c); assert 'program-rdna4-sampler/llm.loom' in s and 'program-rdna4/llm.loom' not in s
assert c['presets']['chat']['execution']['context_capacity']==131072 and c['presets']['chat']['execution']['draft_depth']==1
PY
t "sampler patch present in served library" grep -q -a "Patched: top-k chunks" experiments/build/loom-coder/program-rdna4-sampler/llm.loom

echo "== production ($url)"
t "unit active: inkling-loom-coder" systemctl --user is-active --quiet inkling-loom-coder.service
t "unit enabled: inkling-loom-coder" systemctl --user is-enabled --quiet inkling-loom-coder.service
t "unit active: inkling-dsh-web" systemctl --user is-active --quiet inkling-dsh-web.service
t "memory budget 30gib on the running server" bash -c "tr '\\0' ' ' < /proc/\$(systemctl --user show -p MainPID --value inkling-loom-coder.service)/cmdline | grep -q 'memory_bytes=30gib'"
t "model listed, context 131072, vision input" python3 - <<PY
import json,urllib.request
d=json.load(urllib.request.urlopen("$url/v1/models",timeout=10))['data'][0]
assert d['id']=='inkling-2-mini-3d-coder-loom' and d['context_length']==131072 and 'image' in d['input_modalities'], d
PY
t "96-token reply has visible content" python3 - <<PY
import json,urllib.request
b={"model":"inkling-2-mini-3d-coder-loom","messages":[{"role":"user","content":"Say OK."}],"max_tokens":96}
r=json.load(urllib.request.urlopen(urllib.request.Request("$url/v1/chat/completions",json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=120))
assert r['choices'][0]['message']['content'].strip(), r
PY
t "sampled replies run at temp 1.0 / top-k 20 (3 seeds, finish normally)" python3 - <<PY
import json,urllib.request
for seed in (1,2,3):
    b={"model":"inkling-2-mini-3d-coder-loom","messages":[{"role":"user","content":"Write a JavaScript function clamp(value, low, high). Code only."}],"max_tokens":600,"temperature":1.0,"top_p":0.95,"top_k":20,"seed":seed}
    r=json.load(urllib.request.urlopen(urllib.request.Request("$url/v1/chat/completions",json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=180))
    assert r['choices'][0]['finish_reason'] in ('stop','length') and r['usage']['completion_tokens']>0
PY

if (( full )); then
  echo "== full"
  t "reasoning proxy: 400 s stream passes unbroken" python3 bench-suite-local/test_reasoning_proxy.py
  t "matched speed run: decode >= 100 tok/s, TTFT <= 0.6 s, vision red/blue" bash -c "python3 benchmarks/compare.py $url /tmp/smoke-compare.json >/dev/null && python3 - <<'PY'
import json
d=json.load(open('/tmp/smoke-compare.json'))
assert d['median_stream_decode_tokens_per_second']>=100, d['median_stream_decode_tokens_per_second']
assert d['median_first_token_seconds']<=0.6, d['median_first_token_seconds']
assert d['vision']['answer'].lower().startswith('red, blue'), d['vision']
PY"
  fx=$(mktemp -d "$root/harness-workspace/smoke.XXXXXX"); printf 'LANTERN-4417\n' > "$fx/fixture.txt"
  t "DSH tool call reads a fixture" bash -c "cd '$fx' && INKLING_DSH_API_KEY=local DSH_TELEMETRY_DISABLED=1 timeout 300 dsh --profile headless --patch '$root/dsh-inkling.yml' --json 'Use your file-reading tool to read fixture.txt, then reply with its exact contents and nothing else.' | grep -q 'LANTERN-4417'"
  rm -rf "$fx"
  out=$(mktemp -d "$root/benchmarks/results/smoke.XXXXXX")
  t "scene regression: cargo-pad HTML identical to E004 (a4c1250d...)" bash -c "python3 benchmarks/quality.py $url/v1 '$out' --case cargo-pad --max-tokens 16384 --reasoning-effort low --temperature 1.0 --top-p 0.95 --top-k 20 --seed 42 >/dev/null 2>&1; sha256sum '$out'/cargo-pad.html | grep -q '^a4c1250d2a41dfae'"
else
  skp "full checks (speed, DSH tool call, scene regression)" "run with --full"
fi

echo; echo "passed $pass, failed $fail, skipped $skip"
(( fail )) && { printf 'failed: %s\n' "${failed[@]}"; exit 1; }
exit 0
