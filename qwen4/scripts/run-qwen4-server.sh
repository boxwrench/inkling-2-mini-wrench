#!/usr/bin/env bash
# Serve Qwen4-35B-A3B (Q4_K_M GGUF) with the upstream llama.cpp build (Vulkan) on one R9700.
# Env: Q4_DEVICE (default Vulkan1), Q4_PORT (default 18497), Q4_CTX (default 131072),
#      Q4_MTP=1 adds the MTP speculative head, Q4_EFFORT (server default reasoning effort, default low).
# Run it under systemd-run (see start-qwen4.sh) so benches survive the terminal.
set -u
BIN=/ai/github/llama.cpp-qwen4/build/bin/llama-server
M=$HOME/models/qwen4-35b-a3b
DEV="${Q4_DEVICE:-Vulkan1}"; PORT="${Q4_PORT:-18497}"; CTX="${Q4_CTX:-131072}"; EFF="${Q4_EFFORT:-low}"
args=( -m "$M/Qwen4-35B-A3B-Q4_K_M.gguf" --device "$DEV" -ngl 99 -c "$CTX" -fa on --jinja
       --host 127.0.0.1 --port "$PORT" -np 1 --cache-reuse 256
       --temp 1.0 --top-p 0.95 --top-k 20 --reasoning-effort "$EFF" )
[ -f "$M/mmproj-Qwen4-35B-A3B-BF16.gguf" ] && args+=( --mmproj "$M/mmproj-Qwen4-35B-A3B-BF16.gguf" )
[ "${Q4_MTP:-0}" = 1 ] && args+=( --spec-type draft-mtp --spec-draft-n-max 3 -md "$M/mtp-Qwen4-35B-A3B-Q4_K_M.gguf" )
exec "$BIN" "${args[@]}"
