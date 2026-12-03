#!/usr/bin/env bash
set -euo pipefail

model_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
unit=inkling-dsh-web.service

if ! systemctl --user is-active --quiet "$unit"; then
  node_bin=$(command -v node)
  dsh_bin=$(readlink -f "$(command -v dsh)")
  port=3080
  if [[ -n "$(ss -H -ltn "sport = :$port")" ]]; then
    port=3081
  fi
  systemd-run --user --unit="$unit" --collect \
    --property="WorkingDirectory=$model_dir/harness-workspace" \
    --description='DeepSeek Harness Web for local Inkling 3D Coder' \
    --setenv=INKLING_DSH_API_KEY=local --setenv=DSH_TELEMETRY_DISABLED=1 \
    --setenv="PATH=$(dirname "$node_bin"):/usr/local/bin:/usr/bin:/bin" \
    "$node_bin" "$dsh_bin" web --patch "$model_dir/dsh-inkling.yml" \
    --host 127.0.0.1 --port "$port" --no-open
fi

invocation_id=$(systemctl --user show "$unit" --property=InvocationID --value)
for ((attempt=0; attempt<30; attempt++)); do
  launch_url=$(journalctl --user "_SYSTEMD_INVOCATION_ID=$invocation_id" -o cat --no-pager |
    sed -n 's/^dsh web: //p' | tail -n 1)
  case "$launch_url" in
    http://127.0.0.1:3080/*|http://127.0.0.1:3081/*) exec xdg-open "$launch_url" ;;
  esac
  sleep 1
done

printf 'No DSH Web sign-in link was available. Check the %s user service.\n' "$unit" >&2
exit 1
