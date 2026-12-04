#!/usr/bin/env bash
# Qwen4 first task batch through pi, low effort, floor2 + v1 text (S4r, like-for-like with Inkling T47-T49), one run per cell.
# Chain A on the server at 18497 (Vulkan1): lighthouse, shader cottage, shader space, voxel pagoda.
# Chain B on a second server at 18498 (Vulkan0, started after llama-bench is done): dusk-pagoda showpiece at low, then at high.
# DRY_RUN=1 prints the plan. Usage: run-qwen4-batch1.sh A|B
set -u
cd "$(dirname "$0")/../.."
R=qwen4/scripts/run-qwen4-bench.sh
case "${1:-A}" in
 A) export Q4_PORT=18497 Q4_UNIT=qwen4-bench
    bash $R q4-lighthouse-S4r-low  lighthouse     S4r low 1200
    bash $R q4-shader-cottage-S4r-low shader_cottage S4r low 1200
    bash $R q4-shader-space-S4r-low shader_space   S4r low 1200
    bash $R q4-voxel-vision-S4r-low voxel_vision   S4r low 1800
    echo "=== chain A done ===";;
 B) export Q4_PORT=18498 Q4_UNIT=qwen4-bench2 Q4_DEVICE=Vulkan0
    bash $R q4-showpiece-S4r-low  pagoda_showpiece S4r low  3600
    bash $R q4-showpiece-S4r-high pagoda_showpiece S4r high 3600
    echo "=== chain B done ===";;
esac
