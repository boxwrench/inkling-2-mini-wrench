#!/usr/bin/env bash
# Benchmark launcher for the Paiton Inkling-2-Mini server, modelled on the vendor's serve-docker.sh.
# Runs on GPU 1 only (PCI 0000:06:00.0, /dev/dri/card2 + renderD129), never GPU 0 (production).
# Serves on 127.0.0.1:8195 by default.
#
#   PAITON_MODE=w3|fast|default   (default: w3)
#     w3       3-bit image (super fast), the local image bdb8359fe105 (label v1.3.0)
#     fast     pinned default image v1.2.0 with --fast
#     default  pinned default image v1.2.0
#   PAITON_IMAGE overrides the image in every mode.
#
# Usage:
#   run-paiton-inkling.sh --print   print the full docker run command and exit (no checks, no docker run)
#   run-paiton-inkling.sh           check GPU 1 VRAM, then start the container (foreground, --rm)
#
# Refuses to start if GPU 1 already has more than 2 GiB VRAM in use, unless PAITON_FORCE=1.
set -euo pipefail

print_only=0
for arg in "$@"; do
  case "$arg" in
    --print) print_only=1 ;;
    *) echo "run-paiton-inkling: unknown argument: $arg" >&2; exit 2 ;;
  esac
done

die() { echo "run-paiton-inkling: $*" >&2; exit 1; }

mode="${PAITON_MODE:-w3}"
pinned_default=ghcr.io/eliovp/paiton-vllm-plugin:inkling-2-mini-rdna4-v1.2.0@sha256:bc6b7b6d567f7afe4f40457be6b6a8d2f2d685365a263ae252a6f564a0b592cb
local_w3=ghcr.io/eliovp/paiton-vllm-plugin@sha256:bdb8359fe105438c04b594774cf1e42c922f4caa9ba1290cbf1103049d696e6f
server_args=()
case "$mode" in
  w3)      default_image="$local_w3" ;;
  fast)    default_image="$pinned_default"; server_args=(--fast) ;;
  default) default_image="$pinned_default" ;;
  *) die "PAITON_MODE must be w3, fast or default (got: $mode)" ;;
esac
image="${PAITON_IMAGE:-$default_image}"

# Weights and caches: vendor default ~/.cache/paiton-inkling-2-mini does not exist here; the real cache is /ai/cache.
cache="${PAITON_CACHE:-/ai/cache/paiton-inkling-2-mini}"
port="${PAITON_PORT:-8195}"
bind="${PAITON_BIND:-127.0.0.1}"
name="${PAITON_CONTAINER:-paiton-bench}"

# GPU 1 = rocm-smi index 1 = PCI 0000:06:00.0 = card2 / renderD129. Pass only these nodes, never the whole /dev/dri.
gpu_index="${PAITON_GPU_INDEX:-1}"
card_node="${PAITON_CARD_NODE:-/dev/dri/card2}"
render_node="${PAITON_RENDER_NODE:-/dev/dri/renderD129}"
gpu0_bus="0000:03:00.0"

cmd=(docker run --rm --name "$name"
  --device /dev/kfd --device "$card_node" --device "$render_node"
  -e GPU_MAX_HW_QUEUES=1
  --ipc=host
  -p "$bind:$port:8042"
  -v "$cache:/models/cache"
  "$image" "${server_args[@]}")

if [[ $print_only == 1 ]]; then
  printf '%q ' "${cmd[@]}"; echo
  exit 0
fi

# ---- checks (read-only) ----
[[ -d $cache ]] || die "cache folder missing: $cache"
[[ -e $card_node && -e $render_node ]] || die "device nodes missing: $card_node $render_node"

render_bus="$(basename "$(readlink -f "/sys/class/drm/$(basename "$render_node")/device")")"
gpu1_bus="$(rocm-smi --showbus -d "$gpu_index" 2>/dev/null | awk '/GPU\[/ && /PCI Bus/ {print $NF}' | tr 'A-F' 'a-f' | head -1)"
[[ -n $gpu1_bus ]] || die "could not read PCI bus of GPU $gpu_index from rocm-smi"
[[ $render_bus == "$gpu1_bus" ]] || die "$render_node is on $render_bus, GPU $gpu_index is on $gpu1_bus"
[[ $render_bus != "$gpu0_bus" ]] || die "$render_node is GPU 0 (production); refusing"

used="$(rocm-smi --showmeminfo vram -d "$gpu_index" 2>/dev/null | awk '/VRAM Total Used Memory/ {print $NF}' | head -1)"
[[ $used =~ ^[0-9]+$ ]] || die "could not read VRAM use of GPU $gpu_index (fail closed)"
if (( used > 2147483648 )) && [[ ${PAITON_FORCE:-0} != 1 ]]; then
  die "GPU $gpu_index has $used bytes VRAM in use (> 2 GiB); set PAITON_FORCE=1 to override"
fi

if docker ps -q -f "name=^/${name}$" | grep -q .; then
  die "container $name is already running"
fi
docker image inspect "$image" >/dev/null 2>&1 || die "image not local, not pulling: $image"

echo "run-paiton-inkling: mode=$mode image=$image GPU $gpu_index ($render_bus) http://$bind:$port"
exec "${cmd[@]}"
