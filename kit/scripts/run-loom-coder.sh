#!/usr/bin/env bash
# kit snapshot of experiments/run-loom-coder.sh (2026-12-02). Do not edit the copy; edit the original.
set -euo pipefail

root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
device=${INKLING_LOOM_DEVICE:?Set INKLING_LOOM_DEVICE to the amdgpu://id/ identifier of a free R9700.}
runtime="$root/assets/loom-base/venv/bin/loom-serve"
case ${INKLING_LOOM_CONTEXT:-128k-sampler} in
  32k) card="$root/build/loom-coder/model-rdna4-markers.json" ;;
  64k) card="$root/build/loom-coder/model-rdna4-markers-64k.json" ;;
  128k) card="$root/build/loom-coder/model-rdna4-markers-128k.json" ;;
  sampler) card="$root/build/loom-coder/model-rdna4-markers-sampler-32k.json" ;;
  128k-sampler) card="$root/build/loom-coder/model-rdna4-markers-128k-sampler.json" ;;
  128k-sampler-pi) card="$root/build/loom-coder/model-rdna4-markers-128k-sampler-pi.json" ;;
  *) printf 'INKLING_LOOM_CONTEXT must be 32k, 64k, 128k, 128k-sampler, 128k-sampler-pi or sampler.\n' >&2; exit 2 ;;
esac

exec "$runtime" --model="$card" --preset="${INKLING_LOOM_PRESET:-chat}" \
  "--device=$device?completion_spin_ns=4294967295" \
  --state_slab_bytes=4mib --weight_slab_bytes=64mib --memory_bytes="${INKLING_LOOM_MEMORY:-28gib}" \
  --listen="127.0.0.1:${INKLING_LOOM_PORT:-8094}" "$@"
