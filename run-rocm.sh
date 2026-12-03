#!/usr/bin/env bash
set -euo pipefail

model_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
runtime="$model_dir/runtime/llama-b12887-rocm"
rocm_packages=/ai/environments/comfyui-rocm10/lib/python3.12/site-packages
export LD_LIBRARY_PATH="$rocm_packages/_rocm_sdk_core/lib:$rocm_packages/_rocm_sdk_libraries/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

draft_depth=${INKLING_DRAFT_DEPTH:-2}
draft_args=()
if [[ "$draft_depth" != 0 ]]; then
  draft_args=(
    --model-draft "$model_dir/draft/Mainline_Support/dspark-Inkling-2-Mini-Q8_0.gguf"
    --spec-type draft-dspark --spec-draft-n-max "$draft_depth" --spec-draft-n-ubatch 512
  )
fi

exec "$runtime/llama-server" \
  --model "$model_dir/gguf/Inkling-2-Mini-3D-Coder-Q4_K_M.gguf" \
  --mmproj "$model_dir/mmproj-Inkling-2-Mini-BF16.gguf" \
  --alias inkling-2-mini-3d-coder \
  --device ROCm0 --gpu-layers 99 --flash-attn on \
  --ctx-size 65536 --parallel 1 --batch-size 2048 --ubatch-size 1024 \
  --jinja --host 127.0.0.1 --port 8093 "${draft_args[@]}" "$@"
