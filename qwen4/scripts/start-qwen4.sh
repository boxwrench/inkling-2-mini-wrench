#!/usr/bin/env bash
# Start the Qwen4 server as a transient user unit and wait until it answers. Usage: start-qwen4.sh [unit-name]
# Same env as run-qwen4-server.sh. Stop with: systemctl --user stop <unit-name>
set -u
cd "$(dirname "$0")/../.."
UNIT="${1:-qwen4-bench}"; PORT="${Q4_PORT:-18497}"
systemctl --user stop "$UNIT" 2>/dev/null; sleep 2
systemd-run --user --unit="$UNIT" --working-directory="$PWD" \
  --setenv=Q4_DEVICE="${Q4_DEVICE:-Vulkan1}" --setenv=Q4_PORT="$PORT" --setenv=Q4_CTX="${Q4_CTX:-131072}" \
  --setenv=Q4_MTP="${Q4_MTP:-0}" --setenv=Q4_EFFORT="${Q4_EFFORT:-low}" \
  bash qwen4/scripts/run-qwen4-server.sh > qwen4/results/systemd-run-"$UNIT".txt 2>&1
for i in $(seq 1 120); do curl -s -m3 "http://127.0.0.1:$PORT/v1/models" | grep -q qwen && { echo "up on $PORT"; exit 0; }; sleep 5; done
echo "server did not come up; journalctl --user -u $UNIT"; exit 1
