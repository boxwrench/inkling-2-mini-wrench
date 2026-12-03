#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
snapshot="checkpoint.md.tmp"
{
  printf '# Coder experiment checkpoint\n\n'
  date '+Recorded at %Y-%m-%d %H:%M:%S %Z.'
  printf '\n## Service state\n\n```text\n'
  for unit in inkling-experiment-assets inkling-coder-loom-export inkling-loom-coder-rdna4 \
    inkling-llama-rocm-experiment inkling-3d-coder; do
    printf '%s\n' "$unit.service"
    systemctl --user show "$unit.service" -p ActiveState -p SubState -p Result
  done
  printf '```\n\n## Model assets\n\n```text\n'
  python3 check-assets.py || true
  find build/loom-coder/parameter -maxdepth 1 -name '*Coder*.gguf' -printf '%f %s bytes\n'
  printf '```\n\n## LoopCD source and benchmark files\n\n```text\n'
  git -C sources/llama.cpp-b12887 status --short
  find ../benchmarks/results -name '*.json' -printf '%P\n' | sort
  printf '```\n\nResume using [the experiment setup](README.md). Build and benchmark logs are under `logs/`.\n'
} > "$snapshot"
mv -- "$snapshot" checkpoint.md
