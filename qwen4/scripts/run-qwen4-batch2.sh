#!/usr/bin/env bash
# Qwen4 second batch: the same four tasks at HIGH effort with somewhat more generous caps, for showcase-quality 3D work.
# pi, S4r (floor2 + v1 text), one run each, on the server at 18497 (Vulkan1). DRY_RUN=1 prints the plan.
set -u
cd "$(dirname "$0")/../.."
R=qwen4/scripts/run-qwen4-bench.sh
export Q4_PORT=18497 Q4_UNIT=qwen4-bench
bash $R q4-shader-space-S4r-high   shader_space   S4r high 1800
bash $R q4-lighthouse-S4r-high     lighthouse     S4r high 1800
bash $R q4-voxel-vision-S4r-high   voxel_vision   S4r high 2700
bash $R q4-shader-cottage-S4r-high shader_cottage S4r high 1800
echo "=== batch2 done ==="
