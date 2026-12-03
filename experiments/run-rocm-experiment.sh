#!/usr/bin/env bash
set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
server="$root/experiments/build/llama-rocm/bin/llama-server"
checkpoint="$root/gguf/Inkling-2-Mini-3D-Coder-Q4_K_M.gguf"
projector="$root/mmproj-Inkling-2-Mini-BF16.gguf"
draft_depth=${INKLING_DRAFT_DEPTH:-0}

draft=()
if [[ "$draft_depth" != 0 ]]; then
  draft=(--model-draft "$root/draft/Mainline_Support/dspark-Inkling-2-Mini-Q8_0.gguf"
    --spec-type draft-dspark --spec-draft-n-max "$draft_depth" --spec-draft-n-ubatch 512)
fi

exec "$server" --model "$checkpoint" --mmproj "$projector" --alias inkling-2-mini-3d-coder \
  --device ROCm0 --gpu-layers 99 --flash-attn on --ctx-size 32768 --parallel 1 \
  --batch-size 2048 --ubatch-size 1024 --jinja --host 127.0.0.1 --port 8095 "${draft[@]}" "$@"
