#!/usr/bin/env bash
# kit snapshot of experiments/export-coder.sh (2026-12-02). Do not edit the copy; edit the original.
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
python=/ai/environments/comfyui-rocm10/bin/python
reference=assets/headers/unsloth-mainline-q4.gguf.header
exported=build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-Loom-NVFP4.gguf
partial=build/loom-coder/parameter/Inkling-2-Mini-3D-Coder-Loom-NVFP4.partial.gguf

while systemctl --user is-active --quiet inkling-experiment-assets.service; do
  sleep 15
done

if [[ -e "$exported" || -e "$partial" ]]; then
  printf 'Existing output would be overwritten. Review %s and %s.\n' "$exported" "$partial" >&2
  exit 1
fi

if [[ "$(systemctl --user show inkling-experiment-assets.service -p Result --value)" == success ]]; then
  "$python" check-assets.py --group ccore-bf16
else
  "$python" check-assets.py --group ccore-bf16 --sha256
fi

export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4
args=(assets/ccore-bf16 "$partial" build/loom-mapping/mainline-types.json build/loom-mapping/mainline-unit-scales.json)
"$python" -u convert-loom-bf16.py "${args[@]}" --dry-run > logs/ccore-loom-conversion-dry-run.log 2>&1
printf 'Dry run passed. Exporting Coder to %s.\n' "$partial"
"$python" -u convert-loom-bf16.py "${args[@]}" > logs/ccore-loom-conversion.log 2>&1
"$python" compare-gguf-layout.py "$reference" "$partial" --require-identical > build/loom-mapping/converted-vs-mainline.json
mv -- "$partial" "$exported"
printf 'Verified Coder weights at %s.\n' "$exported"
