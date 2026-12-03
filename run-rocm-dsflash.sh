#!/usr/bin/env bash
# Serve Jackrong/Inkling-2-Mini-DSFlash (Q6_K GGUF) on llama.cpp ROCm for native-speed checks.
# Same flags as run-rocm.sh; model, alias and port differ so it can sit beside the Coder.
#
#   INKLING_DEVICE=ROCm1 INKLING_PORT=8195 INKLING_DRAFT_DEPTH=0 ./run-rocm-dsflash.sh
#
# INKLING_DRAFT_DEPTH=0 is native speed (no drafter). 1 or 2 enables the DSpark drafter, which was
# trained for base Inkling 2 Mini, so acceptance on a fine-tune is an open question.
set -euo pipefail

model_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
runtime="$model_dir/runtime/llama-b12887-rocm"
rocm_packages=/ai/environments/comfyui-rocm10/lib/python3.12/site-packages
export LD_LIBRARY_PATH="$rocm_packages/_rocm_sdk_core/lib:$rocm_packages/_rocm_sdk_libraries/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

device=${INKLING_DEVICE:-ROCm1}
port=${INKLING_PORT:-8195}
ctx=${INKLING_CTX:-32768}
draft_depth=${INKLING_DRAFT_DEPTH:-0}
gguf=${INKLING_GGUF:-$model_dir/gguf/Inkling-2-Mini-DSFlash-Q6_K.gguf}

draft_args=()
if [[ "$draft_depth" != 0 ]]; then
  draft_args=(
    --model-draft "$model_dir/draft/Mainline_Support/dspark-Inkling-2-Mini-Q8_0.gguf"
    --spec-type draft-dspark --spec-draft-n-max "$draft_depth" --spec-draft-n-ubatch 512
  )
fi

exec "$runtime/llama-server" \
  --model "$gguf" \
  --mmproj "$model_dir/mmproj-Inkling-2-Mini-BF16.gguf" \
  --alias inkling-2-mini-dsflash \
  --device "$device" --gpu-layers 99 --flash-attn on \
  --ctx-size "$ctx" --parallel 1 --batch-size 2048 --ubatch-size 1024 \
  --jinja --host 127.0.0.1 --port "$port" "${draft_args[@]}" "$@"
