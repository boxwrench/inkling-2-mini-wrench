#!/usr/bin/env bash
# SolidCraft runs locally (solidcraft-cli mcp with this work dir as cwd), so exports already land here.
# Mirror the remote layout by copying deliverables into ./solidcraft_out/ as well.
mkdir -p solidcraft_out
for f in ./*.sc ./*.step ./*.stl; do [ -e "$f" ] && cp -n "$f" solidcraft_out/ 2>/dev/null; done
ls -la solidcraft_out
