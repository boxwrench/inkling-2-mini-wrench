#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
export HF_HUB_DISABLE_IMPLICIT_TOKEN=1 HF_HUB_DISABLE_PROGRESS_BARS=1 HF_HUB_DOWNLOAD_TIMEOUT=120

for download_pid in "$@"; do
  while kill -0 "$download_pid" 2>/dev/null; do
    sleep 15
  done
done

if ! python3 check-assets.py --group ccore-bf16; then
  hf download ccore/Inkling-2-Mini-3D-Coder \
    --revision 4f0da7ac82069f402dc4efe401c40374c288350a \
    --local-dir assets/ccore-bf16 --max-workers 3 \
    --include 'model-*.safetensors' --include model.safetensors.index.json \
    --include README.md --include config.json --include generation_config.json \
    --include processor_config.json --include 'tokenizer*' --include chat_template.jinja \
    >> logs/ccore-bf16-download.log 2>&1
fi

if ! python3 check-assets.py --group loom-base; then
  INKLING_HOME="$PWD/assets/loom-base" sources/loom-r9700/bin/inkling-r9700 install \
    >> logs/loom-base-install.log 2>&1
fi

python3 check-assets.py --sha256
