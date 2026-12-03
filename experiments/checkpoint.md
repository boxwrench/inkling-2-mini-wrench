Historical (superseded by README.md, LOOM-LEDGER.md and ROOFLINE.md as of 2026-12-01).
# Coder experiment checkpoint

Recorded at 2026-12-01 02:03:00 PST.

## Service state

```text
inkling-experiment-assets.service
Result=success
ActiveState=inactive
SubState=dead
inkling-coder-loom-export.service
Result=success
ActiveState=inactive
SubState=dead
inkling-loom-baseline.service
Result=success
ActiveState=inactive
SubState=dead
inkling-loom-coder.service
Result=success
ActiveState=active
SubState=running
inkling-llama-rocm-experiment.service
Result=success
ActiveState=inactive
SubState=dead
inkling-3d-coder.service
Result=success
ActiveState=inactive
SubState=dead
```

## Model assets

```text
ccore-bf16: 25/25 model files at expected size
loom-base: 3/3 model files at expected size
Inkling-2-Mini-3D-Coder-Loom-NVFP4.gguf 17629761312 bytes
```

## LoopCD worktree and benchmark files

```text
 M src/models/inkling2-loop.cpp
 M src/models/inkling2.cpp
 M src/models/models.h
?? local-references/
coder-current/cargo-pad.json
coder-current-no-thinking/cargo-pad.json
coder-current-no-thinking/gantry-reference.json
coder-current-no-thinking/report.json
coder-current-no-thinking/save-scene.json
coder-current-no-thinking/vendor/source.json
coder-current/vendor/source.json
llama-rocm-loopcd-off.json
loom-baseline-no-thinking/cargo-pad.json
loom-baseline-no-thinking/gantry-reference.json
loom-baseline-no-thinking/report.json
loom-baseline-no-thinking/save-scene.json
loom-baseline-no-thinking/vendor/source.json
loom-baseline-throughput.json
loopcd/baseline.json
loopcd/config.json
```

Resume using [the experiment setup](README.md). Worker logs are under `logs/`.
