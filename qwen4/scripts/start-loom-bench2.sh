#!/usr/bin/env bash
# Start the Inkling Loom bench server on GPU 0 (port 18496), same settings as the T42-T49 launchers. Stop: systemctl --user stop inkling-loom-bench2
set -u
cd "$(dirname "$0")/../.."
DEV=amdgpu://id/000000e20000008053af3edec80b7cca; PORT=18496; UNIT=inkling-loom-bench2
systemctl --user stop $UNIT 2>/dev/null; sleep 3
systemd-run --user --unit=$UNIT --working-directory="$PWD" --setenv=INKLING_LOOM_DEVICE=$DEV \
  --setenv=INKLING_LOOM_CONTEXT=128k-sampler-pi --setenv=INKLING_LOOM_PRESET=chat --setenv=INKLING_LOOM_MEMORY=30gib \
  --setenv=INKLING_LOOM_PORT=$PORT bash experiments/run-loom-coder.sh > qwen4/results/systemd-run-loom-bench2.txt 2>&1
for i in $(seq 1 90); do curl -s -m3 http://127.0.0.1:$PORT/v1/models | grep -q inkling && { echo "loom up on $PORT"; exit 0; }; sleep 4; done
echo "loom did not come up"; exit 1
